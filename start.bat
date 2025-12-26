@echo off
setlocal enabledelayedexpansion

echo ================================================
echo   SafarSavvy RAG Chatbot - Startup Script
echo ================================================
echo.

:: Check Python installation
echo [1/6] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH!
    echo Please install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)
python --version
echo [OK] Python found
echo.

:: Check if virtual environment exists, create if not
echo [2/6] Checking virtual environment...
if not exist "venv\" (
    echo [INFO] Virtual environment not found. Creating...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment!
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created
) else (
    echo [OK] Virtual environment exists
)
echo.

:: Activate virtual environment
echo [3/6] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo [ERROR] Failed to activate virtual environment!
    pause
    exit /b 1
)
echo [OK] Virtual environment activated
echo.

:: Check and install requirements
echo [4/6] Checking Python dependencies...
if not exist "requirements.txt" (
    echo [ERROR] requirements.txt not found!
    pause
    exit /b 1
)

python -m pip install --upgrade pip >nul 2>&1
echo [INFO] Installing dependencies (this may take a few minutes)...
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies!
    echo [INFO] Attempting to fix compatibility issues...
    echo [INFO] Uninstalling conflicting packages...
    python -m pip uninstall -y sentence-transformers huggingface-hub torch transformers 2>nul
    echo [INFO] Installing compatible versions...
    python -m pip install sentence-transformers>=2.3.0 huggingface-hub>=0.19.0 torch>=2.0.0 transformers>=4.30.0
    echo [INFO] Reinstalling all requirements...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Still failed. Please check the error messages above.
        pause
        exit /b 1
    )
)
echo [OK] Dependencies installed
echo.

:: Check .env file
echo [5/6] Checking configuration...
if not exist ".env" (
    echo [WARNING] .env file not found!
    if exist "env.example" (
        echo [INFO] Copying env.example to .env...
        copy env.example .env >nul
        echo [OK] .env file created from template
        echo [IMPORTANT] Please edit .env and add your GEMINI_API_KEY!
        echo GEMINI_API_KEY
        echo.
        pause
    ) else (
        echo [ERROR] env.example not found!
        pause
        exit /b 1
    )
)
echo [OK] Configuration file exists
echo.

:: Check vector store
echo [6/6] Checking vector store...
if not exist "vector_store\faiss_index" (
    echo [WARNING] Vector store not found!
    echo [INFO] Building vector store index...
    echo.
    
    if not exist "data\routes.md" (
        echo [ERROR] data\routes.md not found!
        echo Please add your route data to data\routes.md first!
        pause
        exit /b 1
    )
    
    python -m src.rag.build_index
    if errorlevel 1 (
        echo [ERROR] Failed to build vector store!
        pause
        exit /b 1
    )
    echo [OK] Vector store built successfully
) else (
    echo [OK] Vector store exists
)
echo.

:: Start the server
echo ================================================
echo   Starting SafarSavvy RAG Chatbot Server...
echo ================================================
echo.
echo Server will start on: http://localhost:8000
echo API Documentation: http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop the server
echo.

python -m src.main

pause

