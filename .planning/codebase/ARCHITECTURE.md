# Architecture

**Analysis Date:** 2026-02-05

## Pattern Overview

**Overall:** Layered multi-service system with specialized generators

**Key Characteristics:**
- Modular pipeline architecture: JSON config → Generation → Mixing → Output
- Three distinct generator systems: single workouts, multi-week plans, industrial audio layers
- Web frontend (Flask) with session-based plan management
- CLI-driven audio generation with concurrent processing
- Beat-synced timing model based on BPM and beat structure

## Layers

**Web Application Layer:**
- Purpose: User interface and session management
- Location: `app.py`
- Contains: Flask routes, templating, file serving, plan management
- Depends on: Plan generator, audio generator (via subprocess)
- Used by: Web browsers via HTTP

**Workout Configuration Layer:**
- Purpose: Serialize workout structure as JSON with timing information
- Location: `workout.json` (runtime), `examples/` (templates)
- Contains: Section definitions (intro, exercise, rest, cooldown), audio settings, phase timing
- Depends on: App layer produces these, generators consume
- Used by: Generate, plan_generator, industrial modules

**Audio Generation Layer:**
- Purpose: Convert workout JSON into playable MP3 audio
- Location: `generate.py`
- Contains: Timeline building, voice generation, beat synthesis, mixing
- Depends on: Workout config, industrial module, external services (ElevenLabs/macOS say)
- Used by: App layer (via subprocess), direct CLI invocation

**Plan Generation Layer:**
- Purpose: Expand user questionnaire into multi-week periodized plans
- Location: `plan_generator.py`
- Contains: Plan structure generation, day-level workout generation, progress tracking, OpenAI integration
- Depends on: OpenAI API, audio generator (for daily workouts)
- Used by: App layer (`/plan/*` routes)

**Industrial Effects Layer:**
- Purpose: Generate progressive intensity audio elements
- Location: `industrial.py`
- Contains: Intensity mapping, element selection, pedalboard effects, sample generation
- Depends on: pedalboard library, sample files
- Used by: Generate module for exercise-level layering

**Static Assets:**
- Purpose: Pre-generated audio clips and templates
- Location: `clips/` (voice/tone/timing), `samples/` (demo samples), `templates/` (HTML)
- Contains: Tones (frequencies), numbers (1-20), phase cues, HTML UI
- Depends on: Nothing
- Used by: Generate module, Flask rendering

## Data Flow

**Single Workout Generation:**

1. User enters description → POST `/generate`
2. `app.py` sends to OpenAI with SYSTEM_PROMPT
3. OpenAI returns workout JSON → saved to `workout.json`
4. `app.py` spawns `python3 generate.py` subprocess
5. `generate.py` reads `workout.json`
6. Builds timeline: converts beats → seconds with voice/tone/tick entries
7. Generates beat track with conditional hi-hats (exercise vs. rest)
8. Renders all voice clips in parallel (ThreadPoolExecutor, max 5 workers)
9. Generates industrial layers (if enabled) with progressive intensity
10. Mixes all layers using ffmpeg with adelay and volume
11. Normalizes and encodes to MP3 → `output.mp3`
12. Cleans up temporary `.wav` files
13. User downloads from `/download` or streams from `/audio`

**Multi-Week Plan Flow:**

1. User answers questionnaire → POST `/plan/generate`
2. `app.py` sends to OpenAI with PLAN_STRUCTURE_PROMPT
3. OpenAI returns plan JSON (macrocycle, mesocycles, microcycles)
4. `app.py` calls `plan_generator.save_plan()` → stores in `plans/{plan_id}.json`
5. Session stored: `active_plan_id`
6. User navigates to `/plan/calendar` → displays all weeks
7. User clicks workout day → GET `/plan/day/{week}/{day_num}`
8. User clicks "Start Workout" → POST `/plan/start/{week}/{day_num}`
9. `plan_generator.generate_day_workout()` expands day to full workout JSON
10. Same flow as single generation: write to `workout.json`, run `generate.py`
11. User finishes → POST `/plan/complete/{week}/{day_num}` → updates `progress.completed_days`

**State Management:**

- **Plans**: Persisted to disk as `plans/{uuid}.json` with progress tracking
- **Sessions**: Flask sessions store `active_plan_id` in cookies
- **Generated Audio**: Single output file `output.mp3` (overwritten per generation)
- **Temporary Files**: Voice clips, tone files deleted after mixing
- **Configuration**: Environment variables for API keys, sensible defaults for BPM/volumes

## Key Abstractions

**Workout Section:**
- Purpose: Represents a temporal block in a workout (intro, exercise, rest, cooldown)
- Examples: `app.py` lines 44-140 (SYSTEM_PROMPT), `generate.py` lines 150-268 (build_timeline)
- Pattern: Discriminated union by `type` field; intro/cooldown/rest share structure; exercise branches on `reps` vs `hold_beats`

**Beat-Time Mapping:**
- Purpose: Convert beat numbers to seconds for sequencing audio elements
- Examples: `generate.py` lines 140-273 (build_timeline returns timeline with times)
- Pattern: `beat_sec = 60 / bpm`; all timeline entries have `time` field in seconds

**Exercise Ranges:**
- Purpose: Track which beat ranges contain exercises for conditional hi-hat layering
- Examples: `generate.py` lines 144-145, 255-256, 354-368
- Pattern: Tuples of `(exercise_index, start_beat, end_beat)` passed through generation pipeline

**Plan Structure:**
- Purpose: Represent multi-week periodization with macrocycle → mesocycle → microcycle hierarchy
- Examples: `plan_generator.py` PLAN_STRUCTURE_PROMPT (lines 50-125)
- Pattern: JSON with `macrocycle`, `mesocycles` (phase info), `microcycles` (weekly), `progress` (tracking)

## Entry Points

**Web Application:**
- Location: `app.py` line 483 (`if __name__ == '__main__': app.run(...)`)
- Triggers: `python3 app.py` or Flask development server
- Responsibilities: Start Flask server on port 5050, handle HTTP routes

**Audio Generator (CLI):**
- Location: `generate.py` line 677 (`if __name__ == "__main__": main()`)
- Triggers: `python3 generate.py` (reads `workout.json`)
- Responsibilities: Full audio generation pipeline, writes `output.mp3`

**Demo Generator:**
- Location: `demo_generator.py` (specialized for preset configs)
- Triggers: `python3 demo_generator.py`
- Responsibilities: Generate demo samples and industrial elements showcases

**Industrial Examples:**
- Location: `industrial.py` (module exports functions, no main entry point)
- Triggers: Imported by `generate.py`
- Responsibilities: Intensity calculation, element selection, audio synthesis

## Error Handling

**Strategy:** Try-except with user-facing error messages returned as JSON

**Patterns:**

**OpenAI/ElevenLabs API Errors:**
- Location: `app.py` lines 216-217, 168-177
- Handling: Catch `openai.OpenAIError`, return 500 with error message
- Location: `generate.py` lines 62-63
- Handling: Catch `urllib.error.HTTPError`, raise with API code and body

**Voice Generation Fallback:**
- Location: `generate.py` lines 440-448
- Pattern: Try ElevenLabs first; on exception, fall back to macOS `say` command
- Logs warning to stderr, continues processing

**JSON Validation:**
- Location: `app.py` lines 189-190, 214-215
- Pattern: Catch `json.JSONDecodeError`, return 400 with error
- Subprocess errors: Catch return code, return 500 with stderr

**File Operations:**
- Location: `app.py` lines 224-227, 231-235
- Pattern: Check file existence before serving; return 404 if missing

## Cross-Cutting Concerns

**Logging:**
- Strategy: Print to stdout during generation for user visibility
- Used in: `generate.py` (print statements at key stages)
- Outputs: Progress indicators, timing info, element selections

**Validation:**
- OpenAI prompt output: Markdown cleanup (lines 182-187 in app.py)
- Workout JSON schema: Implicit (relies on OpenAI following SYSTEM_PROMPT)
- Plan JSON schema: Implicit (relies on OpenAI following PLAN_STRUCTURE_PROMPT)
- No explicit JSON schema validation

**Authentication:**
- Session-based: Flask `session` stores `active_plan_id`
- No user accounts or login; single-user per browser
- No API keys exposed (environment variables used)

**Concurrency:**
- Voice generation: ThreadPoolExecutor with 5 workers (line 458 in generate.py)
- No locking or race conditions (each worker generates unique file)
- Subprocess calls are blocking (generate.py waits for subprocess to complete)

---

*Architecture analysis: 2026-02-05*
