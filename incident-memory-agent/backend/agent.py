
"""Incident triage agent supporting demo and real LLM modes."""

import os
import time
from openai import OpenAI
import memory

SYSTEM = """You are an on-call SRE copilot.
Produce a short briefing with:
1. Likely cause
2. Ranked action plan with incident IDs
3. What NOT to try
4. Recurring patterns.
Never invent incident IDs."""


def _llm() -> OpenAI:
    return OpenAI(
        api_key=os.environ["GROQ_API_KEY"],
        base_url="https://api.groq.com/openai/v1"
    )


def _demo_triage(alert: str, service: str, use_memory: bool) -> dict:
    context = []
    patterns = ""

    if use_memory:
        context = memory.recall_similar(f"{service}: {alert}")
        patterns = memory.reflect_patterns(
            f"{service}: {alert}"
        )

    if not use_memory or not context:
        briefing = (
            f"LIKELY CAUSE\n"
            f"The cause of the alert on {service} is not yet known. "
            f"Check recent deployments, resource usage, dependencies "
            f"and service logs.\n\n"
            f"RANKED ACTION PLAN\n"
            f"1. Inspect application and infrastructure metrics.\n"
            f"2. Check recent deployments and configuration changes.\n"
            f"3. Examine dependency health and error logs.\n\n"
            f"WHAT NOT TO TRY\n"
            f"No historical failed fixes are available in this briefing. "
            f"Avoid unverified changes.\n\n"
            f"RECURRING PATTERNS\n"
            f"No historical patterns available."
        )

        return {
            "briefing": briefing,
            "recalled": [],
            "patterns": ""
        }

    incident_lines = []
    failed_fixes = []
    working_fixes = []

    for item in context:
        incident_lines.append(item)

        for line in item.splitlines():
            if "-> WORKED" in line:
                working_fixes.append(line)
            elif "-> FAILED" in line:
                failed_fixes.append(line)

    briefing = (
        f"LIKELY CAUSE\n"
        f"Review the historical incidents below. They may indicate "
        f"a similar underlying issue affecting {service}.\n\n"
        f"RANKED ACTION PLAN\n"
    )

    if working_fixes:
        for i, fix in enumerate(working_fixes[:5], 1):
            briefing += f"{i}. Previously successful fix: {fix}\n"
    else:
        briefing += (
            "1. Inspect metrics, logs and recent deployments.\n"
        )

    briefing += "\nWHAT NOT TO TRY\n"

    if failed_fixes:
        for fix in failed_fixes[:5]:
            briefing += f"- Previously failed: {fix}\n"
    else:
        briefing += "- No failed fixes found in recalled incidents.\n"

    briefing += (
        "\nRECURRING PATTERNS\n"
        f"{patterns}\n"
    )

    return {
        "briefing": briefing,
        "recalled": context,
        "patterns": patterns
    }


def triage(alert: str, service: str, use_memory: bool = True) -> dict:
    if memory.demo_mode():
        return _demo_triage(alert, service, use_memory)

    context, patterns = [], ""

    if use_memory:
        context = memory.recall_similar(f"{service}: {alert}")
        patterns = memory.reflect_patterns(
            f"What recurring patterns, working fixes and failed fixes "
            f"exist for {service} with symptoms like: {alert}?"
        )

    user = f"Service: {service}\nAlert: {alert}\n"

    if use_memory:
        user += (
            "\nRecalled past incidents:\n"
            + "\n---\n".join(context or ["(none found)"])
        )
        user += f"\n\nSynthesised patterns:\n{patterns}"

    last_err = None

    for attempt in range(3):
        try:
            response = _llm().chat.completions.create(
                model=os.getenv(
                    "LLM_MODEL", "openai/gpt-oss-120b"
                ),
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": user}
                ],
                temperature=0.2
            )

            return {
                "briefing": response.choices[0].message.content,
                "recalled": context,
                "patterns": patterns
            }

        except Exception as e:
            last_err = e
            time.sleep(1.5 * (attempt + 1))

    raise RuntimeError(f"LLM failed after retries: {last_err}")
