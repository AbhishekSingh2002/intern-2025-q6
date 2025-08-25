@echo off
echo Setting up Python virtual environment...
python -m venv venv
call venv\Scripts\activate.bat

echo Upgrading pip...
python -m pip install --upgrade pip

echo Installing required packages...
pip install langchain-openai openai python-dotenv langchain langchain-community structlog pytest

echo Setup complete! Run the chatbot with: python -m src.main

pause
