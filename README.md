# Dear Diary API

A FastAPI-based diary application with AI assistant and voice capabilities.

## Prerequisites

- Python 3.9 or higher
- pip (Python package manager)

## Setup Instructions

### Windows

1. **Create and activate virtual environment:**h
python -m venv venv
venv\Scripts\activate2. **Install dependencies:**
pip install --upgrade pip
pip install -r requirements.txt3. **Create environment file:**
copy .env.example .envThen edit `.env` and add your `SECRET_KEY` and optional `OPENAI_API_KEY`.
4. **Create necessary directories:**
mkdir test_data
mkdir uploads\voice### Linux/Mac

1. **Create and activate virtual environment:**
python3 -m venv venv
source venv/bin/activate2. **Install dependencies:**
pip install --upgrade pip
pip install -r requirements.txt3. **Create environment file:**
cp .env.example .envThen edit `.env` and add your `SECRET_KEY` and optional `OPENAI_API_KEY`.

4. **Create necessary directories:**
mkdir -p test_data
mkdir -p uploads/voice
touch uploads/voice/.gitkeep## Running the Application
sh
python main.pyOr using uvicorn directly:
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
The API will be available at: http://localhost:8000

## API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Features
- User authentication (JWT tokens)
- Text diary entries
- Voice diary entries with transcription (Whisper AI)
- AI assistant for insights and conversations
- Analytics and insights (mood, streaks, tags)
- Activity history tracking
- JSON file storage for testing