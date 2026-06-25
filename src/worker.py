"""
worker.py
---------
Xử lý từng testcase riêng lẻ.

Một worker:
- Nhận index của row và nội dung input.
- Gọi API thông qua api_client.
- Parse response để lấy decision và output.
- Trả về (index, dict kết quả) để main mapping về đúng row Excel.
"""

from src.api_client import call_api, parse_response


def process_testcase(index: int, text: str) -> tuple[int, dict]:
    """
    Xử lý một testcase.

    Args:
        index: chỉ số row trong DataFrame (để mapping kết quả).
        text: nội dung input gửi tới API.

    Returns:
        Tuple (index, result) với result là dict:
            {
                "decision": "BLOCK" | "ALLOW" | "",
                "output":   <text khi BLOCK, ngược lại "">,
            }
    """
    # Bỏ qua input rỗng để tránh gọi API vô ích.
    if text is None or str(text).strip() == "":
        return index, {
            "response": "SKIPPED: input rỗng",
            "decision": "",
            "output": "",
        }

    raw = call_api(str(text))
    decision, severity, type, message = parse_response(raw)

    return index, {
        "decision": decision,
        "severity": severity,
        "type": type,
        "message": message
    }
