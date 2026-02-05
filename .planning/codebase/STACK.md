# Technology Stack

**Analysis Date:** 2026-02-05

## Languages

**Primary:**
- Python 3.14.2 - Core application logic, audio generation, AI integration
- JavaScript/HTML/CSS - Web UI, frontend interactivity

**Secondary:**
- JSON - Configuration format for workouts and plans
- Shell Script - Deployment/execution (run.sh)

## Runtime

**Environment:**
- Python 3.14.2 (macOS homebrew: `/opt/homebrew/opt/python@3.14`)
- Virtual environment: `venv/` (Python 3.14.2)

**Package Manager:**
- pip (bundled with Python)
- Lockfile: Not present (no requirements.txt or similar)

## Frameworks

**Web:**
- Flask 3.1.2 - Web framework for `/generate`, `/create-plan`, workout endpoints
  - Location: `app.py`
  - Handles session management, request routing, file serving

**Testing:**
- Not detected - no test files found

**Build/Dev:**
- numpy 2.4.2 - Numerical computing, audio signal processing
- scipy 1.17.0 - Scientific computing (used by pedalboard)
- pedalboard 0.9.22 - Digital audio effects/DSP library
  - Provides: Reverb, Distortion, Compressor, HighpassFilter, LowpassFilter, Phaser, Chorus
  - Used in: `industrial.py`, `demo_generator.py`

## Key Dependencies

**Critical:**
- Flask 3.1.2 - Web server framework
- OpenAI 2.16.0 - Chat API integration (workout generation via GPT-4o)
  - Client: `openai.chat.completions.create()`
  - Model: `gpt-4o`
  - Used in: `app.py`, `plan_generator.py`
- numpy 2.4.2 - Audio/DSP operations
- pedalboard 0.9.22 - Industrial sound synthesis and effects
  - pedalboard_native (C++ extension for audio processing)

**Audio/Media:**
- ffmpeg (external CLI tool) - Audio format conversion (mp3 ↔ wav)
- sox (external CLI tool) - Audio manipulation (via subprocess)
- macOS `say` command - TTS fallback (voice-rate-adjustable)

**HTTP/API:**
- httpx 0.28.1 - HTTP client (dependency chain from openai)
- httpcore 1.0.9 - Lower-level HTTP library
- certifi 2026.1.4 - SSL certificate validation

**Utilities:**
- tqdm 4.67.3 - Progress bars
- Pydantic 2.12.5 - Data validation (used by OpenAI SDK)
- Jinja2 3.1.6 - Template rendering (Flask default)
- Click 8.3.1 - CLI utilities (Flask dependency)

## Configuration

**Environment:**
- `OPENAI_API_KEY` - OpenAI API authentication
- `ELEVENLABS_API_KEY` - ElevenLabs TTS API key (fallback/alternative)
- `FLASK_SECRET_KEY` - Flask session encryption (defaults to unsafe value in dev)

**Build:**
- No build configuration files detected (no webpack, Vite, etc.)
- Flask serves static HTML templates directly
- Audio generation via CLI subprocess calls to `generate.py`

## Platform Requirements

**Development:**
- macOS (Darwin) - Required for `say` command for voice TTS
- ffmpeg - Audio format conversion
- sox - Audio manipulation
- Python 3.14.2
- Virtual environment with packages listed above

**Production:**
- Runs on macOS or Linux with ffmpeg/sox available
- OpenAI API key required (external service)
- ElevenLabs API key optional (for voice provider selection)
- No persistent database - stores plans as JSON files to `plans/` directory
- Session state stored in Flask encrypted cookies

## External Tools

**Audio Generation:**
- macOS `say` command - Default voice TTS (Samantha voice, configurable rate 155 default)
- ElevenLabs TTS API - Alternative provider via `generate_voice_clip_elevenlabs()`
- ffmpeg - MP3/WAV conversion
- sox - Audio mixing/processing

**API Clients:**
- OpenAI Python SDK - Chat API for workout generation
- HTTP via urllib (built-in) - Direct ElevenLabs API calls

## Storage

**Persistent:**
- JSON files in `plans/` - Serialized periodized workout plans
- JSON files in `workout.json` - Current workout configuration
- Audio files in `output.mp3` - Generated workout audio

**Temporary:**
- Voice clips cache in `clips/` directory (pre-generated for numbers, phases)
- WAV temp files during audio mixing pipeline

---

*Stack analysis: 2026-02-05*
