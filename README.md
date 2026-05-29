# Project 4: DEPLOY A BANKING AI-AGENT WITH gRPC, DOCKER AND DOCKER COMPOSE

**Sinh viên thực hiện:** Đặng Lê Đức Thịnh

**MSSV:** 23120360

**Khoa:** Công nghệ thông tin

**Trường:** Đại học Khoa học Tự nhiên, ĐHQG-HCM

---

## Mục lục

1. [Tổng quan](#1-tổng-quan)
2. [Kiến trúc hệ thống](#2-kiến-trúc-hệ-thống)
3. [Cấu trúc thư mục](#3-cấu-trúc-thư-mục)
4. [Kiến trúc gRPC](#4-kiến-trúc-grpc)
5. [Pipeline xử lý tin nhắn](#5-pipeline-xử-lý-tin-nhắn)
6. [Hướng dẫn cài đặt và chạy](#6-hướng-dẫn-cài-đặt-và-chạy)
7. [Kiểm thử hệ thống](#7-kiểm-thử-hệ-thống)
8. [Các liên kết liên quan](#8-các-liên-kết-liên-quan)

---

## 1. Tổng quan

### 1.1 Mục tiêu đồ án

Đồ án này nhằm nâng cấp hệ thống **Banking AI Agentic System** bằng cách triển khai hệ thống theo kiến trúc **microservice** hiện đại với ba công nghệ cốt lõi:

- **gRPC** — Giao tiếp hiệu năng cao giữa Backend và Intent Service thay cho HTTP/REST thuần.
- **Docker** — Đóng gói từng service thành container độc lập, đảm bảo môi trường nhất quán.
- **Docker Compose** — Điều phối toàn bộ stack (frontend, backend, intent-service) với một lệnh duy nhất. Toàn bộ cấu hình môi trường được khai báo trực tiếp trong `docker-compose.yml`, không sử dụng file `.env` riêng lẻ.

Hệ thống vẫn giữ nguyên tính năng cốt lõi: tiếp nhận tin nhắn ngôn ngữ tự nhiên từ khách hàng, phát hiện ý định, tra cứu chính sách, sinh câu trả lời, và đưa ra quyết định hành động (`reply` / `ask_more` / `escalate`).

---

### 1.2 Các tính năng chính

- **Phát hiện ý định qua gRPC:** Intent Service là một gRPC microservice riêng biệt; backend gọi nó qua channel nội bộ (không qua HTTP).
- **Mô hình Qwen3-4B-Base + LoRA:** Fine-tune với Unsloth trên bộ dữ liệu Banking77 (77 loại ý định ngân hàng), được triển khai từ Google Colab.
- **Sinh câu trả lời với Ollama LLM:** Mô hình `gpt-oss:20b` được triển khai qua Pinggy HTTPS tunnel từ Colab.
- **Hỗ trợ đa ngôn ngữ:** Tự động phát hiện ngôn ngữ đầu vào, dịch sang tiếng Anh để xử lý, rồi dịch câu trả lời về ngôn ngữ gốc.
- **Giao diện chat (Nginx):** `chat.html` được phục vụ qua Nginx container, truy cập tại `http://localhost:8501`.
- **Chế độ offline:** Khi không có Colab, hệ thống tự động dùng keyword rules (intent) và template cố định (drafting), pipeline vẫn hoạt động xuyên suốt.

---

## 2. Kiến trúc hệ thống

```mermaid
flowchart TD
    Browser["🌐 Browser\nhttp://localhost:8501"]

    subgraph Colab["☁️ Google Colab (GPU T4)"]
        Ollama["Ollama Server\ngpt-oss:20b\nPinggy HTTPS Tunnel"]
        ColabGRPC["Intent gRPC Server\nQwen3-4B + LoRA\nPinggy TCP Tunnel"]
    end

    subgraph DockerCompose["🐳 Docker Compose — Local Machine"]
        subgraph public_net["banking_public_net"]
            FE["frontend\nNginx · :8501"]
            BE["backend\nFastAPI · :8000"]
        end
        subgraph internal_net["banking_internal_net"]
            IS["intent-service\ngRPC · :50051"]
        end
    end

    Browser  -->|"HTTP GET"| FE
    FE       -->|"HTTP POST /agent/respond"| BE
    BE       -->|"gRPC IntentRecognizer"| IS
    IS       -->|"gRPC · Pinggy TCP"| ColabGRPC
    BE       -->|"HTTP · Pinggy HTTPS"| Ollama
```

### Vai trò từng service

| Service                | Port           | Mô tả                                                                                     |
| ---------------------- | -------------- | ------------------------------------------------------------------------------------------- |
| `frontend`           | 8501           | Nginx phục vụ giao diện chat HTML                                                        |
| `backend`            | 8000           | FastAPI – điều phối pipeline 7 node, gọi gRPC intent-service và Ollama                |
| `intent-service`     | 50051          | gRPC microservice – nhận request intent từ backend, gọi Colab hoặc dùng keyword rules |
| **Colab Ollama** | HTTPS (Pinggy) | Server Ollama chạy `gpt-oss:20b` – dịch thuật và sinh câu trả lời                 |
| **Colab gRPC**   | TCP (Pinggy)   | Server gRPC Qwen3-4B+LoRA – nhận diện intent ngân hàng                                 |

### Thiết kế mạng Docker

Docker Compose định nghĩa **2 network** tách biệt:

| Network                  | Các service tham gia   | Mục đích                                                           |
| ------------------------ | ----------------------- | --------------------------------------------------------------------- |
| `banking_public_net`   | frontend, backend       | HTTP – frontend gọi API backend                                     |
| `banking_internal_net` | backend, intent-service | gRPC – backend gọi intent-service nội bộ, không expose ra ngoài |

> **Lý do tách network:** `intent-service` không cần (và không nên) được truy cập trực tiếp từ browser hay frontend. Việc đặt nó vào `internal_net` riêng giúp tăng tính bảo mật của hệ thống.

---

## 3. Cấu trúc thư mục

```
banking-server/
├── docker-compose.yml                ← Định nghĩa toàn bộ stack (3 services, 2 networks, tất cả biến môi trường)
│
├── backend/                          ← FastAPI agentic pipeline
│   ├── Dockerfile                    ← python:3.10-slim, uvicorn entrypoint
│   ├── .env.example                  ← Tài liệu tham khảo các biến môi trường (không dùng khi chạy Docker)
│   ├── requirements.txt              ← fastapi, grpcio, langdetect, pydantic-settings, ...
│   ├── run.py                        ← Entrypoint khi chạy local (ngoài Docker)
│   └── app/
│       ├── main.py                   ← FastAPI app + CORS + các endpoint
│       ├── agent/
│       │   └── orchestrator.py       ← Điều phối pipeline 7 node
│       ├── clients/
│       │   ├── base.py               ← Abstract base client
│       │   ├── grpc_intent_client.py ← gRPC stub client → intent-service
│       │   ├── ollama_client.py      ← HTTP client → Ollama /api/chat
│       │   └── intent_grpc/          ← Generated gRPC stubs (pb2 files)
│       │       ├── intent_service_pb2.py
│       │       └── intent_service_pb2_grpc.py
│       ├── core/
│       │   ├── settings.py           ← Cấu hình tập trung (pydantic-settings, đọc từ env vars)
│       │   └── schemas.py            ← Pydantic I/O schemas cho tất cả các node
│       ├── data/
│       │   └── policies.py           ← FAQ / chính sách ngân hàng (77 intent)
│       └── nodes/
│           ├── language_node.py      ← Phát hiện ngôn ngữ + dịch thuật (Ollama)
│           ├── intent_node.py        ← Gọi gRPC intent-service
│           ├── priority_node.py      ← Đánh giá mức độ ưu tiên (HIGH/MEDIUM/LOW)
│           ├── policy_node.py        ← Tra cứu chính sách theo intent
│           ├── draft_node.py         ← Soạn thảo câu trả lời (Ollama LLM)
│           ├── validation_node.py    ← Kiểm tra chất lượng phản hồi
│           └── router_node.py        ← Quyết định hành động cuối cùng
│
├── intent_service/                   ← gRPC Intent microservice
│   ├── Dockerfile                    ← python:3.10-slim, RUN make, CMD python server.py
│   ├── Makefile                      ← Tự động compile .proto → pb2 stubs khi build
│   ├── .env.example                  ← Tài liệu tham khảo các biến môi trường (không dùng khi chạy Docker)
│   ├── requirements.txt              ← grpcio, grpcio-tools, protobuf, pydantic-settings
│   ├── server.py                     ← Entrypoint gRPC server (ThreadPoolExecutor)
│   ├── client.py                     ← CLI test client (dùng để kiểm thử thủ công)
│   ├── intent_service.proto          ← gRPC contract (nguồn sự thật duy nhất)
│   ├── intent_service_pb2.py         ← Generated bởi Makefile (không sửa thủ công)
│   ├── intent_service_pb2_grpc.py    ← Generated bởi Makefile (không sửa thủ công)
│   └── app/
│       ├── core/
│       │   └── settings.py           ← INTENT_API_URL, GRPC_PORT (đọc từ env vars của Docker)
│       └── nodes/
│           └── intent_node.py        ← Logic: gọi Colab gRPC hoặc keyword rules
│
└── frontend/                         ← Giao diện chat
    ├── Dockerfile                    ← Nginx phục vụ chat.html trên port 8501
    └── chat.html                     ← Giao diện chat tương tác
```

---

## 4. Kiến trúc gRPC

### 4.1 Proto Contract

File `intent_service/intent_service.proto` là **nguồn sự thật duy nhất** cho giao tiếp gRPC giữa backend và intent-service:

```protobuf
syntax = "proto3";
package intent_classify.v1;

service IntentService {
    rpc IntentRecognizer (IntentRequest) returns (IntentResponse) {}
}

message IntentRequest {
    string message = 1;   // Customer message (English)
}

message IntentResponse {
    string intent = 1;    // Predicted intent label (e.g. "lost_or_stolen_card")
    float confidence = 2; // Confidence score [0.0, 1.0]
    string reason = 3;    // Human-readable explanation
}
```

### 4.2 Cơ chế sinh stubs tự động

Stubs (`intent_service_pb2.py`, `intent_service_pb2_grpc.py`) được sinh tự động khi build Docker image của `intent-service`, thông qua lệnh `RUN make` trong Dockerfile:

```makefile
# intent_service/Makefile
GRPC_SOURCES = intent_service_pb2.py intent_service_pb2_grpc.py

all: $(GRPC_SOURCES)

$(GRPC_SOURCES): intent_service.proto
	python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. intent_service.proto
```

> **Quan trọng:** Không chỉnh sửa thủ công các file `_pb2.py`. Chỉ sửa file `.proto` rồi để Makefile tự sinh lại.

Nếu muốn tạo stubs thủ công (cho mục đích phát triển local):

```bash
cd intent_service
make
# → tạo: intent_service_pb2.py và intent_service_pb2_grpc.py
```

### 4.3 Luồng gRPC 2 cấp

```mermaid
flowchart TD
    A["backend\ngrpc_intent_client.py"]
    B["intent-service\nserver.py → intent_node.py"]
    C["Colab gRPC Server\nQwen3-4B + LoRA inference"]
    D["backend tiếp tục pipeline"]

    A -->|"① gRPC: IntentRecognizer(message)\nqua banking_internal_net"| B
    B -->|"② gRPC: IntentRecognizer(message)\nchỉ khi INTENT_API_URL được set\nqua Pinggy TCP Tunnel"| C
    C -->|"③ IntentResponse\nintent · confidence · reason"| B
    B -->|"④ IntentResponse"| A
    A --> D
```

**Backend → Intent-service:** Kết nối qua `internal_net` với hostname `intent-service:50051`, không qua internet.

**Intent-service → Colab:** Kết nối qua Pinggy TCP tunnel (địa chỉ dạng `host:port`, cấu hình qua biến `INTENT_API_URL` trong `docker-compose.yml`).

---

## 5. Pipeline xử lý tin nhắn

Mỗi tin nhắn được xử lý tuần tự qua **7 node** do `app/agent/orchestrator.py` điều phối:

```mermaid
flowchart TD
    IN["📨 Tin nhắn khách hàng\nPOST /run-agent hoặc /agent/respond"]

    N0["Node 0 — Language\nlanguage_node.py\nPhát hiện ngôn ngữ · Dịch sang tiếng Anh nếu cần"]
    N1["Node 1 — Intent\nintent_node.py\ngRPC → intent-service → Qwen3-LoRA\nDự phòng: keyword rule matching"]
    N2["Node 2 — Priority\npriority_node.py\nTính điểm từ khóa → HIGH / MEDIUM / LOW"]
    N3["Node 3 — Policy\npolicy_node.py\nTra cứu policies.py theo intent"]
    N4["Node 4 — Draft\ndraft_node.py\nOllama LLM sinh câu trả lời\nDự phòng: template cố định"]
    N5["Node 5 — Validation\nvalidation_node.py\nKiểm tra độ dài · confidence · policy"]
    N6["Node 6 — Router\nrouter_node.py"]
    N7["Node 7 — Language\nlanguage_node.py\nDịch câu trả lời về ngôn ngữ gốc"]

    ESCALATE["⚠️ ESCALATE"]
    ASK_MORE["❓ ASK_MORE"]
    REPLY["✅ REPLY"]
    OUT["📤 AgentResponse JSON\naction · reply · trace"]

    IN --> N0 --> N1 --> N2 --> N3 --> N4 --> N5 --> N6

    N6 -->|"priority == HIGH\nhoặc validation thất bại nghiêm trọng"| ESCALATE
    N6 -->|"intent không rõ\nhoặc draft thiếu thông tin"| ASK_MORE
    N6 -->|"tất cả kiểm tra đạt"| REPLY

    REPLY    --> N7 --> OUT
    ESCALATE --> OUT
    ASK_MORE --> OUT
```

### Bảng quyết định routing

| Điều kiện                           | Hành động                                               |
| -------------------------------------- | ---------------------------------------------------------- |
| `priority == HIGH`                   | **ESCALATE** — chuyển ngay cho nhân viên         |
| `intent.is_clear == False`           | **ASK_MORE** — yêu cầu khách làm rõ            |
| `draft.missing_info != []`           | **ASK_MORE** — yêu cầu thông tin còn thiếu     |
| Validation thất bại (nghiêm trọng) | **ESCALATE** — chất lượng phản hồi không đủ |
| Tất cả kiểm tra đạt               | **REPLY** — gửi câu trả lời tự động          |

---

## 6. Hướng dẫn cài đặt và chạy

### Yêu cầu cài đặt

| Công cụ      | Phiên bản tối thiểu | Ghi chú                        |
| -------------- | ----------------------- | ------------------------------- |
| Docker Desktop | 24+                     | Bao gồm Docker Compose v2      |
| Google Colab   | –                      | Cần GPU T4 (miễn phí)        |
| Google Drive   | –                      | Lưu trữ checkpoint Qwen3-LoRA |

> **Không cần** cài Python hay pip trên máy local — mọi thứ chạy trong Docker.

---

### Bước 1 — Chạy Colab: Ollama LLM Server

> **Mục đích:** Cung cấp LLM (`gpt-oss:20b`) để dịch thuật và soạn thảo câu trả lời.

1. Mở file `[NOTEBOOK] Ollama.ipynb` trong Colab, chọn runtime **GPU T4**.
2. Chạy tất cả các cell theo thứ tự.
3. Sau khi Pinggy khởi động, **copy URL HTTPS** được in ra, có dạng:
   ```
   https://xxxxxxxxxxxxxxxx.run.pinggy-free.link
   ```
4. Mở file `docker-compose.yml` và cập nhật giá trị `OLLAMA_BASE_URL` của service `backend`:
   ```yaml
   backend:
     environment:
       OLLAMA_BASE_URL: "https://xxxxxxxxxxxxxxxx.run.pinggy-free.link"
   ```

> **Lưu ý:** Pinggy free tunnel hết hạn sau **60 phút**. Nếu hết hạn, cần cập nhật lại URL trong `docker-compose.yml` và restart backend bằng: `docker compose restart backend`.

---

### Bước 2 — Chạy Colab: Intent Inference gRPC Server

1. Mở file `intent_inference_server.ipynb` trong Colab, chọn runtime **GPU T4**.
2. Chạy tất cả các cell theo thứ tự.
3. Sau khi chạy xong, Pinggy sẽ in ra địa chỉ TCP, ví dụ:
   ```
   [Pinggy] tcp://xxxxxxxx.a.pinggy.link:PORT
   ```
4. Mở file `docker-compose.yml` và cập nhật giá trị `INTENT_API_URL` của service `intent-service` với phần `host:port` (không có tiền tố `tcp://`):
   ```yaml
   intent-service:
     environment:
       INTENT_API_URL: "xxxxxxxx.a.pinggy.link:12345"
   ```

---

### Bước 3 — Build và chạy Docker Compose

```bash
cd banking-server

docker compose up --build
```

Đầu ra mong đợi sau khi tất cả service sẵn sàng:

```
[+] Building ...
 ✔ intent-service  Built
 ✔ backend         Built
 ✔ frontend        Built
...
banking-frontend  | /docker-entrypoint.sh: Configuration complete; ready for start up
banking-backend   | INFO:     Started server process [1]
banking-backend   | INFO:     Application startup complete.
banking-backend   | INFO:     Uvicorn running on http://0.0.0.0:8000
intent-service    | Intent Service listening on 0.0.0.0:50051
```

Một số lệnh hữu ích khác khi sử dụng:

```bash
# Chạy ở chế độ background (detached)
docker compose up --build -d

# Xem logs tất cả services
docker compose logs -f

# Xem logs một service cụ thể
docker compose logs -f backend
docker compose logs -f intent-service

# Dừng toàn bộ hệ thống
docker compose down

# Rebuild và restart một service cụ thể (không restart services khác)
docker compose build backend
docker compose up -d --no-deps backend

# Restart một service (không rebuild) — ví dụ sau khi cập nhật URL trong docker-compose.yml
docker compose restart backend
```

---

## 7. Kiểm thử hệ thống

### 7.1 Kiểm tra health

```bash
# Backend health – kiểm tra Ollama và intent-service
curl http://localhost:8000/health
```

Kết quả mong đợi khi đầy đủ kết nối:

```json
{
  "status": "ok",
  "ollama_available": true,
  "ollama_base_url": "https://...",
  "intent_service": "intent-service:50051",
  "multilingual": true
}
```

### 7.2 Giao diện Chat

Mở trình duyệt và truy cập: **http://localhost:8501**

Gõ tin nhắn bằng bất kỳ ngôn ngữ nào và nhận câu trả lời từ AI Agent.

### 7.3 Swagger UI

Mở **http://localhost:8000/docs** → sử dụng endpoint `POST /run-agent` hoặc `POST /agent/respond`.

### 7.4 Test bằng cURL

```bash
# Test bằng tiếng Anh – expected: escalate (high priority)
curl -X POST http://localhost:8000/run-agent \
  -H "Content-Type: application/json" \
  -d '{"message": "I lost my credit card and see unauthorized transactions", "customer_id": "CUST-001"}'

# Test bằng tiếng Việt – expected: escalate
curl -X POST http://localhost:8000/agent/respond \
  -H "Content-Type: application/json" \
  -d '{"message": "Thẻ của tôi bị mất và tôi thấy có giao dịch lạ!", "customer_id": "CUST-002"}'

# Test câu hỏi thông thường – expected: reply
curl -X POST http://localhost:8000/run-agent \
  -H "Content-Type: application/json" \
  -d '{"message": "What is the annual fee for a credit card?", "customer_id": "CUST-003"}'
```

### 7.5 Test gRPC Intent Service trực tiếp

```bash
# Gọi client.py trong container intent-service
docker compose exec intent-service python client.py "I lost my credit card"

# Với custom target
docker compose exec intent-service python client.py "I need a refund" --target localhost:50051
```

Kết quả mong đợi:

```json
{
  "intent": "lost_or_stolen_card",
  "confidence": 1.0,
  "reason": "Matched intent: lost_or_stolen_card"
}
```

### Bảng tóm tắt kết quả trả về

| `action`   | Ý nghĩa                        | Field cần đọc           |
| ------------ | -------------------------------- | -------------------------- |
| `reply`    | AI tự trả lời                 | `reply`                  |
| `ask_more` | Cần thêm thông tin từ khách | `clarification_question` |
| `escalate` | Chuyển cho nhân viên hỗ trợ | `escalation_reason`      |

---

## 8. Các liên kết liên quan

Thầy có thể truy cập link chứa video demo được em gắn ở đây: [VIdeo demo tại đây](https://drive.google.com/file/d/1kQBE4BDpCSvsvGvRgZYjssS2nETx9TqT/view?usp=sharing).

Thư mục chứa checkpoints của em sau khi được huấn luyện: [Checkpoints tại đây](https://drive.google.com/drive/folders/1-j5gcJaPAiBqyduRS87lcW0UwJfL02k2?usp=sharing).
