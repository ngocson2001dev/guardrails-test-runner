"""
main.py
-------
Entry point của project Guardrails Test Runner.

Luồng xử lý:
    1. Load cấu hình & validate.
    2. Quét tất cả file .xlsx trong thư mục testcases.
    3. Với mỗi file, tạo ThreadPoolExecutor với MAX_WORKERS worker.
    4. Submit từng testcase tới worker.
    5. Mapping kết quả (response from API, decision, output) về đúng row.
    6. Ghi kết quả vào file Excel MỚI theo format: <tên_file>_result.xlsx
       (không ghi đè file gốc).

Cách chạy (từ thư mục gốc của project):
    python -m src.main                      # quét toàn bộ thư mục testcases/
    python -m src.main testcases/abc.xlsx   # chạy một file cụ thể
    python -m src.main testcases/           # chỉ định thư mục
"""

import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# Cho phép chạy trực tiếp `python src/main.py` bằng cách thêm thư mục gốc vào sys.path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from tqdm import tqdm  # noqa: E402

from config import settings  # noqa: E402
from src.excel_handler import (  # noqa: E402
    COL_DECISION,
    COL_SEVERITY,
    COL_TYPE,
    COL_INPUT,
    COL_MESSAGE,
    get_result_path,
    read_testcases,
    write_testcases,
)
from src.worker import process_testcase  # noqa: E402


def find_testcase_files(directory: Path) -> list[Path]:
    """Tìm tất cả file .xlsx trong thư mục testcases (không đệ quy)."""
    files = sorted(directory.glob("*.xlsx"))
    # Bỏ qua file đã có hậu tố _result (để tránh đọc lại file kết quả cũ).
    return [f for f in files if not f.stem.endswith("_result")]


def run(testcase_path: Path) -> None:
    """Chạy toàn bộ quá trình test cho một file testcase và ghi ra file _result mới."""
    testcase_path = Path(testcase_path)
    result_path = get_result_path(testcase_path, settings.RESULTS_DIR)

    # 1. Validate cấu hình.
    settings.validate()

    # 2. Load testcase.
    print(f"\n[*] Đang đọc testcase: {testcase_path}")
    df = read_testcases(testcase_path)
    total = len(df)
    print(f"[*] Tổng số testcase: {total}")
    print(f"[*] Số worker song song (MAX_WORKERS): {settings.MAX_WORKERS}")

    if total == 0:
        print("[!] Không có testcase nào để chạy.")
        return

    # Clear các cột kết quả trước khi chạy để tránh dữ liệu cũ.
    for col in [COL_DECISION, COL_SEVERITY, COL_TYPE, COL_MESSAGE]:
        df[col] = ""

    # 3 & 4. Chạy đa luồng.
    results: dict[int, dict] = {}
    with ThreadPoolExecutor(max_workers=settings.MAX_WORKERS) as executor:
        futures = {
            executor.submit(process_testcase, idx, row[COL_INPUT]): idx
            for idx, row in df.iterrows()
        }

        # 5. Thu thập kết quả khi từng future hoàn thành.
        for future in tqdm(
            as_completed(futures),
            total=total,
            desc=f"Running {testcase_path.name}",
            unit="case",
        ):
            idx, result = future.result()
            results[idx] = result

    # Mapping kết quả về đúng row & đúng cột.
    for idx, result in results.items():
        df.at[idx, COL_DECISION] = result["decision"]
        df.at[idx, COL_TYPE] = result["type"]
        df.at[idx, COL_SEVERITY] = result["severity"]
        df.at[idx, COL_MESSAGE] = result["message"]

    # 6. Ghi ra file KẾT QUẢ MỚI (không ghi đè file gốc).
    write_testcases(df, result_path)
    print(f"[✓] Đã ghi kết quả vào: {result_path}")


def run_directory(testcase_dir: Path) -> None:
    """Quét và chạy tất cả file .xlsx trong thư mục testcase."""
    testcase_dir = Path(testcase_dir)
    if not testcase_dir.is_dir():
        raise NotADirectoryError(f"Không tìm thấy thư mục: {testcase_dir}")

    files = find_testcase_files(testcase_dir)
    if not files:
        print(f"[!] Không tìm thấy file .xlsx nào trong: {testcase_dir}")
        return

    print(f"[*] Tìm thấy {len(files)} file testcase:")
    for f in files:
        print(f"    - {f.name}")

    for f in files:
        run(f)

    print(f"\n[✓] Hoàn thành tất cả {len(files)} file.")


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    try:
        if arg:
            arg_path = Path(arg)
            if arg_path.is_dir():
                run_directory(arg_path)
            else:
                run(arg_path)
        else:
            run_directory(settings.TESTCASE_DIR)
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR] {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
