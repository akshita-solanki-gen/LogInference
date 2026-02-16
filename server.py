"""Mock Fix-Error API server.

Run:
    uvicorn server:app --reload --port 8000

POST /api/fix-error  ->  echoes the request body with a success/fail status.
POST /api/logs       ->  returns the content of Logs/updated-logs.json (mock log server).
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI(title="Tea-Bug AI Fix Service (Mock)")

_LOGS_PATH = Path(__file__).resolve().parent / "Logs" / "updated-logs.json"


@app.post("/api/logs")
async def get_logs(request: Request) -> JSONResponse:
    """Mock log server endpoint -- accepts log query params and returns logs."""
    try:
        body: dict[str, Any] = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"status": "fail", "message": "Invalid JSON payload"},
        )

    account_id = body.get("account_id", "unknown")
    print(f"[Server] Received account_id: {account_id}")

    try:
        data = json.loads(_LOGS_PATH.read_text(encoding="utf-8"))
        return JSONResponse(status_code=200, content=data)
    except FileNotFoundError:
        return JSONResponse(
            status_code=404,
            content={"status": "fail", "message": "Log file not found"},
        )


@app.post("/api/fix-error")
async def fix_error(request: Request) -> JSONResponse:
    try:
        body: dict[str, Any] = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"status": "fail", "message": "Invalid JSON payload"},
        )

    response_payload = {
        "fix_id": str(uuid.uuid4()),
        "status": "success",
        "request_body": body,
        "pr_url": "https://git.int.avast.com/ngmp/nmp/pull/6943",
        "message": "Fix request received",
    }
    return JSONResponse(status_code=200, content=response_payload)
