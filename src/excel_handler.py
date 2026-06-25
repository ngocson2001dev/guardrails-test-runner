"""
excel_handler.py
----------------
Đọc và ghi file Excel testcase.

- Đọc file Excel thành pandas DataFrame.
- Đảm bảo các cột bắt buộc tồn tại:
    id, input, response from API, decision, output
- Ghi DataFrame (đã cập nhật kết quả) trở lại file Excel.
"""

from pathlib import Path

import pandas as pd

COL_ID = "id"
COL_INPUT = "input"
COL_DECISION = "decision_result"
COL_SEVERITY = "severity_result"
COL_TYPE = "type_result"
COL_MESSAGE = "message_result"

# Các cột kết quả sẽ được ghi sau khi gọi API.
RESULT_COLUMNS = [ COL_DECISION, COL_SEVERITY, COL_TYPE, COL_MESSAGE]


def read_testcases(path: str | Path) -> pd.DataFrame:
    """
    Đọc file Excel testcase và trả về DataFrame.

    - Tìm cột `input` không phân biệt hoa/thường.
    - Tự sinh cột `id` nếu thiếu.
    - Tự thêm các cột kết quả (response from API, decision, output) nếu chưa có.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file testcase: {path}")

    df = pd.read_excel(path, engine="openpyxl")

    # Chuẩn hoá: bỏ khoảng trắng thừa ở tên cột (giữ nguyên chữ hoa/thường).
    df.columns = [str(c).strip() for c in df.columns]

    # Tìm cột input không phân biệt hoa thường, đổi tên về chuẩn 'input'.
    input_col = next((c for c in df.columns if c.lower() == COL_INPUT), None)
    if input_col is None:
        raise ValueError(
            f"File Excel phải có cột '{COL_INPUT}'. Các cột hiện có: {list(df.columns)}"
        )
    if input_col != COL_INPUT:
        df = df.rename(columns={input_col: COL_INPUT})

    # Ô input rỗng khi đọc từ Excel sẽ là NaN -> chuẩn hoá về chuỗi rỗng,
    # để worker nhận diện đúng và bỏ qua (SKIP) thay vì gọi API.
    df[COL_INPUT] = df[COL_INPUT].fillna("").astype(str)

    # Tự sinh id nếu thiếu.
    if not any(c.lower() == COL_ID for c in df.columns):
        df.insert(0, COL_ID, range(1, len(df) + 1))

    # Đảm bảo các cột kết quả tồn tại và ở kiểu object (chứa chuỗi tuỳ ý).
    for col in RESULT_COLUMNS:
        if col not in df.columns:
            df[col] = ""
        df[col] = df[col].astype("object")

    return df


def get_result_path(input_path: str | Path, results_dir: str | Path | None = None) -> Path:
    """
    Tạo đường dẫn file kết quả từ file input.

    Ví dụ: input_path='testcases/abc.xlsx' → 'results/abc_result.xlsx'
    Nếu results_dir=None thì đặt file kết quả cùng thư mục với file input.
    """
    input_path = Path(input_path)
    result_name = f"{input_path.stem}_result{input_path.suffix}"
    if results_dir is not None:
        return Path(results_dir) / result_name
    return input_path.parent / result_name


def write_testcases(df: pd.DataFrame, path: str | Path) -> None:
    """Ghi DataFrame ra file Excel (tạo mới hoặc ghi đè)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(path, index=False, engine="openpyxl")
