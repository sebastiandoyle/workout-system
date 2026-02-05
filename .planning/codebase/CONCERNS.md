# Codebase Concerns

**Analysis Date:** 2026-02-05

## Security Issues

**Hardcoded ElevenLabs API Key:**
- Issue: Live API key exposed in source code as default fallback
- Files: `generate.py` line 28
- Code: `ELEVENLABS_API_KEY = os.environ.get('ELEVENLABS_API_KEY', 'sk_9399f9cef850c3713607d6fc7a1b5d30114011f1407ee146')`
- Impact: Key is publicly visible in git history; anyone with repo access can make API calls
- Fix approach: Remove hardcoded default, require explicit environment variable; audit this key for compromise

**Weak Flask Secret Key Default:**
- Issue: Non-cryptographic placeholder secret key if env var not set
- Files: `app.py` line 27
- Code: `app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'workout-generator-secret-key-change-in-prod')`
- Impact: Session cookies/CSRF tokens compromised if env var not set in production
- Fix approach: Generate random secret key or fail loudly if not provided; never use default in production

## Tech Debt

**Subprocess Error Handling:**
- Issue: Multiple `subprocess.run()` calls lack error handling for failures
- Files: `generate.py`, `industrial.py`, `demo_generator.py`
- Pattern: Most `subprocess.run()` calls use `check=True` but no try-except wrapping
- Problem: If sox, ffmpeg, or ffprobe fails mid-process, temporary files accumulate on disk
- Fix approach: Wrap subprocess calls in try-finally blocks to ensure cleanup; log stderr on failure

**Temporary File Cleanup:**
- Issue: Cleanup logic scattered and conditional, relies on error-free execution
- Files: `generate.py` (lines 414-424), `industrial.py` (cleanup blocks throughout)
- Examples: Files like "beat_full.wav", "pattern_kick_64.wav", "temp_voice_*.wav" created during generation
- Risk: If subprocess fails, cleanup never runs; temp directory accumulates 100s of orphaned audio files
- Fix approach: Use context managers or guaranteed cleanup (try-finally), validate files exist before removing

**Monolithic Main Functions:**
- Issue: `main()` functions are 80+ lines with deeply nested logic
- Files: `generate.py` lines 589-677 (main), `demo_generator.py` lines 810-860 (main)
- Impact: Hard to test individual steps; difficult to recover from mid-process failures
- Fix approach: Break into smaller functions (generate_clips, build_timeline, mix_all, cleanup)

**Float Calculation Precision:**
- Issue: Beat timing uses floating-point arithmetic without rounding safeguards
- Files: `generate.py` line 141 (`beat_sec = 60 / bpm`), timeline calculations
- Pattern: `(section_start_beat + elem['beat']) * beat_sec` can produce timing drift
- Risk: Audio sync issues compound across 10+ minute workouts; voice/tone misalignment
- Fix approach: Use integer beat counts internally, convert to seconds only at final mix step

## Missing Validations

**JSON Schema Validation:**
- Issue: workout.json from OpenAI accepted without schema validation
- Files: `app.py` lines 189-190, `plan_generator.py` lines 304, 411
- Pattern: `json.loads()` with no subsequent validation of required fields
- Risk: Missing 'sections', 'bpm', 'audio_settings' fields cause KeyError crashes mid-generation
- Fix approach: Create JSON schema validator (jsonschema library) for workout and plan structures

**Exercise Configuration Bounds:**
- Issue: Rep counts, beat values not validated
- Files: `generate.py` build_timeline() accepts any rep count, beat value
- Example: If 'reps': 1000 in config, generates 100+ minute exercise with excessive voice clips
- Risk: OOM errors on malformed input; runaway generation time
- Fix approach: Validate reps (max 50), beats (max 1000), exercise count (max 20)

**File Path Traversal:**
- Issue: `/demos/<filename>` and `/samples/<filename>` routes don't validate path
- Files: `app.py` lines 244-249, 257-264
- Pattern: `os.path.join(demos_dir, filename)` with no path sanitization
- Risk: Request `/demos/../../.env` could leak secrets
- Fix approach: Use `os.path.basename()` to strip directory components; whitelist safe characters

## Performance Bottlenecks

**Parallel Voice Generation Timeout:**
- Issue: ThreadPoolExecutor with 5 workers; no timeout or cancellation
- Files: `generate.py` lines 456-464
- Pattern: If ElevenLabs API slow/down, hangs for entire workout generation
- Risk: User request hangs for 5+ minutes; Flask timeout kills process mid-mix
- Fix approach: Add timeout to ThreadPoolExecutor, implement circuit breaker for API failures

**Redundant Audio Generation:**
- Issue: Same clips (numbers 1-20, phases "up/down/hold") regenerated every workout
- Files: `generate.py` lines 113-136, `generate_number_clips()` called every time
- Impact: Each workout generation regenerates 20+ voice clips (50+ subprocess calls)
- Fix approach: Cache clips on disk with age check; only regenerate if missing/stale

**Large WAV Concatenations:**
- Issue: Beat track built by concatenating 64-beat patterns up to 100+ times
- Files: `generate.py` lines 337-340
- Pattern: `["sox"] + ["pattern_64.wav"] * 100 + [output]`
- Problem: Creates massive command-line arguments; subprocess overhead
- Fix approach: Generate in chunks (use sox trim/repeat with duration), or use Python audio lib

## Fragile Areas

**OpenAI JSON Parsing:**
- Issue: Fragile regex-based markdown code block stripping
- Files: `app.py` lines 182-187, `plan_generator.py` lines 297-302, `plan_generator.py` lines 404-409
- Code: Splits on backticks assuming OpenAI wraps JSON in triple-backticks
- Risk: If OpenAI changes format (single backticks, indentation), JSON parse fails
- Safe Modification: Use `json.JSONDecodeError` catch to provide helpful error; try multiple parsing strategies

**Plan Microcycle Requirement:**
- Issue: PLAN_STRUCTURE_PROMPT requires ALL weeks in output, but no validation enforces it
- Files: `plan_generator.py` lines 115-117 (prompt comment), lines 304-314 (no validation)
- Pattern: Prompt says "CRITICAL: Generate a microcycle object for EVERY week" but code accepts partial results
- Risk: If OpenAI returns weeks [1,2,3] for 8-week plan, accessing week [5] causes KeyError
- Safe Modification: Validate microcycles include all weeks 1..duration_weeks; return error if missing

**Industrial Element Lookup:**
- Issue: `ELEMENT_GENERATORS` dict lookup with no fallback
- Files: `industrial.py` line 1174
- Pattern: `if element in ELEMENT_GENERATORS:` check exists, but no logging of failed elements
- Risk: Silently skips unknown element names; user unaware feature missing from workout
- Safe Modification: Log warning "Unknown industrial element: X"; add to error summary

## Missing Critical Features

**Progress Persistence:**
- Issue: Plan progress tracked in JSON file with no locking/atomic writes
- Files: `plan_generator.py` lines 416-421
- Pattern: `json.dump()` directly to disk without temp+rename pattern
- Risk: Concurrent requests (user clicks "complete" twice) cause lost updates or corruption
- Fix approach: Use atomic file operations (write to temp, os.rename); or add file locking

**Batch Generation Queue:**
- Issue: Each `/generate` or `/plan/start` spawns subprocess immediately
- Files: `app.py` lines 202-206, 449-453
- Pattern: No rate limiting; 10 concurrent requests = 10 sox/ffmpeg processes
- Risk: CPU exhaustion; kills host machine performance
- Fix approach: Queue with max workers; return job ID + polling endpoint for status

**Error Recovery:**
- Issue: No way to resume failed workout generation
- Files: `app.py` lines 201-210
- Risk: If generation fails at 90% (after 2 min), user must restart; wasted time/API credits
- Fix approach: Save intermediate artifacts; implement resume endpoint

## Test Coverage Gaps

**No Unit Tests:**
- Issue: No test files in codebase
- Files: None found (`test_*.py`, `*_test.py`, `tests/` directory)
- Risk: Regressions go undetected; audio generation quality changes silently
- Critical Areas Not Tested:
  - `build_timeline()`: Beat calculation, exercise range detection
  - `generate_plan_structure()`: Week count validation, microcycle generation
  - `generate_day_workout()`: Proper exercise filtering per phase
  - JSON cleanup: markdown code block stripping edge cases

**No Integration Tests:**
- Issue: No end-to-end test for full workout generation
- Risk: Changes to audio pipeline break silently; users discover breakage
- Priority Areas:
  - Full plan generation + day workout generation
  - Audio mixing with industrial layers
  - Session management for plan tracking

**No Mocking for External APIs:**
- Issue: Code depends on live OpenAI, ElevenLabs APIs (no mocks)
- Files: All files that import openai, call ElevenLabs
- Risk: Tests can't run without API keys; CI/CD impossible

## Scaling Limits

**Session Storage:**
- Current: Flask session store (in-memory or signed cookies)
- Limit: No distributed session support
- Problem: Plan ID lost if process restarts; doesn't scale to multiple servers
- Scaling Path: Use Redis for session store; move to database-backed plan storage

**Audio Generation Speed:**
- Current: 10-minute workout takes 2-5 minutes to generate
- Constraint: Sequential voice clip generation, even with ThreadPoolExecutor
- Scaling Path: Implement audio streaming (send first 30s while rest generates); use batch TTS APIs

**Storage Location:**
- Current: All plans saved to `plans/` directory (local filesystem)
- Risk: Disk fills up; no cleanup; plans not backed up
- Scaling Path: Move to S3 or similar; implement TTL for old plans (auto-delete after 30 days)

**Concurrent Subprocess Limits:**
- Current: Multiple threads spawn sox/ffmpeg; no process pool
- System Limit: ~100 concurrent sox processes max (on typical machine)
- Scaling Path: Use centralized worker queue (Celery); limit concurrency globally

## Dependencies at Risk

**ElevenLabs API Dependency:**
- Risk: API outages block workout generation; no fallback
- Impact: If ElevenLabs down, all users waiting for voice generation
- Current Fallback: `generate.py` line 444 falls back to macOS `say` command
- Limitation: Fallback only works on macOS; Linux/Windows users blocked
- Migration Path: Support multiple TTS providers (Google Cloud TTS, AWS Polly); implement retry + circuit breaker

**OpenAI API Dependency:**
- Risk: Model changes (GPT-4 retired) break prompt structure
- Impact: AI-generated plans suddenly invalid JSON
- Mitigation: System prompts very detailed, but no version pinning
- Migration Path: Add version field to prompts; support multiple model versions

**Sox/FFmpeg System Dependencies:**
- Risk: Docker container without sox/ffmpeg breaks silently
- Current: Calls subprocess.run() assuming tools installed
- Fix: Add installation check at startup; clear error message if missing

## Code Quality Issues

**Magic Numbers:**
- Issue: BPM=132, beat_sec=60/bpm hardcoded throughout
- Files: `generate.py`, `demo_generator.py`, `industrial.py`
- Better: Define as module constants at top of file

**Inconsistent Naming:**
- Issue: Mix of `beat` vs `beats` in variable names
- Example: `duration_beats` vs `beat_sec` vs `beat_phase`
- Better: Standardize to singular (beat_duration_sec, beat_count)

**Duplicate Code:**
- Issue: Gabber kick generation repeated in `generate.py` and `demo_generator.py`
- Files: `demo_generator.py` lines 119-172 vs `industrial.py` lines 138-180
- Better: Extract to shared function in `industrial.py`

---

*Concerns audit: 2026-02-05*
