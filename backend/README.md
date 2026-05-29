# Project 3: BUILD A BANKING AI-AGENTS

**Sinh viên thực hiện:** Đặng Lê Đức Thịnh

**MSSV:** 23120360

**Khoa:** Công nghệ thông tin

**Trường:** Đại học Khoa học Tự nhiên, ĐHQG-HCM

## 1. Tổng quan

### 1.1 Mục tiêu đồ án

Đồ án này xây dựng một **Hệ thống Tác nhân AI Ngân hàng (Banking AI Agentic System)** — một quy trình hỗ trợ khách hàng thông minh, có khả năng tự động xử lý các yêu cầu liên quan đến dịch vụ ngân hàng. Hệ thống tiếp nhận tin nhắn ngôn ngữ tự nhiên, phát hiện ý định, tra cứu chính sách phù hợp, tạo câu trả lời có căn cứ và đưa ra quyết định hành động cuối cùng với từng yêu cầu cụ thể của khách hàng.

---

### 1.2 Các tính năng chính

- **Phát hiện ý định:** Sử dụng mô hình **Qwen3-4B-Base + LoRA** được fine-tune với Unsloth trên bộ dữ liệu Banking77 (77 loại ý định ngân hàng).
- **Sinh câu trả lời:** Sử dụng mô hình ngôn ngữ lớn phục vụ qua **Ollama** (với mô hình `gpt-oss:20b`).
- **Hỗ trợ đa ngôn ngữ:** Tự động phát hiện ngôn ngữ đầu vào, dịch sang tiếng Anh để xử lý, sau đó dịch câu trả lời về ngôn ngữ gốc mà khách hàng đã dùng để đặt câu hỏi.
- **Định tuyến thông minh:** Phân loại mỗi yêu cầu thành một trong ba hành động: `reply` (tự trả lời), `ask_more` (hỏi thêm thông tin), hoặc `escalate` (chuyển cho nhân viên ngân hàng tiếp tục xử lí).
- **Giao diện chat:** Trang web tương tác (`chat.html`) để kiểm thử trực tiếp trên trình duyệt

---

## 2. Quy trình hoạt động (Workflow)

Mỗi tin nhắn mà hệ thống nhận được từ khách hàng được xử lý tuần tự qua **7 node** (node Language được dùng 2 lần) do `app/agent/orchestrator.py` điều phối:

```
Tin nhắn khách hàng (POST /agent/respond)
        │
        ▼
┌─────────────────────────┐
│  Node 0 — Language      │  Phát hiện ngôn ngữ của tin nhắn đầu vào (langdetect)
│  (language_node.py)     │  Dịch sang tiếng Anh nếu đầu vào không phải tiếng Anh (Ollama)
└────────┬────────────────┘
         │ Văn bản tiếng Anh
         ▼
┌─────────────────────────┐
│  Node 1 — Intent        │  Mô hình Qwen3-4B-Base + LoRA → Dự đoán ý định
│  (intent_node.py)       │  Dự phòng: keyword rule matching
└────────┬────────────────┘  
         │
         ▼
┌─────────────────────────┐
│  Node 2 — Priority      │  Tính điểm từ khóa
│  (priority_node.py)     │  → Mức độ ưu tiên: THẤP / TRUNG BÌNH / CAO
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│  Node 3 — Policy        │  Tra cứu policies.py theo ý định
│  (policy_node.py)       │  → Trả về tiêu đề và nội dung chính sách
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│  Node 4 — Draft         │  Ollama LLM (gpt-oss:20b) → Sinh câu trả lời có căn cứ theo chính sách
│  (draft_node.py)        │  Dự phòng: Chuẩn bị sẵn một template cố định nếu LLM không hoạt động
└────────┬────────────────┘  
         │
         ▼
┌─────────────────────────┐
│  Node 5 — Validation    │  Kiểm tra: độ dài, độ tin cậy ý định, liên kết với chính sách
│  (validation_node.py)   │  
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│  Node 6 — Router        │  Ưu tiên CAO      → ESCALATE
│  (router_node.py)       │  Thiếu thông tin  → ASK_MORE
└────────┬────────────────┘  Tất cả đạt       → REPLY
         │
         ▼ 
┌─────────────────────────┐
│  Node 7 — Language      │  Dịch câu trả lời về ngôn ngữ gốc (nếu input không phải tiếng Anh)
│  (language_node.py)     │  của khách hàng bằng Ollama LLM
└─────────────────────────┘
         │
         ▼
    AgentResponse (JSON)
    ├── action: "reply" | "ask_more" | "escalate"
    ├── reply / clarification_question / escalation_reason
    └── trace (toàn bộ output trung gian để có thể dễ dàng debug)
```

### Bảng quyết định định tuyến

| Điều kiện                           | Hành động                                               |
| -------------------------------------- | ---------------------------------------------------------- |
| `priority == HIGH`                   | **ESCALATE** — chuyển ngay cho nhân viên         |
| `intent.is_clear == False`           | **ASK_MORE** — yêu cầu khách làm rõ            |
| `draft.missing_info != []`           | **ASK_MORE** — yêu cầu thông tin còn thiếu     |
| Validation thất bại (nghiêm trọng) | **ESCALATE** — chất lượng phản hồi không đủ |
| Tất cả kiểm tra đạt               | **REPLY** — gửi câu trả lời tự động          |

---

## 3. Cấu trúc dự án

```
banking-agentic/
├── run.py                             # Điểm khởi động — khởi chạy FastAPI server
├── chat.html                          # Giao diện khung chat trên trình duyệt
├── requirements.txt                   # Các thư viện Python cần thiết
├── .env.example            	       # File  mẫu cấu hình môi trường (URL, tên model)
├── .gitignore   
├── notebooks/
│   ├── Ollama-Pinggy.ipynb            # Colab #1: Ollama LLM Server
│   └── intent_inference_server.ipynb  # Colab #2: Intent Inference Server
├── examples/
│   └── sample_requests.json           # Các câu ví dụ để kiểm thử (đa ngôn ngữ)
└── app/
    ├── main.py                        # FastAPI app + CORS + các endpoint
    ├── agent/
    │   └── orchestrator.py            # Điều phối pipeline (7 node)
    ├── clients/
    │   ├── base.py                    # Interface trừu tượng cho model client
    │   └── ollama_client.py           # HTTP client gọi Ollama /api/chat
    ├── core/
    │   ├── settings.py                # Cấu hình tập trung
    │   └── schemas.py                 # Pydantic schema I/O cho tất cả các node
    ├── data/
    │   └── policies.py                # Cơ sở dữ liệu FAQ / chính sách ngân hàng
    └── nodes/
        ├── language_node.py           # Phát hiện ngôn ngữ + dịch thuật
        ├── intent_node.py             # Phân loại ý định (API hoặc rules)
        ├── priority_node.py           # Đánh giá mức độ ưu tiên
        ├── policy_node.py             # Tra cứu chính sách
        ├── draft_node.py              # Soạn thảo câu trả lời
        ├── validation_node.py         # Kiểm tra chất lượng phản hồi
        └── router_node.py             # Quyết định hành động cuối cùng
```

---

## 4. Hướng dẫn cài đặt và chạy

### Bước 1 — Cài đặt thư viện

```bash
pip install -r requirements.txt
```

Kiểm tra các thư viện đã cài đặt đủ chưa:

```bash
python -c "import fastapi, uvicorn, pydantic_settings, langdetect, requests; print('OK')"
```

---

### Bước 2 — Cấu hình file `.env`

Để thiết lập môi trường, cần khởi chạy 2 server AI trên Google Colab để lấy URL kết nối, sau đó cấu hình vào file `.env`.

**1. Chạy Colab #1: Ollama LLM Server**

- Upload `Ollama-Pinggy.ipynb` lên Google Colab, chọn runtime **GPU (T4)**.
- Chạy tất cả các cell — chờ Ollama pull model.
- Sao chép URL Pinggy được in ra (vd. `http://xxxx.a.free.pinggy.link`).

**2. Chạy Colab #2: Intent Inference Server**

- Upload `intent_inference_server.ipynb` lên Google Colab, chọn runtime **GPU (T4)**.
- Chạy tất cả các cell — chờ model tải xong.
- Sao chép URL Pinggy được in ra (vd. `https://xxxx.a.free.pinggy.link`).

**3. Cập nhật file `.env`**

```env
# Ollama LLM server
OLLAMA_BASE_URL=http://<pinggy-url-#1>

# Qwen3-LoRA intent inference server
INTENT_API_URL=https://<pinggy-url-#2>
```

> **Chế độ offline:** Nếu để trống cả hai URL, hệ thống sẽ tự động chuyển sang dùng luật từ khóa (keyword rules) để phát hiện ý định và dùng template cố định để trả lời. Pipeline vẫn hoạt động xuyên suốt, nhưng câu trả lời sẽ rập khuôn và kém linh hoạt hơn so với khi kết nối với mô hình AI.

---

### Bước 3 — Khởi động Banking AI Agent

```bash
python run.py
```

Kết quả mong đợi:

```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

---

### Bước 4 — Kiểm thử hệ thống

**Cách A — Giao diện Chat:**

- Mở `chat.html` trên trình duyệt. Nhập tin nhắn bằng tiếng Việt, tiếng Anh hoặc bất kỳ ngôn ngữ nào và gửi.

**Cách B — Swagger UI:**

- Mở `http://localhost:8000/docs` → POST `/agent/respond` → Try it out.

**Cách C — Kiểm tra kết nối:**

```bash
curl http://localhost:8000/health
```

```json
{
  "status": "ok",
  "ollama_available": true,
  "intent_api_url": "https://...",
  "multilingual": true
}
```

---

### Ví dụ yêu cầu và phản hồi

**Request:**

```json
POST /agent/respond
{
  "customer_id": "CUST-001",
  "message": "Thẻ của tôi bị mất và tôi thấy có giao dịch lạ!"
}
```

**Response:**

```json
{
  "customer_id": "CUST-001",
  "action": "escalate",
  "escalation_reason": "High risk terms indicate possible fraud, account access, or card security impact.",
  "trace": {
    "language": { "detected_language": "vi", "detected_language_name": "Vietnamese", "is_english": false },
    "intent":   { "intent": "lost_or_stolen_card", "confidence": 1.0 },
    "priority": { "priority": "high", "triggered_keywords": ["lost card"] },
    "routing":  { "action": "escalate" }
  }
}
```

---

### Bảng tóm tắt kết quả trả về

| `action`   | Ý nghĩa                        | Đọc field                |
| ------------ | -------------------------------- | -------------------------- |
| `reply`    | Agent tự trả lời              | `reply`                  |
| `ask_more` | Cần thêm thông tin từ khách | `clarification_question` |
| `escalate` | Chuyển cho nhân viên hỗ trợ | `escalation_reason`      |

---

## 5. Các liên kết liên quan

Thầy có thể truy cập link chứa video demo được em gắn ở đây: [VIdeo demo tại đây](https://drive.google.com/file/d/1R_mJI0qMX6a0PxsbXmAlXb87dKz7imja/view?usp=sharing).

Thư mục chứa checkpoints của em sau khi được huấn luyện: [Checkpoints tại đây](https://drive.google.com/drive/folders/1-j5gcJaPAiBqyduRS87lcW0UwJfL02k2?usp=sharing).
