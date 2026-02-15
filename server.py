"""Mock Fix-Error API server.

Run:
    uvicorn server:app --reload --port 8000

POST /api/fix-error  ->  echoes the request body with a success/fail status.
"""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI(title="Tea-Bug AI Fix Service (Mock)")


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
        "message": "Fix request received",
    }
    return JSONResponse(status_code=200, content=response_payload)
