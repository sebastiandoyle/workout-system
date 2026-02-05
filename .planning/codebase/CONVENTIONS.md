# Coding Conventions

**Analysis Date:** 2026-02-05

## Naming Patterns

**Files:**
- Python scripts use lowercase with underscores: `generate.py`, `plan_generator.py`, `industrial.py`
- Main application file: `app.py`
- Utility/module files: descriptive names matching their functionality
- JSON config files: descriptive lowercase: `workout.json`, `test_workout.json`

**Functions:**
- Lowercase with underscores (snake_case): `generate_voice_clip()`, `build_timeline()`, `get_intensity_level()`
- Descriptive verb-noun pattern: `generate_*`, `build_*`, `save_*`, `get_*`, `apply_*`
- Functions with single responsibility: `generate_beat_with_hihats()`, `generate_tone()`, `apply_pedalboard()`

**Variables:**
- Lowercase with underscores: `beat_sec`, `current_beat`, `exercise_ranges`, `timeline`
- Config/lookup dicts use uppercase with underscores: `PHASE_PARAMS`, `INTENSITY_CONFIG`, `INDUSTRIAL_ELEMENTS`
- Loop variables use short names: `rep`, `phase`, `call`, `elem`, `f` (for file handles)

**Classes:**
- Not heavily used; codebase is procedural/functional style
- When needed, use PascalCase (not observed in current codebase)

**Constants:**
- Uppercase with underscores: `ELEVENLABS_API_KEY`, `CLIPS_DIR`, `SAMPLE_RATE`, `BPM`, `BEAT_SEC`
- Directory paths: `PLANS_DIR`, `CLIPS_DIR`, `DEMOS_DIR`, `SAMPLES_DIR`
- Configuration thresholds: `DEMO_DURATION`, `ELEVENLABS_VOICE_ID`

## Code Style

**Formatting:**
- No explicit formatter detected (no `.prettierrc`, `black` config, or `pylintrc`)
- Line length: ~120 characters (observed in actual code)
- Indentation: 4 spaces (Python standard)
- String quoting: Double quotes preferred in function calls and data structures

**Linting:**
- No linting config detected (.eslintrc, pylint, flake8)
- Code follows implicit PEP 8 guidelines
- Docstrings: Used in key functions with triple-quote format

**Example docstring pattern** (`industrial.py`):
```python
def get_intensity_level(progress):
    """
    Map workout progress (0.0-1.0) to intensity level (1-5).

    Args:
        progress: Float between 0.0 and 1.0 representing workout completion

    Returns:
        Integer intensity level 1-5
    """
```

## Import Organization

**Order:**
1. Standard library imports (json, subprocess, os, urllib.*, threading, etc.)
2. Third-party imports (openai, numpy, pedalboard, flask, etc.)
3. Local imports (plan_generator, industrial, etc.)

**Example from `app.py`:**
```python
from flask import Flask, render_template, request, jsonify, send_file, session, redirect, url_for
import openai
import subprocess
import os
import json

from plan_generator import (
    generate_plan_structure,
    generate_day_workout,
    save_plan,
    load_plan,
    update_plan_progress,
    get_plan_summary
)
```

**Path Aliases:**
- No path aliases detected; relative imports used where needed
- Absolute file paths constructed with `os.path.join()` and `os.path.dirname(os.path.abspath(__file__))`

## Error Handling

**Patterns:**
- Explicit exception catching with specific exception types:
  - `json.JSONDecodeError` for JSON parsing
  - `openai.OpenAIError` for API calls
  - `urllib.error.HTTPError` for network requests
  - Generic `Exception` for catch-all fallbacks

**Example from `app.py`:**
```python
try:
    # API call or operation
    response = openai.chat.completions.create(...)

except json.JSONDecodeError as e:
    return jsonify({'error': f'Invalid JSON: {str(e)}'}), 500
except openai.OpenAIError as e:
    return jsonify({'error': f'OpenAI API error: {str(e)}'}), 500
except Exception as e:
    return jsonify({'error': str(e)}), 500
```

**API Error Handling** (`generate.py`):
```python
try:
    with urllib.request.urlopen(req) as response:
        audio_content = response.read()
except urllib.error.HTTPError as e:
    raise Exception(f"ElevenLabs API error: {e.code} - {e.read().decode()}")
```

## Logging

**Framework:** `print()` statements (no formal logging library)

**Patterns:**
- Progress updates printed to stdout during generation
- Format: `  Generated: filename.wav` (with 2-space indent for sub-tasks)
- Example from `generate.py`:
  ```python
  print("  Generated: tone_down.wav")
  print(f"Generating {duration_sec:.1f}s beat track at {bpm} BPM...")
  ```

**When to Log:**
- Asset generation completion (voice clips, tones, beats)
- File creation and conversion steps
- Progress checkpoints in long-running operations

## Comments

**When to Comment:**
- Complex algorithmic sections: timeline building, intensity mapping
- Non-obvious business logic: how BPM/beat calculations work
- Data structure explanations: what timeline arrays contain

**Observed Pattern:**
```python
# List of (index, start_beat, end_beat) for exercises
exercise_ranges = []  # Clear intention comment
```

**JSDoc/TSDoc:**
- Not used (Python codebase)
- Function docstrings use NumPy style (seen in `industrial.py`)

## Function Design

**Size:**
- Functions generally 20-60 lines
- Longer functions (80+ lines) handle multi-step processes (e.g., `build_timeline()`)
- Clear separation of concerns: parsing, generation, effects, mixing

**Parameters:**
- Typically 2-5 parameters per function
- Config dicts passed as single parameters when multiple related args needed
- Optional parameters use default values: `rate=155`, `seed=None`, `volume=0.6`

**Return Values:**
- Single return value preferred
- Tuples used when returning related data: `return timeline, total_seconds, exercise_ranges`
- None returned implicitly for void operations (file writes, subprocess calls)

**Example from `plan_generator.py`:**
```python
def generate_day_workout(plan, week, day):
    """Generate full workout.json for a specific day in the plan."""
    # Args documented in docstring
    # Returns dict: Full workout.json structure
```

## Module Design

**Exports:**
- All public functions are module-level
- No explicit `__all__` declarations observed
- Modules are single-responsibility: `industrial.py` for intensity layering, `plan_generator.py` for periodization

**Barrel Files:**
- Not used; flat file structure with direct imports

**Example from `app.py`:**
```python
from plan_generator import (
    generate_plan_structure,
    generate_day_workout,
    save_plan,
    load_plan,
    update_plan_progress,
    get_plan_summary
)
```

## HTTP/API Conventions

**Flask Routes** (`app.py`):
- Route decorators use leading slash: `@app.route('/')`
- REST methods explicit: `methods=['POST']`, `methods=['GET']` (implicit)
- Query params and body data accessed via `request.json`, `request.args`
- Responses use `jsonify()` wrapper for consistency

**JSON Response Pattern:**
```python
# Success
return jsonify({'success': True, 'data': value})

# Error with HTTP status codes
return jsonify({'error': 'Message'}), 400  # Bad request
return jsonify({'error': 'Message'}), 404  # Not found
return jsonify({'error': 'Message'}), 500  # Server error
```

## Configuration

**Environment Variables:**
- API keys: `OPENAI_API_KEY`, `ELEVENLABS_API_KEY`, `FLASK_SECRET_KEY`
- Pattern: `os.environ.get('KEY', 'default_value')`

**JSON Configuration:**
- Workout structure: `workout.json` (main config file)
- Example configs: `examples/` directory
- Plan files: `plans/` directory (generated per user)

**Constants in Code:**
- BPM and timing: `bpm = 132` (default), `beat_sec = 60 / bpm`
- Audio settings: voice rate `155`, volumes `0.45-0.5`
- Directories: relative paths with `os.path.join()` for portability

---

*Convention analysis: 2026-02-05*
