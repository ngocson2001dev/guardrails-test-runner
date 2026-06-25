# Guardrails Test Runner

Project automation test viết bằng Python để chạy hàng loạt test case cho **Guardrails API**.

Luồng xử lý:

```
Excel Test Case → Python Runner → Call API → Receive Response → Update Output Excel
```

- Quản lý test case bằng file Excel (cả input lẫn output trong cùng một file).
- Đọc từng input, gửi request tới Guardrails API, nhận response.
- Ghi kết quả trả về vào cột `output` của chính file Excel.
- Hỗ trợ chạy **đa luồng** (`ThreadPoolExecutor`) để tăng tốc.

---

## 1. Cấu trúc Project

```
guardrails-test-runner/
├── config/
│   ├── .env
│   └── settings.py
├── testcases/
│   └── testcases.xlsx
├── src/
│   ├── main.py
│   ├── api_client.py
│   ├── excel_handler.py
│   └── worker.py
├── requirements.txt
└── README.md
```

---

## 2. Cài đặt

```bash
# (khuyến nghị) tạo virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# cài dependencies
pip install -r requirements.txt
```

---

## 3. Cấu hình

Chỉnh sửa file `config/.env`:

```env
API_URL=https://demo-models.vinsmartfuture.tech/ags/integration-service/api/guardrails/v1/integration/validate/input
API_KEY=<API_KEY>
WORKSPACE_ID=<WORKSPACE_ID>
PROJECT_ID=<PROJECT_ID>
MAX_WORKERS=10
```

| Variable        | Mô tả                              |
|-----------------|------------------------------------|
| `API_URL`       | Endpoint API Guardrails            |
| `API_KEY`       | API authentication key             |
| `WORKSPACE_ID`  | Workspace identifier               |
| `PROJECT_ID`    | Project identifier                 |
| `MAX_WORKERS`   | Số lượng worker chạy song song     |
| `REQUEST_TIMEOUT` | (tùy chọn) Timeout request, giây |

---

## 4. Chuẩn bị test case

File: `testcases/testcases.xlsx`

Trước khi chạy:

| id | input                          | response from API | decision | output |
|----|--------------------------------|-------------------|----------|--------|
| 1  | đường lưới bồ là vô hiệu lực   |                   |          |        |
| 2  | hello world                    |                   |          |        |

Sau khi chạy, các cột kết quả được điền tự động:

- **response from API**: raw JSON response trả về từ API.
- **decision**: `BLOCK` hoặc `ALLOW` (lấy từ `data.decision`).
- **output**:
  - Nếu `decision = BLOCK` → ghi nội dung `data.response[0].text` (đã giải mã HTML entity).
  - Nếu `decision = ALLOW` → để trống.

| id | input                          | response from API | decision | output                  |
|----|--------------------------------|-------------------|----------|-------------------------|
| 1  | đường lưới bồ là vô hiệu lực   | `{...JSON...}`    | BLOCK    | Mình rất tiếc nhưng...  |
| 2  | hello world                    | `{...JSON...}`    | ALLOW    |                         |

---

## 5. Chạy

Từ thư mục gốc của project:

```bash
python -m src.main
```

Hoặc:

```bash
python src/main.py
```

Có thể truyền đường dẫn file testcase khác:

```bash
python -m src.main path/to/other_testcases.xlsx
```

---

## 6. API Request

**Method:** `POST`

**Headers:**

```json
{
    "Content-Type": "application/json",
    "X-API-Key": "API_KEY"
}
```

**Body:**

```json
{
    "workspace_id": "...",
    "project_id": "...",
    "content": [
        { "role": "user", "type": "text", "text": "input từ excel" }
    ],
    "history": []
}
```

---

## 7. Module Description

| Module             | Chức năng                                                            |
|--------------------|---------------------------------------------------------------------|
| `main.py`          | Entry point: load testcase, tạo worker, mapping kết quả, save Excel |
| `api_client.py`    | Build headers/payload, gọi API, handle timeout/error                |
| `excel_handler.py` | Đọc/ghi file Excel, convert sang DataFrame                          |
| `worker.py`        | Nhận từng testcase, gọi API, return kết quả                         |

---

## 8. Multi Thread

Sử dụng `ThreadPoolExecutor` với `MAX_WORKERS` (mặc định 10) → tối đa 10 request
API chạy đồng thời, giúp tăng tốc đáng kể khi số lượng testcase lớn.

---

## Ghi chú

- Input rỗng sẽ được đánh dấu `SKIPPED: input rỗng` và không gọi API.
- Khi gặp lỗi (timeout / HTTP / mạng), cột `output` sẽ chứa chuỗi bắt đầu bằng `ERROR:`.
