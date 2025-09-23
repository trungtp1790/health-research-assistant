# 🏥 Health Research Assistant

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![LangChain](https://img.shields.io/badge/LangChain-0.3.x-green.svg)](https://langchain.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2.x-orange.svg)](https://langchain.com/langgraph)
[![FastAPI](https://img.shields.io/badge/FastAPI-latest-red.svg)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> Evidence-focused medical assistant: web + PubMed search, LLM synthesis, Streaming API, Web UI, CLI, and long‑term memory (LTM).

## ✨ Features

- Smart research: web search, PubMed, content extraction, citations
- Multiple interfaces: Web UI, REST API (with streaming), interactive CLI
- Bilingual ready: auto English/Vietnamese detection (answers in matching language)
- Long‑term memory (SQLite): user profile, dialogue turns, facts
- Async architecture, detailed logging, robust error handling

## 📦 Requirements

- Python 3.10+
- Google Gemini API key
- NCBI email (for PubMed access)

## 🚀 Installation

```bash
git clone https://github.com/trungtp1790/health-research-assistant.git
cd health-research-assistant

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -U pip
pip install -r requirements.txt
```

Create a `.env` file at project root:

```bash
GOOGLE_GENERATIVE_AI_API_KEY=your_gemini_api_key_here
NCBI_EMAIL=your_email@example.com

# Optional
GEMINI_MODEL=gemini-2.5-flash
DEFAULT_MAX_WORDS=160
```

## 🖥️ Run

### Web/API (FastAPI) (Recommend)

```bash
# Development (autoreload)
python -m uvicorn api.chat:app --reload --port 8000

# Simple production
python -m uvicorn api.chat:app --host 0.0.0.0 --port 8000

# Windows shortcut
start_local.bat
```

Open:

- Home: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Interactive CLI

```bash
# Start chat
python cli.py main

# Custom session
python cli.py main --session my-health --max-web 5 --max-pubmed 5 --model gemini-2.5-flash

# Export workflow diagram (png|svg|mermaid)
python cli.py draw-graph --format png --output workflow.png
```

## 🔌 REST API Quickstart

```bash
# Health check
curl http://localhost:8000/api/health

# Non-streaming chat
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session": "api-test",
    "message": "What are the symptoms of diabetes?",
    "max_words": 160
  }'

# Conversation history
curl http://localhost:8000/api/conversations/api-test

# Clear history
curl -X DELETE http://localhost:8000/api/conversations/api-test

# Streaming (JSON lines)
curl -X POST http://localhost:8000/api/chat-stream \
  -H "Content-Type: application/json" \
  -d '{"message": "What are diabetes symptoms?", "session": "test"}'
```

Example response:

```json
{
  "messages": [
    ["user", "What are the latest treatments for diabetes?"],
    ["assistant", "Based on recent research, the latest treatments include..."]
  ],
  "citations": [
    { "title": "2024 Treatment Guideline", "url": "https://...", "source": "web" }
  ]
}
```

## 🧠 Architecture

```
┌───────────────┐  ┌──────────────────┐  ┌─────────────────┐
│ User Input    │→ │ LangGraph        │→ │ Assistant Reply │
│ (Web/API/CLI) │  │ (plan→search→LLM)│  │ + Citations     │
└───────────────┘  └──────────────────┘  └─────────────────┘
        │                    │
        ▼                    ▼
  Web Search & Scrape     PubMed Search
        │                    │
        └─────► Synthesize (LLM) ───► Extract Facts ──► LTM (SQLite)
```

### Core Components

- `assistant/graph/`: LangGraph workflow and state
- `assistant/tools/`: web, PubMed, LTM (SQLite)
- `api/chat.py`: REST API + streaming endpoints
- `public/index.html`: single-page Web UI
- `cli.py`: Typer-based CLI

## ⚙️ Configuration

Important environment variables:

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `GOOGLE_GENERATIVE_AI_API_KEY` | Gemini API key | Yes | - |
| `NCBI_EMAIL` | Email for PubMed | Yes | - |
| `GEMINI_MODEL` | LLM model | No | `gemini-2.5-flash` |
| `DEFAULT_MAX_WORDS` | Max words in answer | No | `160` |

Tip: Put them in `.env`. CLI auto-loads via `python-dotenv`.

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Single file
pytest tests/test_basic.py -v
```

## 📁 Project Structure

```
health-research-assistant/
├── assistant/
│   ├── graph/
│   │   ├── build.py
│   │   ├── model.py
│   │   ├── nodes.py
│   │   └── state.py
│   └── tools/
│       ├── ltm_sqlite.py
│       ├── memory.py
│       ├── pubmed.py
│       └── web.py
├── api/
│   └── chat.py
├── public/
│   └── index.html
├── tests/
│   └── test_basic.py
├── cli.py
├── requirements.txt
├── start_local.bat
├── vercel.json
└── README.md
```

## 🔧 Troubleshooting

- 401/403 from LLM: check `GOOGLE_GENERATIVE_AI_API_KEY`
- PubMed errors: check `NCBI_EMAIL`
- 500 at `/api/chat`: read server logs; ensure graph nodes always write at least one state key (addressed in code)
- Port busy: change with `--port 8001`

## 🤝 Contributing

Contributions are welcome. Please:

1. Follow existing style and typing
2. Add tests for new features
3. Update docs when behavior changes

Before opening a PR:

```bash
pytest -v
```

## 📝 License

MIT License.

## ⚠️ Disclaimer

For educational/informational use only. Not medical advice. Always consult qualified healthcare professionals.

---

Made with ❤️ for better health research.
