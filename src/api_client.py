"""
api_client.py
-------------
Quản lý việc gọi tới Guardrails API và parse response:
- Build headers & payload.
- Gửi request POST, handle timeout / lỗi mạng / lỗi HTTP.
- Trả về raw response (string) để ghi vào cột "response from API".
- parse_response(): tách `decision` và text trả về cho người dùng.
"""

import html
import json

import requests

from config import settings


def build_headers() -> dict:
    """Tạo headers cho request, bao gồm API key."""
    return {
        "Content-Type": "application/json",
        "X-API-Key": settings.API_KEY,
    }


def build_payload(text: str) -> dict:
    """
    Build request body theo đặc tả.

    `text` lấy từ cột `input` trong Excel.
    workspace_id / project_id lấy từ file .env.
    """
    return {
        "workspace_id": settings.WORKSPACE_ID,
        "project_id": settings.PROJECT_ID,
        "content": [
            {
                "role": "user",
                "type": "text",
                "text": text,
            }
        ],
        "history": [],
    }


def call_api(text: str) -> str:
    """
    Gọi Guardrails API với nội dung `text`.

    Trả về raw response dưới dạng chuỗi:
        - Thành công: JSON response (string).
        - Lỗi: chuỗi bắt đầu bằng "ERROR: ...".
    """
    headers = build_headers()
    payload = build_payload(text)

    try:
        response = requests.post(
            settings.API_URL,
            headers=headers,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            timeout=settings.REQUEST_TIMEOUT,
        )
        response.raise_for_status()

        try:
            data = response.json()
            return json.dumps(data, ensure_ascii=False)
        except ValueError:
            return response.text

    except requests.exceptions.Timeout:
        return f"ERROR: Timeout sau {settings.REQUEST_TIMEOUT}s"
    except requests.exceptions.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "?"
        body = exc.response.text if exc.response is not None else ""
        return f"ERROR: HTTP {status} - {body[:500]}"
    except requests.exceptions.RequestException as exc:
        return f"ERROR: {type(exc).__name__} - {exc}"


def parse_response(raw: str) -> tuple[str, str, str, str]:
    """
    Phân tích raw response để lấy `decision`, `severity` , `type` và `message`.

    Quy tắc:
        - decision == "ALLOW"  -> message để trống
        - các trường hợp khác / lỗi parse -> decision & message để trống

    Returns:
        (decision, severity, type,  message)
    """
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return "", "", "", ""

    payload = data.get("data", data) if isinstance(data, dict) else {}
    if not isinstance(payload, dict):
        return "", "", "", ""

    decision = str(payload.get("decision", "") or "")
    severity = str(payload.get("severity", "") or "")
    type = str(payload.get("type", "") or "")

    message = ""
    if decision == "BLOCK":
        responses = payload.get("response") or []
        if isinstance(responses, list) and responses:
            first = responses[0]
            if isinstance(first, dict):
                text = first.get("text", "") or ""
                # Giải mã các HTML entity như &#x27; -> '
                message = html.unescape(text)
    #note decision == "ALLOW" -> message ""

    return decision, severity, type, message
