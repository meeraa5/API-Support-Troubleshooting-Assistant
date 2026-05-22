from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _load_json(name: str) -> dict:
    with open(DATA_DIR / name, encoding="utf-8") as f:
        return json.load(f)


ERROR_MAPPINGS = _load_json("error_mappings.json")
ISSUE_RULES = _load_json("issue_rules.json")


def _normalize_error_code(code):
    if not code:
        return None
    digits = re.sub(r"\D", "", code.strip())
    return digits if digits else None


def _extract_error_from_logs(logs):
    if not logs:
        return None
    patterns = [
        r"\b(4\d{2}|5\d{2})\b",
        r"status[:\s]+(\d{3})",
        r"error[_\s]?code[:\s]+['\"]?(\d{3})",
    ]
    for pattern in patterns:
        match = re.search(pattern, logs, re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def _merge_unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        key = item.strip()
        if key and key not in seen:
            seen.add(key)
            result.append(key)
    return result


def _merge_docs(docs: list[dict]) -> list[dict]:
    seen: set[str] = set()
    result: list[dict] = []
    for doc in docs:
        url = doc.get("url", "")
        if url and url not in seen:
            seen.add(url)
            result.append(doc)
    return result


def _escalation_recommendation(level: str, signals: list[str]) -> dict:
    templates = {
        "low": {
            "action": "Handle in Tier 1",
            "rationale": "Common integration issue with documented resolution path.",
            "ticket_fields": ["error_code", "api_type", "client_language", "redacted_payload"],
        },
        "medium": {
            "action": "Tier 1 with SME consult or Tier 2 if unresolved in 1 business day",
            "rationale": "Permissions or account configuration may require internal lookup.",
            "ticket_fields": ["org_id", "api_key_id", "endpoint", "timestamp", "request_id"],
        },
        "high": {
            "action": "Escalate to Tier 2 / Engineering",
            "rationale": "Server-side or platform issue; correlation IDs needed.",
            "ticket_fields": ["X-Request-Id", "repro_steps", "region", "frequency", "logs_snippet"],
        },
    }
    base = templates.get(level, templates["low"]).copy()
    if signals:
        base["signals"] = signals
    return base


def analyze_issue(payload: dict[str, Any]) -> dict[str, Any]:
    error_code = _normalize_error_code(payload.get("error_code"))
    if not error_code:
        error_code = _extract_error_from_logs(payload.get("logs_snippet"))

    api_type = (payload.get("api_type") or "").strip().lower()
    socket_issue = (payload.get("socket_issue") or "").strip().lower()
    auth_issue = (payload.get("auth_issue") or "").strip().lower()
    client_language = (payload.get("client_language") or "").strip().lower()
    logs = payload.get("logs_snippet") or ""

    likely_causes: list[str] = []
    troubleshooting_steps: list[str] = []
    documentation: list[dict] = []
    escalation_level = "low"
    signals: list[str] = []

    if error_code and error_code in ERROR_MAPPINGS:
        mapping = ERROR_MAPPINGS[error_code]
        likely_causes.extend(mapping["likely_causes"])
        troubleshooting_steps.extend(mapping["troubleshooting_steps"])
        documentation.extend(mapping["documentation"])
        escalation_level = mapping["escalation_level"]
        response_template = mapping["response_template"]
        classification = f"HTTP {error_code} — {mapping['label']}"
    else:
        response_template = (
            "Thanks for the details. Based on what you've shared, here are our "
            "recommended troubleshooting steps. If the issue persists, please reply "
            "with a redacted request sample and any correlation IDs from the response."
        )
        classification = "General API integration issue"
        if error_code:
            signals.append(f"Unmapped error code: {error_code}")
            likely_causes.append(f"No standard playbook for HTTP {error_code} — verify against latest API changelog")

    if api_type and api_type in ISSUE_RULES["api_types"]:
        api_info = ISSUE_RULES["api_types"][api_type]
        troubleshooting_steps.extend(api_info["hints"])
        documentation.extend(api_info["docs"])
        signals.append(f"API type: {api_type}")

    if socket_issue and socket_issue in ISSUE_RULES["socket_issues"]:
        sock = ISSUE_RULES["socket_issues"][socket_issue]
        likely_causes.extend(sock["likely_causes"])
        troubleshooting_steps.extend(sock["steps"])
        signals.append(f"Socket: {socket_issue}")
        if escalation_level == "low":
            escalation_level = "medium"

    if auth_issue and auth_issue in ISSUE_RULES["auth_issues"]:
        auth = ISSUE_RULES["auth_issues"][auth_issue]
        likely_causes.extend(auth["likely_causes"])
        troubleshooting_steps.extend(auth["steps"])
        signals.append(f"Auth: {auth_issue}")

    if client_language and client_language in ISSUE_RULES["languages"]:
        lang = ISSUE_RULES["languages"][client_language]
        documentation.append({"title": f"{client_language.title()} SDK", "url": lang["sample"]})
        troubleshooting_steps.append(f"SDK install: {lang['sdk']}")
        troubleshooting_steps.append(f"Compare against language tutorial: {lang['sample']}")

    if logs:
        log_lower = logs.lower()
        if "timeout" in log_lower or "timed out" in log_lower:
            likely_causes.append("Request or connection timeout detected in logs")
            troubleshooting_steps.append("Increase client timeout; verify network path and payload size")
        if "certificate" in log_lower or "ssl" in log_lower or "tls" in log_lower:
            likely_causes.append("TLS/SSL issue suggested in logs")
            troubleshooting_steps.append("Validate certificate chain and TLS version (1.2+)")
        if "cors" in log_lower:
            likely_causes.append("Browser CORS policy blocking the request")
            troubleshooting_steps.append("Call API from backend or configure allowed origins; CORS does not apply to server-side clients")

    request_payload = payload.get("request_payload") or ""
    if request_payload:
        if "password" in request_payload.lower() or "secret" in request_payload.lower():
            signals.append("Payload may contain secrets — remind client to rotate if shared")
        troubleshooting_steps.append("Validate JSON schema and required fields against API reference")

    checklist = _build_checklist(api_type, error_code, socket_issue, auth_issue)

    return {
        "classification": classification,
        "likely_causes": _merge_unique(likely_causes)[:8],
        "troubleshooting_steps": _merge_unique(troubleshooting_steps)[:12],
        "documentation": _merge_docs(documentation),
        "escalation": _escalation_recommendation(escalation_level, signals),
        "response_template": response_template,
        "checklist": checklist,
        "detected_error_code": error_code,
    }


def _build_checklist(api_type, error_code, socket_issue, auth_issue):
    items = [
        {"id": "repro", "label": "Reproduce issue with minimal request", "required": True},
        {"id": "docs", "label": "Compare against latest API documentation", "required": True},
        {"id": "env", "label": "Confirm correct environment (sandbox vs production)", "required": True},
        {"id": "auth", "label": "Verify authentication headers and key validity", "required": True},
    ]
    if api_type == "websocket" or socket_issue:
        items.append({"id": "socket", "label": "Capture WebSocket close code and handshake headers", "required": True})
    if auth_issue:
        items.append({"id": "auth_detail", "label": "Walk through auth troubleshooting playbook", "required": True})
    if error_code and error_code.startswith("5"):
        items.append({"id": "request_id", "label": "Collect X-Request-Id / correlation ID from response", "required": True})
    items.append({"id": "template", "label": "Send standardized response template to client", "required": False})
    items.append({"id": "escalate", "label": "Create escalation ticket if unresolved", "required": False})
    return items
