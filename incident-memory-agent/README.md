# IncidentMemory

On-call copilot website (FastAPI backend + web frontend) that remembers every incident, which fixes worked or failed, and recurring patterns, using Hindsight memory.

## Structure
- `backend/main.py` FastAPI: `/api/triage`, `/api/compare`, `/api/outcome`, `/api/seed`, `/api/incidents`, `/api/health`
- `backend/memory.py` Hindsight retain / recall / reflect
- `backend/agent.py` Groq LLM triage with retries
- `frontend/index.html` single-page UI (served by the backend at `/`)

## Run
1. Start Hindsight (Docker image on :8888, or Hindsight Cloud with promo `MEMHACK1218`).
2. `cp .env.example .env` and set `GROQ_API_KEY` (plus Hindsight URL/key for Cloud).
3. `cd backend && pip install -r requirements.txt`
4. `uvicorn main:app --reload` then open http://localhost:8000
5. Click "Seed past incidents", then "Compare: memory OFF vs ON".

## Demo flow
Compare view shows generic advice vs memory-grounded advice (cites INC-1001/1005, says restart fails, raising max_connections works, flags the Friday-deploy pattern). Log an outcome, re-run, see it reflected.

## How Hindsight is used
- `retain`: post-mortems and live outcomes (tagged by service/severity)
- `recall`: similar past incidents for a new alert
- `reflect`: cross-incident patterns
