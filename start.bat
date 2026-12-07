@echo off
if not exist .venv (
    python -m venv .venv
    call .venv\Scripts\activate
    pip install -r requirements.txt
) else (
    call .venv\Scripts\activate
)

if not exist .env (
    echo .env file not found. Please copy .env.example to .env and configure it.
    pause
    exit /b
)

python bot.py
