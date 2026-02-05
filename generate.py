#!/usr/bin/env python3
"""
Workout Audio Generator v4
- Beat-synced timing (132 BPM)
- Tone cues for phase changes
- Hold at top of movement
- Hi-hat layer during exercises for energy
- Better intros with 3-2-1 countdown
"""

import json
import subprocess
import os

CLIPS_DIR = "clips"

def get_duration(filepath):
    """Get audio file duration in seconds"""
    result = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", filepath
    ], capture_output=True, text=True)
    return float(result.stdout.strip())

def generate_voice_clip(text, output_path, rate=155):
    """Generate a voice clip using macOS say command"""
    subprocess.run([
        "say", "-v", "Samantha", "-r", str(rate),
        "-o", output_path, text
    ], check=True)

def generate_tone(freq, duration, output_path, volume=0.6):
    """Generate a tone using sox"""
    subprocess.run([
        "sox", "-n", "-r", "44100", output_path,
        "synth", str(duration), "sine", str(freq),
        "fade", "l", "0", str(duration), str(duration * 0.5),
        "vol", str(volume)
    ], check=True)

def generate_tones():
    """Generate tone sound cues"""
    os.makedirs(CLIPS_DIR, exist_ok=True)

    # Low tone for "down" (200Hz)
    if not os.path.exists(f"{CLIPS_DIR}/tone_down.wav"):
        generate_tone(200, 0.15, f"{CLIPS_DIR}/tone_down.wav", 0.7)
        print("  Generated: tone_down.wav")

    # High tone for "up" (400Hz)
    if not os.path.exists(f"{CLIPS_DIR}/tone_up.wav"):
        generate_tone(400, 0.12, f"{CLIPS_DIR}/tone_up.wav", 0.7)
        print("  Generated: tone_up.wav")

    # Mid tone for "hold" (300Hz)
    if not os.path.exists(f"{CLIPS_DIR}/tone_hold.wav"):
        generate_tone(300, 0.2, f"{CLIPS_DIR}/tone_hold.wav", 0.6)
        print("  Generated: tone_hold.wav")

    # Tick for rep count (800Hz, short)
    if not os.path.exists(f"{CLIPS_DIR}/tick.wav"):
        generate_tone(800, 0.05, f"{CLIPS_DIR}/tick.wav", 0.4)
        print("  Generated: tick.wav")

def generate_number_clips():
    """Generate number voice clips 1-20"""
    os.makedirs(CLIPS_DIR, exist_ok=True)

    numbers = ["one", "two", "three", "four", "five", "six", "seven",
               "eight", "nine", "ten", "eleven", "twelve", "thirteen",
               "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
               "nineteen", "twenty"]

    for i, word in enumerate(numbers, 1):
        path = f"{CLIPS_DIR}/{i}.aiff"
        if not os.path.exists(path):
            generate_voice_clip(word.capitalize(), path, rate=180)
            print(f"  Generated: {i}.aiff")

def generate_phase_clips():
    """Generate phase voice clips"""
    os.makedirs(CLIPS_DIR, exist_ok=True)

    for word in ["down", "up", "hold"]:
        path = f"{CLIPS_DIR}/{word}.aiff"
        if not os.path.exists(path):
            generate_voice_clip(word.capitalize(), path, rate=180)
            print(f"  Generated: {word}.aiff")

def build_timeline(config):
    """Build complete timeline from config, tracking exercise sections"""
    bpm = config['bpm']
    beat_sec = 60 / bpm

    timeline = []
    exercise_ranges = []  # List of (start_beat, end_beat) for exercises
    current_beat = 0

    for section in config['sections']:
        section_start_beat = current_beat

        if section['type'] in ['intro', 'cooldown', 'rest']:
            for elem in section.get('elements', []):
                t = (section_start_beat + elem['beat']) * beat_sec
                timeline.append({
                    'time': t,
                    'type': 'voice',
                    'content': elem['text']
                })
            current_beat += section['duration_beats']

        elif section['type'] == 'exercise':
            exercise_start = current_beat

            # Exercise intro
            for elem in section['intro'].get('elements', []):
                t = (section_start_beat + elem['beat']) * beat_sec
                timeline.append({
                    'time': t,
                    'type': 'voice',
                    'content': elem['text']
                })
            current_beat += section['intro']['duration_beats']

            reps_start = current_beat

            # Check if it's a hold exercise (plank)
            if 'hold_beats' in section:
                hold_start_beat = current_beat

                # Add hold tone at start
                t = current_beat * beat_sec
                timeline.append({
                    'time': t,
                    'type': 'tone',
                    'content': 'hold'
                })

                # Add time calls
                for call in section.get('time_calls', []):
                    call_beat = hold_start_beat + call['at_beat']
                    t = call_beat * beat_sec
                    timeline.append({
                        'time': t,
                        'type': 'voice',
                        'content': call['text']
                    })

                current_beat += section['hold_beats']

            else:
                # Rep-based exercise with phases
                reps = section['reps']
                phases = section['phases']
                form_cues = {c['at_rep']: c['text'] for c in section.get('form_cues', [])}

                for rep in range(1, reps + 1):
                    for phase in phases:
                        # Skip silent hold phases (rest at top)
                        if phase.get('tone_freq', 0) == 0 and not phase.get('voice_cue'):
                            current_beat += phase['beats']
                            continue

                        t = current_beat * beat_sec

                        # Add tone if frequency specified
                        if phase.get('tone_freq', 0) > 0:
                            timeline.append({
                                'time': t,
                                'type': 'tone',
                                'content': phase['name']
                            })

                        # Add voice cue if specified
                        if phase.get('voice_cue'):
                            timeline.append({
                                'time': t + 0.08,
                                'type': 'voice',
                                'content': phase['voice_cue']
                            })

                        current_beat += phase['beats']

                    # Add rep count after the last phase
                    t = current_beat * beat_sec - 0.3
                    timeline.append({
                        'time': t,
                        'type': 'tick',
                        'content': 'tick'
                    })
                    timeline.append({
                        'time': t + 0.05,
                        'type': 'voice',
                        'content': str(rep)
                    })

                    # Add form cue if defined for this rep
                    if rep in form_cues:
                        timeline.append({
                            'time': t + 0.4,
                            'type': 'voice',
                            'content': form_cues[rep]
                        })

            reps_end = current_beat
            exercise_ranges.append((reps_start, reps_end))

            # Exercise outro
            outro_start = current_beat
            for elem in section['outro'].get('elements', []):
                t = (outro_start + elem['beat']) * beat_sec
                timeline.append({
                    'time': t,
                    'type': 'voice',
                    'content': elem['text']
                })
            current_beat += section['outro']['duration_beats']

    total_beats = current_beat
    total_seconds = total_beats * beat_sec

    return timeline, total_seconds, exercise_ranges

def generate_beat_with_hihats(duration_sec, output_path, exercise_ranges, bpm=132):
    """Generate techno beat with hi-hats during exercises"""
    print(f"Generating {duration_sec:.1f}s beat track at {bpm} BPM...")

    beat_sec = 60 / bpm

    # Create kick (deeper, punchier)
    subprocess.run([
        "sox", "-n", "-r", "44100", "kick.wav",
        "synth", "0.12", "sine", "50",
        "fade", "l", "0", "0.12", "0.08",
        "vol", "0.8"
    ], check=True)

    # Create hi-hat
    subprocess.run([
        "sox", "-n", "-r", "44100", "hihat.wav",
        "synth", "0.06", "noise",
        "fade", "l", "0", "0.06", "0.04",
        "highpass", "8000",
        "vol", "0.4"
    ], check=True)

    # Create gap
    gap_duration = beat_sec - 0.12
    subprocess.run([
        "sox", "-n", "-r", "44100", "gap.wav",
        "trim", "0", str(gap_duration)
    ], check=True)

    # Create half-beat gap for hi-hat placement
    half_gap = (beat_sec / 2) - 0.06
    subprocess.run([
        "sox", "-n", "-r", "44100", "half_gap.wav",
        "trim", "0", str(half_gap)
    ], check=True)

    # Basic kick pattern (one beat)
    subprocess.run([
        "sox", "kick.wav", "gap.wav", "kick_beat.wav"
    ], check=True)

    # Kick + hihat pattern (one beat with offbeat hihat)
    # Structure: kick -> half_gap -> hihat -> rest
    rest_after_hihat = beat_sec - 0.12 - half_gap - 0.06
    subprocess.run([
        "sox", "-n", "-r", "44100", "rest_end.wav",
        "trim", "0", str(max(0.01, rest_after_hihat))
    ], check=True)

    subprocess.run([
        "sox", "kick.wav", "half_gap.wav", "hihat.wav", "rest_end.wav", "kick_hihat_beat.wav"
    ], check=True)

    # Build 8-beat patterns
    subprocess.run([
        "sox"] + ["kick_beat.wav"] * 8 + ["pattern_kick_8.wav"
    ], check=True)

    subprocess.run([
        "sox"] + ["kick_hihat_beat.wav"] * 8 + ["pattern_hihat_8.wav"
    ], check=True)

    # Build 64-beat patterns
    subprocess.run([
        "sox"] + ["pattern_kick_8.wav"] * 8 + ["pattern_kick_64.wav"
    ], check=True)

    subprocess.run([
        "sox"] + ["pattern_hihat_8.wav"] * 8 + ["pattern_hihat_64.wav"
    ], check=True)

    # Now build the full track, alternating patterns based on exercise ranges
    total_beats = int(duration_sec / beat_sec) + 1

    # Generate beat-by-beat decision
    segments = []
    current_pattern_start = 0
    current_is_exercise = False

    def in_exercise(beat):
        for start, end in exercise_ranges:
            if start <= beat < end:
                return True
        return False

    for beat in range(total_beats + 1):
        is_ex = in_exercise(beat)
        if is_ex != current_is_exercise or beat == total_beats:
            # Pattern change
            segment_beats = beat - current_pattern_start
            if segment_beats > 0:
                segments.append((current_pattern_start, segment_beats, current_is_exercise))
            current_pattern_start = beat
            current_is_exercise = is_ex

    print(f"  Building {len(segments)} segments...")

    # Build each segment
    segment_files = []
    for i, (start_beat, num_beats, is_exercise) in enumerate(segments):
        pattern_64 = "pattern_hihat_64.wav" if is_exercise else "pattern_kick_64.wav"
        pattern_8 = "pattern_hihat_8.wav" if is_exercise else "pattern_kick_8.wav"
        pattern_1 = "kick_hihat_beat.wav" if is_exercise else "kick_beat.wav"

        # Build this segment
        seg_file = f"segment_{i}.wav"

        # Use appropriate pattern sizes
        patterns_to_use = []
        remaining = num_beats

        while remaining >= 64:
            patterns_to_use.append(pattern_64)
            remaining -= 64
        while remaining >= 8:
            patterns_to_use.append(pattern_8)
            remaining -= 8
        while remaining >= 1:
            patterns_to_use.append(pattern_1)
            remaining -= 1

        if patterns_to_use:
            subprocess.run(["sox"] + patterns_to_use + [seg_file], check=True)
            segment_files.append(seg_file)

    # Concatenate all segments
    if segment_files:
        subprocess.run(["sox"] + segment_files + ["beat_full.wav"], check=True)
    else:
        # Fallback: just use kick pattern
        patterns_needed = (total_beats // 64) + 2
        subprocess.run(["sox"] + ["pattern_kick_64.wav"] * patterns_needed + ["beat_full.wav"], check=True)

    # Trim to exact duration
    subprocess.run([
        "sox", "beat_full.wav", output_path, "trim", "0", str(duration_sec)
    ], check=True)

    # Cleanup
    cleanup_files = [
        "kick.wav", "hihat.wav", "gap.wav", "half_gap.wav", "rest_end.wav",
        "kick_beat.wav", "kick_hihat_beat.wav",
        "pattern_kick_8.wav", "pattern_hihat_8.wav",
        "pattern_kick_64.wav", "pattern_hihat_64.wav",
        "beat_full.wav"
    ] + segment_files

    for f in cleanup_files:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Beat track: {output_path}")

def render_timeline(timeline, total_duration, beat_volume, tone_volume):
    """Render timeline to audio files for mixing"""
    voice_clips = []
    tone_clips = []

    for i, entry in enumerate(timeline):
        t = entry['time']
        entry_type = entry['type']
        content = entry['content']

        if entry_type == 'voice':
            clip_path = f"temp_voice_{i}.aiff"
            generate_voice_clip(content, clip_path, rate=155)

            wav_path = f"temp_voice_{i}.wav"
            subprocess.run([
                "ffmpeg", "-y", "-i", clip_path, "-ar", "44100", "-ac", "2", wav_path
            ], capture_output=True)
            os.remove(clip_path)

            voice_clips.append((t, wav_path))

        elif entry_type == 'tone':
            tone_file = f"{CLIPS_DIR}/tone_{content}.wav"
            if os.path.exists(tone_file):
                tone_clips.append((t, tone_file))

        elif entry_type == 'tick':
            tick_file = f"{CLIPS_DIR}/tick.wav"
            if os.path.exists(tick_file):
                tone_clips.append((t, tick_file))

    return voice_clips, tone_clips

def mix_all_layers(beat_path, voice_clips, tone_clips, output_path, total_duration, beat_volume, tone_volume):
    """Mix beat, tones, and voice into final output"""
    print(f"Mixing {len(voice_clips)} voice clips and {len(tone_clips)} tone clips...")

    inputs = ["-i", beat_path]
    filter_parts = []

    filter_parts.append(f"[0:a]volume={beat_volume}[beat]")

    input_idx = 1
    delayed_labels = []

    for t, wav_path in tone_clips:
        inputs.extend(["-i", wav_path])
        delay_ms = int(t * 1000)
        label = f"t{input_idx}"
        filter_parts.append(f"[{input_idx}:a]adelay={delay_ms}|{delay_ms},volume={tone_volume}[{label}]")
        delayed_labels.append(f"[{label}]")
        input_idx += 1

    for t, wav_path in voice_clips:
        inputs.extend(["-i", wav_path])
        delay_ms = int(t * 1000)
        label = f"v{input_idx}"
        filter_parts.append(f"[{input_idx}:a]adelay={delay_ms}|{delay_ms},volume=1.2[{label}]")
        delayed_labels.append(f"[{label}]")
        input_idx += 1

    all_inputs = "[beat]" + "".join(delayed_labels)
    total_inputs = 1 + len(delayed_labels)
    filter_parts.append(f"{all_inputs}amix=inputs={total_inputs}:duration=first:dropout_transition=0[out]")

    filter_complex = ";".join(filter_parts)

    cmd = [
        "ffmpeg", "-y", *inputs,
        "-filter_complex", filter_complex,
        "-map", "[out]",
        "-t", str(total_duration),
        "-ar", "44100",
        output_path
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"FFmpeg error: {result.stderr[:500]}")
        raise Exception("FFmpeg mixing failed")

    print(f"  Mixed: {output_path}")

def main():
    config_file = "workout.json"
    with open(config_file, "r") as f:
        config = json.load(f)

    bpm = config['bpm']
    beat_volume = config['audio_settings']['beat_volume']
    tone_volume = config['audio_settings']['tone_volume']

    print(f"Generating workout: {config['name']}")
    print(f"BPM: {bpm}, Beat volume: {beat_volume}, Tone volume: {tone_volume}")
    print("=" * 60)

    print("\nGenerating clips...")
    generate_tones()
    generate_number_clips()
    generate_phase_clips()

    print("\nBuilding timeline...")
    timeline, total_duration, exercise_ranges = build_timeline(config)

    print(f"\nExercise ranges (in beats): {exercise_ranges}")
    print(f"Timeline: {len(timeline)} entries, {total_duration:.1f}s total")

    for entry in timeline[:25]:
        print(f"  {entry['time']:6.2f}s: [{entry['type']:5}] {entry['content']}")
    if len(timeline) > 25:
        print(f"  ... and {len(timeline) - 25} more entries")

    print("\n" + "=" * 60)
    generate_beat_with_hihats(total_duration, "beat_track.wav", exercise_ranges, bpm)

    print("\n" + "=" * 60)
    print("Rendering timeline...")
    voice_clips, tone_clips = render_timeline(timeline, total_duration, beat_volume, tone_volume)

    print("\n" + "=" * 60)
    mix_all_layers("beat_track.wav", voice_clips, tone_clips, "mixed_raw.wav",
                   total_duration, beat_volume, tone_volume)

    print("\nFinal processing...")
    subprocess.run([
        "ffmpeg", "-y", "-i", "mixed_raw.wav",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-codec:a", "libmp3lame", "-b:a", "192k",
        "output.mp3"
    ], capture_output=True)

    print("\nCleaning up...")
    for f in ["beat_track.wav", "mixed_raw.wav"]:
        if os.path.exists(f):
            os.remove(f)
    for _, wav_path in voice_clips:
        if os.path.exists(wav_path):
            os.remove(wav_path)

    print("\n" + "=" * 60)
    print(f"SUCCESS! Output: output.mp3")
    print(f"Duration: {total_duration:.1f}s ({total_duration/60:.1f} min)")
    print("\nPlay with: afplay output.mp3")

if __name__ == "__main__":
    main()
