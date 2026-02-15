# YouTube Shorts Automation - Development Plan

## 1. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                    YouTube Shorts Automation                        │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐          │
│  │ OpenClaw     │    │ n8n          │    │ Cron         │          │
│  │ Agent        │───▶│ Scheduler    │───▶│ Trigger      │          │
│  └──────────────┘    └──────────────┘    └──────────────┘          │
│         │                                              │            │
│         ▼                                              ▼            │
│  ┌──────────────────────────────────────────────────────────┐       │
│  │                   Pipeline Controller                      │       │
│  │  (Python orchestrator)                                    │       │
│  └──────────────────────────────────────────────────────────┘       │
│         │                                                           │
│    ┌────┴────┬────────────┬────────────┬────────────┐              │
│    ▼         ▼            ▼            ▼            ▼              │
│ ┌──────┐ ┌──────┐ ┌──────────┐ ┌──────────┐ ┌─────────┐          │
│ │Topic │ │Script│ │ElevenLabs│ │  Pexels  │ │Metadata │          │
│ │Generator│ │Generator│ │  TTS     │ │  Video   │ │Generator│          │
│ └──────┘ └──────┘ └──────────┘ └──────────┘ └─────────┘          │
│    │         │            │            │            │              │
│    └─────────┴────────────┴─────┬──────┴────────────┘              │
│                                 │                                   │
│                                 ▼                                   │
│                        ┌──────────────┐                            │
│                        │   FFmpeg     │                            │
│                        │   Assembly   │                            │
│                        └──────────────┘                            │
│                                 │                                   │
│                                 ▼                                   │
│                        ┌──────────────┐                            │
│                        │   YouTube    │                            │
│                        │   Upload     │                            │
│                        └──────────────┘                            │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

## 2. Component Responsibilities

| Component | Responsibility |
|-----------|----------------|
| OpenClaw Agent | Human interface, trigger pipeline, status monitoring |
| n8n Scheduler | Workflow orchestration, scheduling, monitoring |
| Topic Generator | Generate Shorts topic ideas using LLM |
| Script Generator | Generate 30-60s scripts |
| ElevenLabs TTS | Convert script to audio MP3 |
| Pexels API | Fetch vertical videos |
| FFmpeg Assembly | Combine video + audio + subtitles |
| YouTube Upload | Auth & upload to YouTube |
| Storage | Organized folder structure |

## 3. Folder Structure

```
/project/
├── config.yaml              # Main configuration
├── requirements.txt        # Python dependencies
├── Dockerfile             # Docker image
├── docker-compose.yml     # Docker compose
│
├── scripts/               # Python scripts
│   ├── __init__.py
│   ├── orchestrator.py   # Main pipeline controller
│   ├── topic_generator.py
│   ├── script_generator.py
│   ├── tts_generator.py
│   ├── video_fetcher.py
│   ├── video_assembler.py
│   ├── thumbnail_generator.py
│   ├── metadata_generator.py
│   ├── youtube_uploader.py
│   └── logger.py
│
├── audio/                 # Generated audio files
├── video/                 # Downloaded/raw videos
├── output/                # Final Shorts videos
├── thumbnails/            # Generated thumbnails
├── temp/                  # Temporary files
└── logs/                  # Execution logs
```

## 4. API Integration

### ElevenLabs TTS
- Endpoint: `https://api.elevenlabs.io/v1/text-to-speech/{voice_id}`
- API Key: Stored in config/secrets
- Output: MP3 file

### Pexels API
- Endpoint: `https://api.pexels.com/videos/search`
- API Key: Stored in config/secrets
- Search: vertical videos, 30-60s duration

### YouTube Data API v3
- OAuth 2.0 authentication
- Token storage: `~/.youtube-upload-credentials.json`
- Upload endpoint: `https://www.googleapis.com/upload/youtube/v3/videos`

## 5. Automation Flow

```
Daily Trigger (00:00)
       │
       ▼
┌──────────────────┐
│ Generate Topics  │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Generate Script │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Generate TTS    │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Fetch Video     │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ FFmpeg Assembly │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Generate Thumb   │ (optional)
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Generate Meta   │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Upload YouTube  │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Log & Notify    │
└──────────────────┘
```

## 6. n8n Workflow

- Trigger: Cron (daily at 00:00)
- HTTP Request → Python orchestrator
- Wait loop for completion
- Status check & notification

## 7. OpenClaw Skill

```
youtube-shorts/
├── skill.yaml
├── manifest.json
├── src/
│   └── main.ts
├── config/
│   └── schema.json
└── README.md
```

Commands:
- `generate` - Run full pipeline
- `status` - Check pipeline status
- `upload` - Manual upload

## 8. Scalability Plan

- Multiple pipeline instances
- Queue system (Redis)
- Video library caching
- Rate limiting for APIs
