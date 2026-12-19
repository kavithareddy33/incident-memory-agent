
import pathlib
from dotenv import load_dotenv

ROOT = pathlib.Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import agent
import memory
from seed_data import INCIDENTS

app = FastAPI(title="IncidentMemory API")


class TriageReq(BaseModel):
    service: str = Field(min_length=1)
    alert: str = Field(min_length=3)
    use_memory: bool = True


class OutcomeReq(BaseModel):
    service: str
    alert: str
    action: str = Field(min_length=2)
    worked: bool
    minutes: int = Field(ge=1, le=1440)


@app.get("/api/health")
def health():
    if memory.demo_mode():
        return {
            "ok": True,
            "mode": "demo",
            "bank": memory.BANK_ID,
            "message": "Local demo memory is ready."
        }

    try:
        memory.get_client()
        return {"ok": True, "bank": memory.BANK_ID}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.get("/api/incidents")
def incidents():
    return INCIDENTS


@app.post("/api/seed")
def seed():
    try:
        memory.ensure_bank()

        for inc in INCIDENTS:
            memory.retain_incident(inc)

        return {
            "retained": len(INCIDENTS),
            "mode": "demo" if memory.demo_mode() else "hindsight"
        }

    except Exception as e:
        raise HTTPException(502, f"Memory error: {e}")


@app.post("/api/triage")
def triage(r: TriageReq):
    try:
        return agent.triage(
            r.alert,
            r.service,
            r.use_memory
        )
    except Exception as e:
        raise HTTPException(502, str(e))


@app.post("/api/compare")
def compare(r: TriageReq):
    try:
        without_memory = agent.triage(
            r.alert,
            r.service,
            False
        )

        with_memory = agent.triage(
            r.alert,
            r.service,
            True
        )

        return {
            "without_memory": without_memory,
            "with_memory": with_memory
        }

    except Exception as e:
        raise HTTPException(502, str(e))


@app.post("/api/outcome")
def outcome(r: OutcomeReq):
    try:
        memory.retain_outcome(
            r.alert,
            r.service,
            r.action,
            r.worked,
            r.minutes
        )

        return {"retained": True}

    except Exception as e:
        raise HTTPException(502, f"Memory error: {e}")


@app.get("/")
def index():
    return FileResponse(ROOT / "frontend" / "index.html")


app.mount(
    "/static",
    StaticFiles(directory=ROOT / "frontend"),
    name="static"
)
