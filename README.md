# Workout Audio Generator

Generate custom workout audio with beat-synced voice guidance, tones, and music.

## Features

- **Beat-synced timing** - All cues land on beat boundaries (132 BPM default)
- **Tone cues** - Low tone (200Hz) for "down", high tone (400Hz) for "up"
- **Hi-hat energy** - Extra percussion during exercise portions
- **Voice guidance** - Form cues, rep counts, motivation, progress updates
- **3-2-1 countdowns** - Before each exercise
- **Configurable** - JSON-based workout definition

## Requirements

- macOS (uses `say` for text-to-speech)
- Python 3
- sox (`brew install sox`)
- ffmpeg (`brew install ffmpeg`)

## Quick Start

```bash
# Generate workout from workout.json
python3 generate.py

# Play the output
afplay output.mp3
```

## Workout Configuration

Edit `workout.json` to customize your workout. See `examples/` for more configs.

### Structure

```json
{
  "name": "Workout Name",
  "bpm": 132,
  "audio_settings": {
    "voice": "Samantha",
    "voice_rate": 155,
    "beat_volume": 0.45,
    "tone_volume": 0.5
  },
  "sections": [...]
}
```

### Section Types

#### Intro / Cooldown / Rest

```json
{
  "type": "intro",
  "duration_beats": 24,
  "elements": [
    {"beat": 0, "type": "voice", "text": "Welcome to your workout."},
    {"beat": 10, "type": "voice", "text": "Let's begin."}
  ]
}
```

#### Exercise (Rep-based)

```json
{
  "type": "exercise",
  "name": "Push-ups",
  "exercise_number": 1,
  "total_exercises": 3,
  "reps": 10,
  "phases": [
    {"name": "down", "beats": 4, "tone_freq": 200, "voice_cue": "Down"},
    {"name": "up", "beats": 2, "tone_freq": 400, "voice_cue": "Up"},
    {"name": "hold", "beats": 2, "tone_freq": 0, "voice_cue": ""}
  ],
  "intro": {
    "duration_beats": 24,
    "elements": [
      {"beat": 0, "type": "voice", "text": "Exercise 1 of 3. Push-ups."},
      {"beat": 20, "type": "voice", "text": "3"},
      {"beat": 21, "type": "voice", "text": "2"},
      {"beat": 22, "type": "voice", "text": "1"},
      {"beat": 23, "type": "voice", "text": "Go!"}
    ]
  },
  "form_cues": [
    {"at_rep": 5, "text": "Halfway!"},
    {"at_rep": 10, "text": "Last one!"}
  ],
  "outro": {
    "duration_beats": 8,
    "elements": [{"beat": 0, "type": "voice", "text": "Nice work!"}]
  }
}
```

#### Exercise (Hold-based, e.g., Plank)

```json
{
  "type": "exercise",
  "name": "Plank",
  "hold_beats": 88,
  "phases": [{"name": "hold", "tone_freq": 300}],
  "intro": {...},
  "time_calls": [
    {"at_beat": 22, "text": "10 seconds."},
    {"at_beat": 44, "text": "Halfway!"},
    {"at_beat": 88, "text": "Release!"}
  ],
  "outro": {...}
}
```

## Timing Reference

At 132 BPM:
- 1 beat = 0.4545 seconds
- 4 beats ≈ 1.8 seconds
- 22 beats ≈ 10 seconds
- 44 beats ≈ 20 seconds
- 66 beats ≈ 30 seconds
- 132 beats = 60 seconds

## Phase Configuration

| Phase | Beats | Duration | Tone | Purpose |
|-------|-------|----------|------|---------|
| down | 4 | 1.8s | 200Hz (low) | Eccentric movement |
| up | 2 | 0.9s | 400Hz (high) | Concentric movement |
| hold | 2 | 0.9s | none | Rest at top |

## Audio Layers

1. **Beat track** - Kick drum at BPM, hi-hats added during exercises
2. **Tone layer** - Phase change signals
3. **Voice layer** - All guidance and motivation

## Files

```
workout-system/
├── generate.py          # Main generator script
├── workout.json         # Your workout config
├── output.mp3           # Generated audio
├── clips/               # Pre-generated voice/tone clips
├── examples/            # Example workout configs
└── README.md
```

## Creating a New Workout

1. Copy `examples/workout_config_v4.json` to `workout.json`
2. Edit the sections, reps, phases, and voice text
3. Run `python3 generate.py`
4. Play with `afplay output.mp3`

## Tips

- **Form cues**: Add `form_cues` at specific reps for motivation
- **Rest at top**: Add a silent `hold` phase with `tone_freq: 0` and empty `voice_cue`
- **Tempo**: Adjust `beats` in phases to change exercise speed
- **Countdown**: Always include 3-2-1 in exercise intro for preparation
- **Progress**: Use "Exercise X of Y" and "Halfway!" for awareness
