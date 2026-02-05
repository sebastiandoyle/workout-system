# External Integrations

**Analysis Date:** 2026-02-05

## APIs & External Services

**AI/LLM:**
- OpenAI Chat API (GPT-4o) - Generates workout JSON configs from natural language descriptions
  - SDK: `openai` 2.16.0 (Python)
  - Auth: `OPENAI_API_KEY` environment variable
  - Endpoint: `openai.chat.completions.create(model="gpt-4o")`
  - Used in: `app.py` (`/generate` endpoint), `plan_generator.py` (periodized plan generation)
  - System prompts: Defined in `SYSTEM_PROMPT` and `PLAN_STRUCTURE_PROMPT` for consistent JSON output

**Text-to-Speech:**
- macOS `say` command - Default TTS provider
  - Voice: "Samantha" (system voice)
  - Voice rate: Configurable (default 155 words/min)
  - Used in: `generate.py` (`generate_voice_clip()`)
  - Platform: macOS only
  - Cost: Free (built-in)

- ElevenLabs TTS API - Premium alternative voice provider
  - SDK: Direct HTTP API via urllib
  - Auth: `ELEVENLABS_API_KEY` environment variable
  - Hardcoded Voice ID: `84yuFV7fIwwRDBkdW7At`
  - Endpoint: `https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}`
  - Model: `eleven_multilingual_v2`
  - Used in: `generate.py` (`generate_voice_clip_elevenlabs()`)
  - Selection: User chooses provider via `voice_provider` parameter in `/generate` request

## Data Storage

**Databases:**
- None detected - system is file-based only

**File Storage:**
- Local filesystem (relative to project root)
  - Workout plans: `plans/` directory (JSON files with UUID filenames)
  - Audio output: `output.mp3` (generated per request)
  - Voice clips cache: `clips/` directory (pre-rendered voice cues)
  - Temporary audio: WAV files during mixing pipeline (cleaned up)

**Caching:**
- Voice clip pre-generation: Numbers (1-100), phase cues ("Down", "Up", etc.)
  - Location: `clips/` directory
  - Format: WAV files
  - Strategy: Named by text to allow cache reuse

## Authentication & Identity

**Auth Provider:**
- Custom session-based - Flask encrypted cookies
  - Session var: `active_plan_id` (stores current workout plan ID)
  - Secret key: `FLASK_SECRET_KEY` environment variable (unsafe default in code)
  - No user authentication - app is single-user or anonymous

**Third-party Auth:**
- None detected - no OAuth, no user login

## Monitoring & Observability

**Error Tracking:**
- None detected - no Sentry, Rollbar, or similar

**Logs:**
- Console output from subprocess calls to `generate.py`
- Flask access logs (default)
- No structured logging detected

**Debugging:**
- Subprocess `capture_output=True` for error capture in `app.py`
- OpenAI exceptions caught as `openai.OpenAIError`
- ElevenLabs HTTP errors caught as `urllib.error.HTTPError`

## CI/CD & Deployment

**Hosting:**
- Local development only - No detected cloud deployment

**CI Pipeline:**
- None detected - No GitHub Actions, GitLab CI, or similar

**Build Process:**
- Manual: `python3 generate.py` or web endpoint trigger
- No automated builds or artifact management

## Environment Configuration

**Required env vars:**
- `OPENAI_API_KEY` - OpenAI API key (required to enable `/generate` endpoint)

**Optional env vars:**
- `ELEVENLABS_API_KEY` - ElevenLabs API key (fallback to hardcoded default)
- `FLASK_SECRET_KEY` - Flask session encryption (defaults to unsafe string if not set)

**Secrets location:**
- Environment variables only
- Hardcoded fallback: `ELEVENLABS_API_KEY` defaults to `sk_9399f9cef850c3713607d6fc7a1b5d30114011f1407ee146` if env var missing
  - **Security concern**: Exposed API key in source code

## Webhooks & Callbacks

**Incoming:**
- None detected

**Outgoing:**
- None detected

## Integration Points Summary

| Service | Type | Auth Method | Purpose | Required |
|---------|------|-------------|---------|----------|
| OpenAI Chat API | LLM | API Key (env var) | Generate workout JSON from descriptions | Yes* |
| ElevenLabs TTS | Voice TTS | API Key (env var) | Alternative premium voice generation | No (fallback to macOS `say`) |
| macOS `say` | Voice TTS | System command | Free voice cues (default) | Yes (macOS only) |
| FFmpeg | CLI tool | No auth | MP3/WAV format conversion | Yes |
| Sox | CLI tool | No auth | Audio mixing pipeline | Yes |

*Only for `/generate` endpoint; main app functional without it

---

*Integration audit: 2026-02-05*
