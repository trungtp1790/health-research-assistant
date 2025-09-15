## Trợ lý Nghiên cứu Sức khỏe (LangGraph)

Chatbot hỗ trợ theo dõi và chăm sóc sức khỏe, có khả năng lập kế hoạch, tìm tài liệu (Web/PubMed) và tổng hợp câu trả lời kèm trích dẫn. Xây dựng bằng LangGraph + LangChain.

### Cài đặt

Yêu cầu: Python 3.10+

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -U pip
pip install -r requirements.txt
```

### Biến môi trường
Tạo file `.env` (xem `.env.example`):
- GOOGLE_GENERATIVE_AI_API_KEY hoặc GEMINI_API_KEY
- GEMINI_MODEL (mặc định `gemini-1.5-flash`)
- NCBI_EMAIL (bắt buộc cho PubMed), NCBI_API_KEY (tuỳ chọn)

### Chạy chat tương tác (CLI)

```bash
python cli.py                  # vào chat mặc định
python cli.py chat --session my-health --max-web 5 --max-pubmed 5
```
- Gõ câu hỏi liên tục; gõ `exit` hoặc `quit` để thoát.
- Lịch sử lưu tại `.memory/<session>.json`.

### Backend API (FastAPI)
- Endpoint: `POST /api/chat`
- Body JSON:
```json
{
  "session": "web-health",
  "message": "Tôi nên theo dõi và kiểm soát huyết áp như thế nào?",
  "history": [ {"role":"user","content":"..."} ]
}
```
- Response:
```json
{
  "answer": "...",
  "history": [ ... ],
  "citations": [ {"title":"...","url":"..."} ]
}
```
- Chạy local (tùy chọn):
```bash
uvicorn api.chat:app --reload --port 8000
```

### Web UI
- Mở `public/index.html` và nhập câu hỏi.
- UI gọi `/api/chat`, dùng `session` để lưu lịch sử dài hạn.

### Deploy lên Vercel
1) Cài Vercel CLI và đăng nhập
```bash
npm i -g vercel
vercel login
```
2) Thiết lập biến môi trường trên Vercel Dashboard:
- `GOOGLE_GENERATIVE_AI_API_KEY`
- `GEMINI_MODEL` (tùy chọn)
- `NCBI_EMAIL` (khuyến nghị)
3) Deploy
```bash
vercel
```
- Cấu hình được mô tả trong `vercel.json`.

### Lưu ý
Trợ lý không thay thế tư vấn y khoa. Luôn tham khảo bác sĩ khi cần.
"# chatbot" 
