# Testing Patterns

**Analysis Date:** 2026-02-05

## Test Framework

**Runner:**
- Not detected - No test framework currently integrated (pytest, unittest, vitest)

**Assertion Library:**
- Not applicable (no tests exist)

**Run Commands:**
- No test commands defined
- Manual testing via: `python3 generate.py` and web interface at `http://localhost:5050`

## Test File Organization

**Location:**
- No dedicated test directory structure
- Single test artifact: `test_workout.json` (configuration example, not a test file)

**Naming:**
- Not applicable (no test files)

**Structure:**
- Not applicable (no test files)

## Manual Testing Approach

**Current Pattern:**
The codebase uses manual testing through:
1. **Configuration-driven testing** - Example configs in `examples/` directory
2. **Web interface testing** - Flask app at `http://localhost:5050` with interactive forms
3. **Output validation** - Generated `output.mp3` files manually verified

**Test Configurations** (`examples/` directory):
- `workout_config.json` - Simple bodyweight test
- `workout_config_v3.json` - Earlier version example
- `workout_config_v4.json` - Latest version example
- `test_workout.json` - Minimal test case

**Example test config structure** (`test_workout.json`):
```json
{
  "name": "Test Workout",
  "bpm": 132,
  "audio_settings": {...},
  "sections": [...]
}
```

## Testing Integration Points

**API Testing:**
The Flask app provides manual test endpoints (`app.py`):
- `POST /generate` - Test workout generation from description
- `POST /plan/generate` - Test plan creation from questionnaire
- `POST /plan/start/<week>/<day>` - Test daily workout generation
- `POST /plan/complete/<week>/<day>` - Test progress tracking

**Integration Testing Points:**
1. **OpenAI API integration** - Tests generation of workout JSON from descriptions
   - Lives in: `app.py:generate()` (lines 161-219)
   - Validates JSON parsing, error handling

2. **Audio generation pipeline** - Tests subprocess calls and file creation
   - Lives in: `generate.py` (entire file)
   - Subprocess chains for `sox`, `ffmpeg`, ElevenLabs API

3. **Plan generation** - Tests periodization logic and microcycle generation
   - Lives in: `plan_generator.py` (entire file)
   - JSON parsing, UUID generation, datetime handling

4. **Session management** - Tests Flask session and plan persistence
   - Lives in: `app.py:plan_*()` routes (lines 274-481)
   - File I/O, JSON serialization, state management

## What Should Be Tested

**Critical Paths:**
1. **JSON Config Parsing** (`app.py` lines 190, 304)
   - Validate JSON structure parsing and markdown cleanup
   - Test edge cases: triple backticks, nested quotes

   ```python
   # Current logic (no tests)
   workout_json = workout_json.strip()
   if workout_json.startswith('```'):
       workout_json = workout_json.split('\n', 1)[1]
   ```

2. **Timeline Building** (`generate.py` lines 138-272)
   - Test beat synchronization calculations
   - Test exercise timing and voice cue placement
   - Test hold vs rep-based exercise handling

3. **Intensity Mapping** (`industrial.py` lines 34-53)
   - Test progress-to-intensity conversion
   - Test boundary conditions (0.0, 0.25, 0.5, 0.75, 1.0)

4. **Plan Structure Generation** (`plan_generator.py` lines 245-322)
   - Test mesocycle creation for different durations (4, 8, 12 weeks)
   - Test microcycle array completeness (all weeks generated)
   - Test phase progression (accumulation → intensification → realization → deload)

5. **File I/O** (`plan_generator.py` lines 370-385, `app.py` lines 198-199)
   - Test plan saving/loading from disk
   - Test JSON serialization of complex structures
   - Test error handling for missing files

## Test Coverage Gaps

**Untested Areas:**

| Area | What's Not Tested | Files | Risk |
|------|------------------|-------|------|
| **JSON Parsing** | Malformed OpenAI responses, edge cases in markdown cleanup | `app.py`, `plan_generator.py` | **HIGH** - Could crash on unexpected API output |
| **Audio Generation** | Subprocess failures, missing system tools (sox, ffmpeg), API rate limits | `generate.py`, `demo_generator.py` | **HIGH** - Silent failures or incomplete audio |
| **Exercise Timing** | Beat calculations for different BPM, rounding errors, floating-point precision | `generate.py:build_timeline()` | **MEDIUM** - Timing drift in long workouts |
| **Plan Persistence** | File corruption, concurrent access, disk space issues | `plan_generator.py` | **MEDIUM** - Lost progress data |
| **Session Management** | Multiple concurrent users, session expiry, plan switching | `app.py:plan_*()` | **MEDIUM** - User data corruption |
| **ElevenLabs API** | Network failures, API quota exhaustion, invalid voice IDs | `generate.py:generate_voice_clip_elevenlabs()` | **HIGH** - Silent API failures |
| **Periodization Logic** | Mesocycle alignment, phase distribution for edge case durations | `plan_generator.py:generate_plan_structure()` | **MEDIUM** - Unbalanced training phases |

## Recommended Testing Strategy

**Phase 1: Unit Tests (High Priority)**
```python
# Test locations: tests/test_plan_generator.py, tests/test_generate.py

# 1. JSON cleanup (app.py:generate)
def test_json_cleanup_with_markdown():
    # Input: ```json\n{...}\n```
    # Expected: Valid JSON dict

# 2. Intensity level mapping (industrial.py)
def test_intensity_levels():
    assert get_intensity_level(0.0) == 1
    assert get_intensity_level(0.25) == 2
    assert get_intensity_level(0.5) == 3
    assert get_intensity_level(0.75) == 4
    assert get_intensity_level(1.0) == 5

# 3. Timeline calculations (generate.py)
def test_timeline_beat_sync():
    # Verify beat timing calculations
    # Verify voice cue placement at correct beat boundaries

# 4. Plan structure completeness (plan_generator.py)
def test_microcycle_generation_all_weeks():
    plan = generate_plan_structure({
        'goal': 'build_muscle',
        'experience': 'beginner',
        'days_per_week': 4,
        'equipment': 'gym',
        'duration_weeks': 8
    })
    assert len(plan['microcycles']) == 8
    assert all(mc['week_number'] for mc in plan['microcycles'])
```

**Phase 2: Integration Tests (Medium Priority)**
```python
# Test locations: tests/test_integration.py

# 1. Full workout generation pipeline
def test_generate_to_audio_pipeline():
    # Generate workout JSON → save to disk → run generate.py → verify output.mp3

# 2. Plan creation and day generation
def test_plan_creation_and_day_workflow():
    # Create plan → generate day workout → verify structure

# 3. API error handling
def test_api_error_handling():
    # Mock OpenAI API failure → verify graceful error response
```

**Phase 3: Configuration Validation (Low Priority)**
```python
# Validate all example configs
def test_example_configs_valid():
    for config_file in glob('examples/*.json'):
        data = json.load(open(config_file))
        assert 'name' in data
        assert 'bpm' in data
        assert 'sections' in data
```

## Fixture and Factory Patterns

**Test Data Location (Recommended):**
- `tests/fixtures/` - Reusable JSON configs
- `tests/factories.py` - Factory functions for creating test plans

**Example Factory Pattern** (recommended for implementation):
```python
def create_test_workout(name="Test", bpm=132, num_exercises=2):
    """Factory for creating test workout configs"""
    return {
        "name": name,
        "bpm": bpm,
        "audio_settings": {
            "voice": "Samantha",
            "voice_rate": 155,
            "beat_volume": 0.45,
            "tone_volume": 0.5
        },
        "sections": [
            {
                "type": "intro",
                "duration_beats": 32,
                "elements": [{"beat": 0, "text": "Welcome"}]
            },
            # ... generate num_exercises exercise sections ...
            {
                "type": "cooldown",
                "duration_beats": 32,
                "elements": [{"beat": 0, "text": "Great job"}]
            }
        ]
    }

def create_test_plan(duration_weeks=8, days_per_week=4):
    """Factory for creating test periodized plans"""
    # ... returns full plan structure with metadata
```

## Testing Framework Recommendation

**Recommended:** pytest
- Lightweight, no boilerplate
- Works well with Python async/subprocess operations
- Clear assertion syntax

**Setup** (recommended):
```bash
# Install
pip install pytest pytest-cov

# Run
pytest tests/ -v --cov=.

# Watch mode (requires pytest-watch)
pip install pytest-watch
ptw tests/
```

**Config file** (recommended: `pytest.ini`):
```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --tb=short
```

## Error Scenarios to Test

**API Failures:**
- OpenAI rate limit (HTTP 429)
- OpenAI invalid request (HTTP 400)
- ElevenLabs API down (connection error)
- Malformed JSON response from LLM

**File System:**
- Missing `workout.json`
- Permission denied on `plans/` directory
- Disk full during audio generation
- Plan file corrupted

**Audio Generation:**
- `sox` not installed
- `ffmpeg` not installed
- Invalid phase configuration (reps=0)
- Exercise timeline overflow

## Mocking Strategy

**What to Mock:**
- OpenAI API calls (`openai.chat.completions.create`)
- ElevenLabs API calls (`urllib.request.urlopen`)
- Subprocess calls (`subprocess.run` for sox/ffmpeg)
- File I/O for performance (`json.load`, `json.dump`)

**What NOT to Mock:**
- JSON parsing/serialization (test real behavior)
- Dictionary lookups (test real phase mappings)
- Beat calculations (test real timing logic)

**Mock Example** (recommended pattern):
```python
from unittest.mock import patch, MagicMock

@patch('openai.chat.completions.create')
def test_generate_handles_api_error(mock_openai):
    mock_openai.side_effect = openai.OpenAIError("Rate limited")
    response = client.post('/generate', json={'description': 'test'})
    assert response.status_code == 500
    assert 'error' in response.json
```

---

*Testing analysis: 2026-02-05*
