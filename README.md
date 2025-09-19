# 🏥 Health Research Assistant

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![LangChain](https://img.shields.io/badge/LangChain-0.3.7-green.svg)](https://langchain.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2.39-orange.svg)](https://langchain.com/langgraph)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.2-red.svg)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **AI-powered health research assistant** that provides evidence-based medical information through intelligent web search, PubMed research, and conversational AI.

## ✨ Features

- 🔍 **Intelligent Research**: Combines web search and PubMed database queries
- 🤖 **AI-Powered Analysis**: Uses Google Gemini for intelligent response generation
- 💬 **Multi-Interface**: CLI, Web UI, and REST API support
- 📚 **Source Citations**: Provides reliable references for all information
- 💾 **Session Memory**: Maintains conversation context across interactions
- 🔒 **SSL-Secure**: Robust SSL handling for web scraping
- 🌐 **Production Ready**: Deployable to Vercel with zero configuration

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- Google Gemini API key
- NCBI email (for PubMed access)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/trungtp1790/health-research-assistant.git
   cd health-research-assistant
   ```

2. **Create virtual environment**
   ```bash
   python -m venv .venv
   
   # Windows
   .venv\Scripts\activate
   
   # macOS/Linux
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -U pip
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   # Create .env file
   cp .env.example .env
   
   # Edit .env with your API keys
   GOOGLE_GENERATIVE_AI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-1.5-flash
   NCBI_EMAIL=your_email@example.com
   ```

## 🖥️ Usage

### Command Line Interface

```bash
# Start interactive chat
python cli.py

# Custom session with specific parameters
python cli.py --session my-health --max-web 10 --max-pubmed 5

# Export workflow diagram
python cli.py draw-graph --format png --output workflow.png
```

### Web Interface

```bash
# Start web server
python -m uvicorn api.chat:app --reload --port 8000

# Or use the batch script (Windows)
start_local.bat
```

Then open `http://localhost:8000` in your browser.

### REST API

```bash
# Health check
curl http://localhost:8000/api/health

# Send message
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session": "api-test",
    "message": "What are the symptoms of diabetes?",
    "max_web": 5,
    "max_pubmed": 3
  }'
```

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   User Input    │───▶│   LangGraph      │───▶│   AI Response   │
│                 │    │   Workflow       │    │   + Citations   │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │   Research       │
                    │   - Web Search   │
                    │   - PubMed       │
                    └──────────────────┘
```

### Core Components

- **LangGraph Workflow**: Orchestrates the research and response generation
- **Web Scraper**: Intelligent web content extraction with SSL handling
- **PubMed Integration**: Medical literature search and analysis
- **Memory Store**: JSON-based conversation persistence
- **FastAPI Backend**: RESTful API with automatic documentation

## 📁 Project Structure

```
health-research-assistant/
├── assistant/                 # Core AI logic
│   ├── graph/                # LangGraph workflow
│   │   ├── build.py          # Graph construction
│   │   ├── model.py          # LLM configuration
│   │   ├── nodes.py          # Processing nodes
│   │   └── state.py          # State management
│   └── tools/                # Research tools
│       ├── memory.py         # Conversation memory
│       ├── pubmed.py         # PubMed search
│       └── web.py            # Web scraping
├── api/                      # FastAPI backend
│   └── chat.py              # API endpoints
├── public/                   # Web UI
│   └── index.html           # Frontend interface
├── cli.py                   # Command-line interface
├── requirements.txt         # Dependencies
├── vercel.json             # Deployment config
└── README.md               # This file
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `GOOGLE_GENERATIVE_AI_API_KEY` | Google Gemini API key | ✅ | - |
| `GEMINI_MODEL` | Gemini model version | ❌ | `gemini-1.5-flash` |
| `NCBI_EMAIL` | Email for PubMed access | ✅ | - |
| `NCBI_API_KEY` | NCBI API key (optional) | ❌ | - |

### CLI Options

```bash
python cli.py --help

Options:
  --session TEXT     Session name for conversation history
  --max-web INTEGER  Maximum web search results [1-20]
  --max-pubmed INTEGER  Maximum PubMed search results [1-20]
  --help             Show help message
```

## 🚀 Deployment

### Vercel (Recommended)

1. **Install Vercel CLI**
   ```bash
   npm i -g vercel
   vercel login
   ```

2. **Configure environment variables**
   - Go to Vercel Dashboard → Project Settings → Environment Variables
   - Add all required environment variables

3. **Deploy**
   ```bash
   vercel
   ```

### Docker

```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "api.chat:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 🧪 Testing

```bash
# Test CLI interface
python cli.py --session test

# Test API endpoints
curl http://localhost:8000/api/health

# Test web interface
open http://localhost:8000
```

## 📊 API Documentation

Once the server is running, visit:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/chat` | Send message and get AI response |

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This tool is for **educational and informational purposes only**. It does not provide medical advice, diagnosis, or treatment. Always consult with qualified healthcare professionals for medical concerns.

## 🙏 Acknowledgments

- [LangChain](https://langchain.com) for the AI framework
- [LangGraph](https://langchain.com/langgraph) for workflow orchestration
- [FastAPI](https://fastapi.tiangolo.com) for the web framework
- [Google Gemini](https://ai.google.dev) for the language model
- [PubMed](https://pubmed.ncbi.nlm.nih.gov) for medical literature access

## 📞 Support

- 📧 Email: health-research@gmail.com
- 🐛 Issues: [GitHub Issues](https://github.com/trungtp1790/health-research-assistant/issues)
- 📖 Documentation: [Wiki](https://github.com/trungtp1790/health-research-assistant/wiki)

---

<div align="center">
  <p>Made with ❤️ for better health research</p>
  <p>
    <a href="#top">⬆️ Back to Top</a>
  </p>
</div>