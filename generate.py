#!/usr/bin/env python3
"""
Workout Audio Generator v5
- Beat-synced timing (132 BPM)
- Tone cues for phase changes
- Hold at top of movement
- Hi-hat layer during exercises for energy
- Better intros with 3-2-1 countdown
- Progressive industrial intensity that builds across exercises
"""

import json
import subprocess
import os
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

from industrial import (
    get_intensity_level,
    select_elements_for_intensity,
    generate_industrial_layer,
    generate_bass_drone,
    generate_filter_sweep
)

CLIPS_DIR = "clips"

# ElevenLabs API credentials
ELEVENLABS_API_KEY = os.environ.get('ELEVENLABS_API_KEY', 'sk_9399f9cef850c3713607d6fc7a1b5d30114011f1407ee146')
ELEVENLABS_VOICE_ID = "84yuFV7fIwwRDBkdW7At"

def generate_voice_clip_elevenlabs(text, output_path):
    """Generate voice clip using ElevenLabs API"""
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"

    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json"
    }

    data = json.dumps({
        "text": text,
        "model_id": "eleven_multilingual_v2"
    }).encode('utf-8')

    req = urllib.request.Request(url, data=data, headers=headers, method='POST')

    try:
        with urllib.request.urlopen(req) as response:
            audio_content = response.read()

            # Save as mp3, then convert to wav for consistency
            mp3_path = output_path.replace('.wav', '.mp3').replace('.aiff', '.mp3')
            with open(mp3_path, 'wb') as f:
                f.write(audio_content)

            # Convert to wav for mixing pipeline
            subprocess.run([
                "ffmpeg", "-y", "-i", mp3_path,
                "-ar", "44100", "-ac", "2", output_path
            ], capture_output=True)
            os.remove(mp3_path)
    except urllib.error.HTTPError as e:
        raise Exception(f"ElevenLabs API error: {e.code} - {e.read().decode()}")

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
    """Build complete timeline from config, tracking exercise sections.

    Returns:
        tuple: (timeline, total_seconds, exercise_ranges, coach_intro_duration_sec)
            - coach_intro_duration_sec: Duration of voice-only intro before beat (0 if none)
    """
    bpm = config['bpm']
    beat_sec = 60 / bpm

    timeline = []
    exercise_ranges = []  # List of (index, start_beat, end_beat) for exercises
    exercise_index = 0
    current_beat = 0
    coach_intro_duration_sec = 0  # Track coach intro for beat delay

    for section in config['sections']:
        section_start_beat = current_beat

        # Handle coach_intro section (voice-only, before beat drops)
        if section['type'] == 'coach_intro':
            duration_sec = section.get('duration_sec', 5)
            coach_intro_duration_sec = duration_sec
            # Add the coach intro voice clip at time 0 (before beat)
            timeline.append({
                'time': 0,
                'type': 'voice',
                'content': section.get('text', 'Let\'s GO.'),
                'pre_beat': True  # Mark as pre-beat audio
            })
            # Don't advance current_beat - coach intro is outside beat timeline
            continue

        if section['type'] in ['intro', 'cooldown', 'rest']:
            for elem in section.get('elements', []):
                t = (section_start_beat + elem['beat']) * beat_sec + coach_intro_duration_sec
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
                t = (section_start_beat + elem['beat']) * beat_sec + coach_intro_duration_sec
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
                t = current_beat * beat_sec + coach_intro_duration_sec
                timeline.append({
                    'time': t,
                    'type': 'tone',
                    'content': 'hold'
                })

                # Add time calls
                for call in section.get('time_calls', []):
                    call_beat = hold_start_beat + call['at_beat']
                    t = call_beat * beat_sec + coach_intro_duration_sec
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

                        t = current_beat * beat_sec + coach_intro_duration_sec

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
                    t = current_beat * beat_sec - 0.3 + coach_intro_duration_sec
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
            exercise_ranges.append((exercise_index, reps_start, reps_end))
            exercise_index += 1

            # Exercise outro
            outro_start = current_beat
            for elem in section['outro'].get('elements', []):
                t = (outro_start + elem['beat']) * beat_sec + coach_intro_duration_sec
                timeline.append({
                    'time': t,
                    'type': 'voice',
                    'content': elem['text']
                })
            current_beat += section['outro']['duration_beats']

    total_beats = current_beat
    total_seconds = total_beats * beat_sec + coach_intro_duration_sec

    # Add intensity moments if present (injected at percentage through workout)
    intensity_moments = config.get('intensity_moments', [])
    if intensity_moments:
        workout_duration_without_intro = total_beats * beat_sec
        for moment in intensity_moments:
            percent = moment.get('at_percent', 0)
            text = moment.get('text', '')
            if text and 0 < percent < 100:
                # Calculate time based on percentage through the beat portion
                t = (percent / 100) * workout_duration_without_intro + coach_intro_duration_sec
                timeline.append({
                    'time': t,
                    'type': 'voice',
                    'content': text
                })

    return timeline, total_seconds, exercise_ranges, coach_intro_duration_sec

def generate_beat_with_hihats(duration_sec, output_path, exercise_ranges, bpm=132, intro_delay_sec=0):
    """Generate techno beat with hi-hats during exercises.

    Args:
        duration_sec: Total duration of beat track
        output_path: Output file path
        exercise_ranges: List of (index, start_beat, end_beat) for hi-hat sections
        bpm: Beats per minute
        intro_delay_sec: Seconds of silence to prepend (for coach intro)
    """
    # Adjust duration to not include intro delay (beat itself is shorter)
    beat_duration = duration_sec - intro_delay_sec
    print(f"Generating {beat_duration:.1f}s beat track at {bpm} BPM (with {intro_delay_sec}s intro delay)...")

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
    total_beats = int(beat_duration / beat_sec) + 1

    # Generate beat-by-beat decision
    segments = []
    current_pattern_start = 0
    current_is_exercise = False

    def in_exercise(beat):
        for idx, start, end in exercise_ranges:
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

    # Trim beat to exact duration (before intro)
    subprocess.run([
        "sox", "beat_full.wav", "beat_trimmed.wav", "trim", "0", str(beat_duration)
    ], check=True)

    # Prepend silence for coach intro if needed
    if intro_delay_sec > 0:
        # Use sox pad to prepend silence (avoids channel mismatch issues)
        subprocess.run([
            "sox", "beat_trimmed.wav", output_path, "pad", str(intro_delay_sec), "0"
        ], check=True)
    else:
        os.rename("beat_trimmed.wav", output_path)

    # Cleanup
    cleanup_files = [
        "kick.wav", "hihat.wav", "gap.wav", "half_gap.wav", "rest_end.wav",
        "kick_beat.wav", "kick_hihat_beat.wav",
        "pattern_kick_8.wav", "pattern_hihat_8.wav",
        "pattern_kick_64.wav", "pattern_hihat_64.wav",
        "beat_full.wav", "beat_trimmed.wav"
    ] + segment_files

    for f in cleanup_files:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Beat track: {output_path}")

def render_timeline(timeline, total_duration, beat_volume, tone_volume, voice_provider="elevenlabs"):
    """Render timeline to audio files for mixing.

    Returns:
        tuple: (voice_clips, tone_clips, pre_beat_voice_clips)
            - pre_beat_voice_clips: Voice clips to play before beat (coach intro)
    """
    voice_clips = []
    tone_clips = []
    pre_beat_voice_clips = []

    # Separate voice entries for parallel processing (excluding pre_beat)
    voice_entries = [(i, entry) for i, entry in enumerate(timeline)
                     if entry['type'] == 'voice' and not entry.get('pre_beat', False)]
    pre_beat_entries = [(i, entry) for i, entry in enumerate(timeline)
                        if entry['type'] == 'voice' and entry.get('pre_beat', False)]

    def generate_single_voice(args):
        i, entry = args
        wav_path = f"temp_voice_{i}.wav"
        content = entry['content']
        if voice_provider == "elevenlabs":
            try:
                generate_voice_clip_elevenlabs(content, wav_path)
            except Exception as e:
                print(f"  ElevenLabs error for '{content}': {e}, falling back to Samantha")
                clip_path = f"temp_voice_{i}.aiff"
                generate_voice_clip(content, clip_path, rate=155)
                subprocess.run(["ffmpeg", "-y", "-i", clip_path, "-ar", "44100", "-ac", "2", wav_path], capture_output=True)
                os.remove(clip_path)
        else:
            clip_path = f"temp_voice_{i}.aiff"
            generate_voice_clip(content, clip_path, rate=155)
            subprocess.run(["ffmpeg", "-y", "-i", clip_path, "-ar", "44100", "-ac", "2", wav_path], capture_output=True)
            os.remove(clip_path)
        return (entry['time'], wav_path)

    # Generate regular voice clips in parallel
    print(f"  Generating {len(voice_entries)} voice clips in parallel...")
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(generate_single_voice, args): args for args in voice_entries}
        for future in as_completed(futures):
            try:
                voice_clips.append(future.result())
            except Exception as e:
                print(f"  Voice generation failed: {e}")

    # Sort by time (parallel execution scrambles order)
    voice_clips.sort(key=lambda x: x[0])

    # Generate pre-beat voice clips (coach intro)
    if pre_beat_entries:
        print(f"  Generating {len(pre_beat_entries)} pre-beat voice clips...")
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(generate_single_voice, args): args for args in pre_beat_entries}
            for future in as_completed(futures):
                try:
                    pre_beat_voice_clips.append(future.result())
                except Exception as e:
                    print(f"  Pre-beat voice generation failed: {e}")
        pre_beat_voice_clips.sort(key=lambda x: x[0])

    # Process tone/tick entries (quick, no need for parallel)
    for i, entry in enumerate(timeline):
        if entry['type'] == 'tone':
            tone_file = f"{CLIPS_DIR}/tone_{entry['content']}.wav"
            if os.path.exists(tone_file):
                tone_clips.append((entry['time'], tone_file))
        elif entry['type'] == 'tick':
            tick_file = f"{CLIPS_DIR}/tick.wav"
            if os.path.exists(tick_file):
                tone_clips.append((entry['time'], tick_file))

    return voice_clips, tone_clips, pre_beat_voice_clips

def generate_industrial_layers(exercise_ranges, total_duration, bpm, industrial_volume=0.4, seed=None):
    """
    Generate industrial audio for each exercise with progressive intensity.

    Args:
        exercise_ranges: List of (index, start_beat, end_beat) tuples
        total_duration: Total workout duration in seconds
        bpm: Beats per minute
        industrial_volume: Overall volume for industrial elements
        seed: Random seed for element selection (for reproducibility)

    Returns:
        List of (start_time_sec, wav_path) tuples
    """
    if not exercise_ranges:
        return []

    beat_sec = 60 / bpm
    num_exercises = len(exercise_ranges)
    industrial_clips = []

    print(f"\nGenerating progressive industrial layers for {num_exercises} exercises...")

    for idx, start_beat, end_beat in exercise_ranges:
        # Calculate intensity based on progress
        progress = (idx + 1) / num_exercises
        intensity = get_intensity_level(progress)

        # Select elements for this intensity (use exercise index as part of seed for variation)
        element_seed = seed + idx if seed is not None else None
        elements = select_elements_for_intensity(intensity, seed=element_seed)

        duration = (end_beat - start_beat) * beat_sec
        start_time = start_beat * beat_sec
        output_path = f"industrial_ex_{idx}.wav"

        print(f"  Exercise {idx + 1}/{num_exercises}: intensity={intensity}, elements={elements}")

        generate_industrial_layer(elements, duration, bpm, output_path)

        industrial_clips.append((start_time, output_path))

    return industrial_clips


def generate_atmosphere_layer(total_duration, bpm, volume=0.25):
    """Generate continuous bass drone atmosphere for entire workout.

    Args:
        total_duration: Total workout duration in seconds
        bpm: Beats per minute
        volume: Volume level for the atmosphere layer

    Returns:
        Path to generated atmosphere file
    """
    output_path = "atmosphere_layer.wav"
    print(f"  Generating {total_duration:.1f}s bass drone atmosphere...")
    generate_bass_drone(total_duration, bpm, output_path, volume)
    return output_path


def generate_transition_sweeps(exercise_ranges, bpm, volume=0.3):
    """Generate filter sweeps at exercise start/end transitions.

    Args:
        exercise_ranges: List of (index, start_beat, end_beat) tuples
        bpm: Beats per minute
        volume: Volume level for sweeps

    Returns:
        List of (start_time_sec, wav_path) tuples
    """
    beat_sec = 60 / bpm
    sweep_clips = []

    print(f"  Generating transition sweeps for {len(exercise_ranges)} exercises...")

    for idx, start_beat, end_beat in exercise_ranges:
        # Sweep UP at exercise start (2 seconds)
        start_time = start_beat * beat_sec
        up_path = f"sweep_up_{idx}.wav"
        generate_filter_sweep(2.0, bpm, up_path, 'up', volume)
        sweep_clips.append((start_time, up_path))

        # Sweep DOWN at exercise end (1.5 seconds, slightly quieter)
        end_time = (end_beat * beat_sec) - 1.5
        if end_time > start_time:  # Ensure we don't place before start
            down_path = f"sweep_down_{idx}.wav"
            generate_filter_sweep(1.5, bpm, down_path, 'down', volume * 0.7)
            sweep_clips.append((end_time, down_path))

    return sweep_clips


def mix_all_layers(beat_path, voice_clips, tone_clips, output_path, total_duration,
                   beat_volume, tone_volume, industrial_clips=None, industrial_volume=0.4,
                   atmosphere_path=None, atmosphere_volume=0.25,
                   sweep_clips=None, sweep_volume=0.3,
                   pre_beat_voice_clips=None):
    """Mix beat, tones, voice, industrial, atmosphere, and sweep layers into final output.

    Args:
        pre_beat_voice_clips: Voice clips to play during intro silence (before beat)
    """
    industrial_count = len(industrial_clips) if industrial_clips else 0
    sweep_count = len(sweep_clips) if sweep_clips else 0
    pre_beat_count = len(pre_beat_voice_clips) if pre_beat_voice_clips else 0
    atm_str = "atmosphere, " if atmosphere_path else ""
    print(f"Mixing {len(voice_clips)} voice clips, {len(tone_clips)} tone clips, {industrial_count} industrial layers, {atm_str}{sweep_count} sweeps, {pre_beat_count} pre-beat voice clips...")

    inputs = ["-i", beat_path]
    filter_parts = []

    filter_parts.append(f"[0:a]volume={beat_volume}[beat]")

    input_idx = 1
    delayed_labels = []

    # Add atmosphere layer (continuous, no delay - plays from start)
    if atmosphere_path:
        inputs.extend(["-i", atmosphere_path])
        label = f"atm{input_idx}"
        filter_parts.append(f"[{input_idx}:a]volume={atmosphere_volume}[{label}]")
        delayed_labels.append(f"[{label}]")
        input_idx += 1

    # Add industrial layers (with delay to match exercise start times)
    if industrial_clips:
        for t, wav_path in industrial_clips:
            inputs.extend(["-i", wav_path])
            delay_ms = int(t * 1000)
            label = f"ind{input_idx}"
            filter_parts.append(f"[{input_idx}:a]adelay={delay_ms}|{delay_ms},volume={industrial_volume}[{label}]")
            delayed_labels.append(f"[{label}]")
            input_idx += 1

    # Add transition sweep clips (with delay)
    if sweep_clips:
        for t, wav_path in sweep_clips:
            inputs.extend(["-i", wav_path])
            delay_ms = int(t * 1000)
            label = f"sw{input_idx}"
            filter_parts.append(f"[{input_idx}:a]adelay={delay_ms}|{delay_ms},volume={sweep_volume}[{label}]")
            delayed_labels.append(f"[{label}]")
            input_idx += 1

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

    # Add pre-beat voice clips (coach intro - plays during silence before beat)
    if pre_beat_voice_clips:
        for t, wav_path in pre_beat_voice_clips:
            inputs.extend(["-i", wav_path])
            delay_ms = int(t * 1000)  # Usually 0 for coach intro
            label = f"pb{input_idx}"
            # Higher volume for coach intro to stand out in silence
            filter_parts.append(f"[{input_idx}:a]adelay={delay_ms}|{delay_ms},volume=1.4[{label}]")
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

    # Industrial mode settings (with defaults)
    audio_settings = config.get('audio_settings', {})
    industrial_mode = audio_settings.get('industrial_mode', True)
    industrial_volume = audio_settings.get('industrial_volume', 0.4)
    voice_provider = audio_settings.get('voice_provider', 'elevenlabs')  # Default to ElevenLabs

    # Cyberpunk synth settings (with defaults)
    atmosphere_mode = audio_settings.get('atmosphere_mode', True)
    atmosphere_volume = audio_settings.get('atmosphere_volume', 0.25)
    sweep_transitions = audio_settings.get('sweep_transitions', True)
    sweep_volume = audio_settings.get('sweep_volume', 0.3)

    print(f"Generating workout: {config['name']}")
    print(f"BPM: {bpm}, Beat volume: {beat_volume}, Tone volume: {tone_volume}")
    print(f"Voice provider: {voice_provider}")
    print(f"Industrial mode: {'ON' if industrial_mode else 'OFF'}, Volume: {industrial_volume}")
    print(f"Atmosphere mode: {'ON' if atmosphere_mode else 'OFF'}, Volume: {atmosphere_volume}")
    print(f"Sweep transitions: {'ON' if sweep_transitions else 'OFF'}, Volume: {sweep_volume}")
    print("=" * 60)

    print("\nGenerating clips...")
    generate_tones()
    generate_number_clips()
    generate_phase_clips()

    print("\nBuilding timeline...")
    timeline, total_duration, exercise_ranges, coach_intro_duration = build_timeline(config)

    print(f"\nCoach intro duration: {coach_intro_duration}s")
    print(f"Exercise ranges (idx, start, end beats): {exercise_ranges}")
    print(f"Timeline: {len(timeline)} entries, {total_duration:.1f}s total")

    for entry in timeline[:25]:
        print(f"  {entry['time']:6.2f}s: [{entry['type']:5}] {entry['content']}")
    if len(timeline) > 25:
        print(f"  ... and {len(timeline) - 25} more entries")

    print("\n" + "=" * 60)
    generate_beat_with_hihats(total_duration, "beat_track.wav", exercise_ranges, bpm, coach_intro_duration)

    # Generate industrial layers if enabled
    industrial_clips = []
    if industrial_mode and exercise_ranges:
        print("\n" + "=" * 60)
        # Use current time as seed for randomization between workout generations
        import time
        seed = int(time.time()) % 10000
        industrial_clips = generate_industrial_layers(
            exercise_ranges, total_duration, bpm,
            industrial_volume=industrial_volume, seed=seed
        )

    # Generate atmosphere layer (continuous bass drone)
    atmosphere_path = None
    if atmosphere_mode:
        print("\n" + "=" * 60)
        print("Generating atmosphere layer...")
        atmosphere_path = generate_atmosphere_layer(
            total_duration, bpm,
            volume=atmosphere_volume
        )

    # Generate transition sweeps at exercise boundaries
    sweep_clips = []
    if sweep_transitions and exercise_ranges:
        print("\n" + "=" * 60)
        print("Generating transition sweeps...")
        sweep_clips = generate_transition_sweeps(
            exercise_ranges, bpm,
            volume=sweep_volume
        )

    print("\n" + "=" * 60)
    print("Rendering timeline...")
    voice_clips, tone_clips, pre_beat_voice_clips = render_timeline(timeline, total_duration, beat_volume, tone_volume, voice_provider)

    print("\n" + "=" * 60)
    mix_all_layers("beat_track.wav", voice_clips, tone_clips, "mixed_raw.wav",
                   total_duration, beat_volume, tone_volume,
                   industrial_clips=industrial_clips, industrial_volume=industrial_volume,
                   atmosphere_path=atmosphere_path, atmosphere_volume=atmosphere_volume,
                   sweep_clips=sweep_clips, sweep_volume=sweep_volume,
                   pre_beat_voice_clips=pre_beat_voice_clips)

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
    # Clean up pre-beat voice clips
    for _, wav_path in pre_beat_voice_clips:
        if os.path.exists(wav_path):
            os.remove(wav_path)
    # Clean up industrial clips
    for _, wav_path in industrial_clips:
        if os.path.exists(wav_path):
            os.remove(wav_path)
    # Clean up atmosphere layer
    if atmosphere_path and os.path.exists(atmosphere_path):
        os.remove(atmosphere_path)
    # Clean up sweep clips
    for _, wav_path in sweep_clips:
        if os.path.exists(wav_path):
            os.remove(wav_path)

    print("\n" + "=" * 60)
    print(f"SUCCESS! Output: output.mp3")
    print(f"Duration: {total_duration:.1f}s ({total_duration/60:.1f} min)")
    if coach_intro_duration > 0:
        print(f"Coach Mode: {coach_intro_duration}s voice-only intro before beat")
    if industrial_mode:
        print(f"Industrial intensity: Progressive across {len(exercise_ranges)} exercises")
    if atmosphere_mode:
        print(f"Atmosphere: Continuous bass drone throughout")
    if sweep_transitions:
        print(f"Transitions: Filter sweeps at {len(exercise_ranges)} exercise boundaries")
    print("\nPlay with: afplay output.mp3")

if __name__ == "__main__":
    main()
