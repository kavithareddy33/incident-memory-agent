import json
import os
from pathlib import Path
from hindsight_client import Hindsight

BANK_ID = os.getenv("HINDSIGHT_BANK_ID", "sre-incident-memory")
DEMO_FILE = Path(__file__).resolve().parent / "demo_memory.json"


def demo_mode() -> bool:
    return os.getenv("DEMO_MODE", "0").strip() == "1"


def get_client() -> Hindsight:
    kwargs = {
        "base_url": os.getenv(
            "HINDSIGHT_BASE_URL", "http://localhost:8888"
        )
    }
    if os.getenv("HINDSIGHT_API_KEY"):
        kwargs["api_key"] = os.getenv("HINDSIGHT_API_KEY")
    return Hindsight(**kwargs)


def _load_demo_records() -> list:
    if not DEMO_FILE.exists():
        return []
    try:
        return json.loads(DEMO_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def _save_demo_records(records: list) -> None:
    DEMO_FILE.write_text(
        json.dumps(records, indent=2),
        encoding="utf-8"
    )


def incident_to_text(inc: dict) -> str:
    lines = [
        f"Incident {inc['id']} on service {inc['service']} "
        f"({inc['date']}), severity {inc['severity']}.",
        f"Alert: {inc['alert']}",
        f"Symptoms: {inc['symptoms']}",
        f"Root cause: {inc['root_cause']}",
    ]

    for step in inc["fixes_tried"]:
        verdict = "WORKED" if step["worked"] else "FAILED"
        lines.append(
            f"Fix attempted: {step['action']} -> {verdict}."
        )

    lines.append(
        f"Time to resolve: {inc['minutes_to_resolve']} minutes."
    )

    if inc.get("context_note"):
        lines.append(f"Note: {inc['context_note']}")

    return "\n".join(lines)


def retain_incident(inc: dict) -> None:
    if demo_mode():
        records = _load_demo_records()
        records = [
            r for r in records
            if r.get("id") != inc["id"]
        ]
        records.append({
            "type": "incident",
            **inc
        })
        _save_demo_records(records)
        return

    get_client().retain(
        bank_id=BANK_ID,
        content=incident_to_text(inc),
        context="incident post-mortem",
        tags=[
            f"service:{inc['service']}",
            f"severity:{inc['severity']}"
        ],
    )


def retain_outcome(
    alert: str,
    service: str,
    action: str,
    worked: bool,
    minutes: int
) -> None:
    verdict = "WORKED" if worked else "FAILED"

    content = (
        f"Live incident on service {service}. "
        f"Alert: {alert}\n"
        f"Fix attempted: {action} -> {verdict}. "
        f"Time spent: {minutes} minutes."
    )

    if demo_mode():
        records = _load_demo_records()
        records.append({
            "type": "outcome",
            "service": service,
            "alert": alert,
            "action": action,
            "worked": worked,
            "minutes": minutes,
            "content": content
        })
        _save_demo_records(records)
        return

    get_client().retain(
        bank_id=BANK_ID,
        content=content,
        context="live incident outcome",
        tags=[f"service:{service}"],
    )


def _record_text(record: dict) -> str:
    if record.get("type") == "incident":
        return incident_to_text(record)
    return record.get("content", "")


def _score(record: dict, query: str) -> int:
    query_words = set(query.lower().split())
    text = _record_text(record).lower()
    score = 0

    service = record.get("service", "").lower()
    if service and service in query.lower():
        score += 10

    for word in query_words:
        clean = word.strip(".,:;!?><=")
        if len(clean) > 2 and clean in text:
            score += 1

    return score


def recall_similar(query: str, max_items: int = 8) -> list[str]:
    if demo_mode():
        records = _load_demo_records()
        ranked = sorted(
            records,
            key=lambda r: _score(r, query),
            reverse=True
        )
        matches = [r for r in ranked if _score(r, query) > 0]
        return [
            _record_text(r)
            for r in matches[:max_items]
        ]

    res = get_client().recall(
        bank_id=BANK_ID,
        query=query,
        budget="mid"
    )
    items = getattr(res, "results", res) or []

    return [
        it.get("text") if isinstance(it, dict)
        else getattr(it, "text", str(it))
        for it in items[:max_items]
    ]


def reflect_patterns(query: str) -> str:
    if demo_mode():
        records = _load_demo_records()
        ranked = sorted(
            records,
            key=lambda r: _score(r, query),
            reverse=True
        )
        matches = [
            r for r in ranked
            if _score(r, query) > 0
        ]

        if not matches:
            return "No matching historical patterns found."

        patterns = []

        for record in matches:
            if record.get("type") == "incident":
                patterns.append(
                    f"Incident {record['id']}: "
                    f"Root cause: {record['root_cause']}"
                )
                for fix in record["fixes_tried"]:
                    verdict = "WORKED" if fix["worked"] else "FAILED"
                    patterns.append(
                        f"{fix['action']} -> {verdict}"
                    )
            else:
                patterns.append(record["content"])

        return "\n".join(patterns)

    res = get_client().reflect(
        bank_id=BANK_ID,
        query=query
    )
    return getattr(res, "text", None) or str(res)


def ensure_bank() -> None:
    if demo_mode():
        return

    try:
        get_client().update_bank_config(
            BANK_ID,
            reflect_mission=(
                "You are a senior SRE assistant. Identify recurring "
                "root causes, which fixes reliably worked, which "
                "failed, and risky patterns such as deploy timing."
            ),
        )
    except Exception as e:
        print(f"[warn] bank config skipped: {e}")
