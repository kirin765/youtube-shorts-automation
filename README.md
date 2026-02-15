# YouTube Shorts Automation

Fully automated YouTube Shorts generation and upload pipeline.

## Overview

This system automatically generates and uploads YouTube Shorts videos without manual intervention.

## Features

- Automatic topic and script generation using LLM
- ElevenLabs TTS voice generation
- Pexels API video sourcing
- FFmpeg video assembly
- Automatic thumbnail generation
- YouTube Data API v3 upload
- Scheduled posting (daily)
- OpenClaw skill integration

## Requirements

- Ubuntu VPS (headless)
- Docker
- Python 3.11+
- FFmpeg
- Node.js 22+
- API Keys:
  - OpenAI API (script generation)
  - ElevenLabs API
  - Pexels API
  - Google Cloud YouTube Data API

## Quick Start

### 1. Clone & Install

```bash
cd /project
pip install -r requirements.txt
```

### 2. Configure

Edit `config.yaml`:

```yaml
youtube:
  client_id: "your-client-id"
  client_secret: "your-client-secret"
  refresh_token: "your-refresh-token"

elevenlabs:
  api_key: "your-elevenlabs-key"
  voice_id: "your-voice-id"

pexels:
  api_key: "your-pexels-key"

openai:
  api_key: "your-openai-key"
  base_url: "https://api.openai.com/v1"
  model: "gpt-4"

pipeline:
  max_duration: 60
  output_fps: 30
  output_resolution: "1080x1920"
```

### 3. Authenticate YouTube

```bash
python scripts/youtube_uploader.py --auth
```

### 4. Run Pipeline

```bash
python scripts/orchestrator.py --run
```

## Folder Structure

```
/project/
├── config.yaml
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── scripts/
│   ├── __init__.py
│   ├── orchestrator.py
│   ├── topic_generator.py
│   ├── script_generator.py
│   ├── tts_generator.py
│   ├── video_fetcher.py
│   ├── video_assembler.py
│   ├── thumbnail_generator.py
│   ├── metadata_generator.py
│   ├── youtube_uploader.py
│   └── logger.py
├── audio/
├── video/
├── output/
├── thumbnails/
├── temp/
└── logs/
```

## Usage

### Run Full Pipeline

```bash
python scripts/orchestrator.py --run
```

### Generate Only

```bash
python scripts/orchestrator.py --generate-only
```

### Upload Only

```bash
python scripts/orchestrator.py --upload-only
```

### OpenClaw Integration

```bash
# Install skill
openclaw skills install ./youtube-shorts-skill

# Use skill
/iwinv generate-shorts
```

## Automation

### Using Cron

```bash
# Edit crontab
crontab -e

# Add daily job
0 0 * * * cd /project && python scripts/orchestrator.py --run >> logs/cron.log 2>&1
```

### Using n8n

Import `n8n-workflow.json` into n8n and configure credentials.

## API Configuration

### YouTube Data API

1. Go to Google Cloud Console
2. Create project and enable YouTube Data API v3
3. Create OAuth 2.0 credentials
4. Download credentials.json
5. Run authentication:

```bash
python scripts/youtube_uploader.py --auth --credentials /path/to/credentials.json
```

### ElevenLabs

Get API key from https://elevenlabs.io
Get voice ID from https://elevenlabs.io/voice-library

### Pexels

Get API key from https://www.pexels.com/api

## Development

### Build Docker Image

```bash
docker build -t youtube-shorts .
```

### Run with Docker Compose

```bash
docker-compose up -d
```

## Logging

Logs are stored in `/project/logs/`:
- `pipeline.log` - Main pipeline logs
- `youtube.log` - YouTube upload logs
- `error.log` - Error logs

## License

MIT
