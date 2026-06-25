"""
settings.py
-----------
Load và validate cấu hình môi trường từ file config/.env.

Tất cả các module khác import biến cấu hình từ đây thay vì gọi os.getenv
trực tiếp, để đảm bảo cấu hình được load và kiểm tra tại một nơi duy nhất.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Resolve các đường dẫn quan trọng dựa trên vị trí file này (config/settings.py)
# ---------------------------------------------------------------------------
CONFIG_DIR = Path(__file__).resolve().parent          # .../guardrails-test-runner/config
BASE_DIR = CONFIG_DIR.parent                           # .../guardrails-test-runner
ENV_PATH = CONFIG_DIR / ".env"

# Thư mục chứa file testcase và thư mục lưu kết quả
TESTCASE_DIR = BASE_DIR / "testcases"
RESULTS_DIR = BASE_DIR / "results"

# Đường dẫn mặc định tới file testcase (giữ lại để tương thích ngược)
TESTCASE_PATH = TESTCASE_DIR / "testcases.xlsx"

# Load biến môi trường từ file .env
load_dotenv(dotenv_path=ENV_PATH)


def _get_env(name: str, default: str | None = None, required: bool = False) -> str:
    """Đọc một biến môi trường, raise lỗi rõ ràng nếu thiếu biến bắt buộc."""
    value = os.getenv(name, default)
    if required and (value is None or value == "" or value.startswith("<")):
        raise RuntimeError(
            f"Thiếu cấu hình bắt buộc '{name}'. "
            f"Vui lòng thiết lập trong file: {ENV_PATH}"
        )
    return value


# ---------------------------------------------------------------------------
# Các biến cấu hình
# ---------------------------------------------------------------------------
API_URL: str = _get_env("API_URL", required=True)
API_KEY: str = _get_env("API_KEY", required=True)
WORKSPACE_ID: str = _get_env("WORKSPACE_ID", required=True)
PROJECT_ID: str = _get_env("PROJECT_ID", required=True)

# Số worker chạy song song. Nếu không hợp lệ thì fallback về 10.
try:
    MAX_WORKERS: int = int(_get_env("MAX_WORKERS", "10"))
    if MAX_WORKERS < 1:
        MAX_WORKERS = 1
except (TypeError, ValueError):
    MAX_WORKERS = 10

# Timeout (giây) cho mỗi request API
REQUEST_TIMEOUT: int = int(_get_env("REQUEST_TIMEOUT", "30"))


def validate() -> None:
    """Gọi tường minh để kiểm tra toàn bộ cấu hình bắt buộc đã sẵn sàng."""
    _get_env("API_URL", required=True)
    _get_env("API_KEY", required=True)
    _get_env("WORKSPACE_ID", required=True)
    _get_env("PROJECT_ID", required=True)
