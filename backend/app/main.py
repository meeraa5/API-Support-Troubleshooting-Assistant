from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional

from app.engine import ERROR_MAPPINGS, ISSUE_RULES, analyze_issue

app = FastAPI(
    title="API Support Troubleshooting Assistant",
    description="Rules-based triage for API integration support tickets",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TriageRequest(BaseModel):
    error_code: Optional[str] = Field(None, examples=["401", "429"])
    api_type: Optional[str] = Field(None, examples=["rest", "websocket", "graphql", "webhook"])
    request_payload: Optional[str] = None
    socket_issue: Optional[str] = Field(None, examples=["timeout", "tls_error", "disconnect"])
    auth_issue: Optional[str] = Field(None, examples=["invalid_key", "oauth_expired", "signature_mismatch"])
    client_language: Optional[str] = Field(None, examples=["python", "javascript", "java"])
    logs_snippet: Optional[str] = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/metadata")
def metadata():
    return {
        "error_codes": list(ERROR_MAPPINGS.keys()),
        "api_types": list(ISSUE_RULES["api_types"].keys()),
        "socket_issues": list(ISSUE_RULES["socket_issues"].keys()),
        "auth_issues": list(ISSUE_RULES["auth_issues"].keys()),
        "languages": list(ISSUE_RULES["languages"].keys()),
    }


@app.post("/api/triage")
def triage(request: TriageRequest):
    return analyze_issue(request.model_dump())
