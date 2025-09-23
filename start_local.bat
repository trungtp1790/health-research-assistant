@echo off
echo Starting Health Research Assistant...
echo.

REM Check if .env exists
if not exist .env (
    echo Creating .env file from template...
    echo GOOGLE_GENERATIVE_AI_API_KEY=your_api_key_here > .env
    echo GEMINI_MODEL=gemini-2.5-flash >> .env
    echo NCBI_EMAIL=your_email@example.com >> .env
    echo.
    echo Please edit .env file with your actual API keys before running again.
    pause
    exit /b 1
)

REM Activate virtual environment
if exist .venv\Scripts\activate.bat (
    echo Activating virtual environment...
    call .venv\Scripts\activate.bat
) else (
    echo Creating virtual environment...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    echo Installing dependencies...
    python -m pip install -U pip
    pip install -r requirements.txt
)

echo.
echo Starting server on http://localhost:8000
echo Press Ctrl+C to stop the server
echo.
python -m uvicorn api.chat:app --reload --port 8000
