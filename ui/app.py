"""Demo screen: a customer sends a complaint, a reviewer decides escalated cases.

    uvicorn ui.app:app --port 8001      (the backend must be running on port 8000)

This server stores no tokens. It passes what the browser sends on to the backend.
"""

import json
import sys
import threading
from pathlib import Path

import requests
from fastapi import FastAPI, Header
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))

import agent  # noqa: E402
import tools  # noqa: E402

app = FastAPI(title="Dispute assistant demo")

# The agent keeps the customer token in a global, so handle one complaint at a time.
# Without this, two customers at once could use each other's token.
agent_lock = threading.Lock()


class Complaint(BaseModel):
    msisdn: str = Field(min_length=1, max_length=20)
    token: str = Field(min_length=1, max_length=200)
    message: str = Field(min_length=1, max_length=1000)


def as_result(text: str) -> dict:
    """The model sometimes answers in plain text; always give the screen the same shape."""
    try:
        data = json.loads(text)
        if isinstance(data, dict) and data.get("customer_message"):
            return data
    except ValueError:
        pass
    return {"decision": "INFO", "reason": "", "actions_taken": [], "customer_message": text}


@app.get("/")
def page() -> FileResponse:
    return FileResponse(Path(__file__).with_name("index.html"))


@app.post("/api/complaint")
def complaint(body: Complaint) -> dict:
    with agent_lock:
        try:
            return as_result(agent.run_agent(body.msisdn, body.message, body.token))
        finally:
            tools.set_customer_token("")


def forward(method: str, path: str, authorization: str | None, body: dict | None = None) -> JSONResponse:
    try:
        response = requests.request(
            method, f"{tools.BACKEND_URL}{path}", json=body, timeout=tools.TIMEOUT,
            headers={"Authorization": authorization or ""},
        )
        return JSONResponse(response.json(), status_code=response.status_code)
    except (requests.RequestException, ValueError):
        return JSONResponse({"detail": "The backend is not reachable"}, status_code=502)


@app.get("/api/reviews")
def reviews(authorization: str | None = Header(default=None)) -> JSONResponse:
    return forward("GET", "/reviewer/escalations", authorization)


class Decision(BaseModel):
    decision: str
    note: str


@app.post("/api/reviews/{case_id}")
def decide(case_id: int, body: Decision, authorization: str | None = Header(default=None)) -> JSONResponse:
    return forward("POST", f"/reviewer/escalations/{case_id}/decision", authorization, body.model_dump())
