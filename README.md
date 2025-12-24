# Monitor Agent

## Overview

Monitor Agent is a Django-based web application designed for real-time audio stream monitoring. It captures audio from a specified stream URL, processes it into 60-second chunks, transcribes the audio using Whisper (speech-to-text), generates summaries using an AI model via OpenRouter API, and stores the results in a database. The application provides a web dashboard to view the transcripts and summaries.

## Features

- Real-time audio chunking using FFmpeg
- Speech-to-text transcription with Faster Whisper
- AI-powered summarization
- Web dashboard for viewing results
- REST API endpoints for starting/stopping monitoring

## Prerequisites

- Python 3.8 or higher
- FFmpeg installed on your system
- An OpenRouter API key (for summarization)

## Installation

1. **Clone the repository:**
   ```
   git clone <repository-url>
   cd monitor_agent
   ```

2. **Create a virtual environment:**
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```
   pip install django python-dotenv faster-whisper requests
   ```

4. **Install FFmpeg:**
   - Download and install FFmpeg from [https://ffmpeg.org/download.html](https://ffmpeg.org/download.html)
   - Ensure `ffmpeg` is in your system's PATH

5. **Set up environment variables:**
   - Create a `.env` file in the project root
   - Add your OpenRouter API key:
     ```
     OPENROUTER_API_KEY=your_api_key_here
     ```

6. **Run database migrations:**
   ```
   python manage.py migrate
   ```

## Running the Application

1. **Start the Django development server:**
   ```
   python manage.py runserver
   ```

2. **Access the dashboard:**
   - Open your browser and go to `http://127.0.0.1:8000/monitor/`

3. **Start monitoring via API:**
   - Use a tool like curl or Postman to send a POST request to `http://127.0.0.1:8000/monitor/start/`
   - Optional: Include a JSON body with a custom `stream_url`

4. **Stop monitoring:**
   - Send a POST request to `http://127.0.0.1:8000/monitor/stop/`

5. **Get transcript chunks:**
   - Send a GET request to `http://127.0.0.1:8000/monitor/chunks/` (optional: add `?limit=10` for fewer results)

## Configuration

- Default stream URL is configured in `monitor/config.py`
- Whisper model size can be adjusted in `monitor/services.py` (currently set to "tiny")
- Chunk duration and other FFmpeg settings are in `monitor/services.py`

## API Endpoints

- `GET /monitor/` - View dashboard
- `POST /monitor/start/` - Start monitoring
- `POST /monitor/stop/` - Stop monitoring
- `GET /monitor/chunks/` - Get recent transcript chunks (JSON)

## Notes

- The application uses SQLite by default for simplicity.
- Audio chunks are stored in the `media/chunks/` directory.
- Ensure your stream URL is accessible and provides audio data.