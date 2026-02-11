#!/usr/bin/env python3
"""
Industrial Techno Demo Generator
Creates 12 demo tracks showcasing different industrial/cyberpunk sounds
layered over the existing workout beat.
"""

import numpy as np
import subprocess
import os
from pedalboard import Pedalboard, Reverb, Distortion, Compressor, HighpassFilter, LowpassFilter, Phaser, Chorus
from pedalboard.io import AudioFile

SAMPLE_RATE = 44100
BPM = 132
BEAT_SEC = 60 / BPM
DEMO_DURATION = 20  # seconds
DEMOS_DIR = "demos"

def ensure_dirs():
    """Ensure output directories exist"""
    os.makedirs(DEMOS_DIR, exist_ok=True)


def generate_base_beat(duration_sec, output_path):
    """Generate a basic techno beat (kick only, no voice) for demo foundation"""
    print(f"Generating {duration_sec}s base beat...")

    # Create kick
    subprocess.run([
        "sox", "-n", "-r", "44100", "demo_kick.wav",
        "synth", "0.12", "sine", "50",
        "fade", "l", "0", "0.12", "0.08",
        "vol", "0.8"
    ], check=True, capture_output=True)

    # Create gap
    gap_duration = BEAT_SEC - 0.12
    subprocess.run([
        "sox", "-n", "-r", "44100", "demo_gap.wav",
        "trim", "0", str(gap_duration)
    ], check=True, capture_output=True)

    # Create one beat
    subprocess.run([
        "sox", "demo_kick.wav", "demo_gap.wav", "demo_beat_1.wav"
    ], check=True, capture_output=True)

    # Create 8 beats
    subprocess.run([
        "sox"] + ["demo_beat_1.wav"] * 8 + ["demo_beat_8.wav"
    ], check=True, capture_output=True)

    # Create enough beats for duration
    beats_needed = int(duration_sec / BEAT_SEC) + 1
    patterns_needed = (beats_needed // 8) + 2
    subprocess.run([
        "sox"] + ["demo_beat_8.wav"] * patterns_needed + ["demo_beat_long.wav"
    ], check=True, capture_output=True)

    # Trim to exact duration
    subprocess.run([
        "sox", "demo_beat_long.wav", output_path, "trim", "0", str(duration_sec)
    ], check=True, capture_output=True)

    # Cleanup
    for f in ["demo_kick.wav", "demo_gap.wav", "demo_beat_1.wav", "demo_beat_8.wav", "demo_beat_long.wav"]:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output_path}")


def save_audio(samples, path, sr=SAMPLE_RATE):
    """Save numpy array as wav file"""
    # Normalize to prevent clipping
    if np.max(np.abs(samples)) > 0:
        samples = samples / np.max(np.abs(samples)) * 0.9
    samples = samples.astype(np.float32)

    # Ensure stereo (pedalboard expects 2D array with shape (channels, samples))
    if len(samples.shape) == 1:
        samples = np.array([samples, samples])

    with AudioFile(path, 'w', sr, num_channels=2) as f:
        f.write(samples)


def apply_pedalboard(input_path, output_path, board):
    """Apply pedalboard effects to audio file"""
    with AudioFile(input_path) as f:
        audio = f.read(f.frames)
        sr = f.samplerate

    effected = board(audio, sr)

    with AudioFile(output_path, 'w', sr, num_channels=effected.shape[0]) as f:
        f.write(effected)


def mix_with_beat(beat_path, element_path, output_path, element_volume=0.6, beat_volume=0.45):
    """Mix industrial element with beat track"""
    subprocess.run([
        "ffmpeg", "-y",
        "-i", beat_path,
        "-i", element_path,
        "-filter_complex", f"[0:a]volume={beat_volume}[beat];[1:a]volume={element_volume}[elem];[beat][elem]amix=inputs=2:duration=first[out]",
        "-map", "[out]",
        "-ar", "44100",
        "-codec:a", "libmp3lame", "-b:a", "192k",
        output_path
    ], check=True, capture_output=True)


# ============================================================
# Individual Demo Generators
# ============================================================

def demo_01_gabber_assault():
    """Heavy distorted kicks replacing standard kick"""
    print("\n[01] Gabber Assault - Heavy distorted kicks")

    output = f"{DEMOS_DIR}/01_gabber_assault.mp3"

    # Generate gabber kick pattern with sox
    subprocess.run([
        "sox", "-n", "-r", "44100", "gabber_kick.wav",
        "synth", "0.18", "sine", "180:50",  # Pitch sweep from 180Hz to 50Hz
        "overdrive", "25", "0.5",
        "compand", "0.002,0.05", "-60,-40,-10,-5,0,0", "-6",
        "fade", "l", "0", "0.18", "0.08"
    ], check=True, capture_output=True)

    # Create gap for beat timing
    gap_duration = BEAT_SEC - 0.18
    subprocess.run([
        "sox", "-n", "-r", "44100", "gabber_gap.wav",
        "trim", "0", str(gap_duration)
    ], check=True, capture_output=True)

    # Build pattern
    subprocess.run([
        "sox", "gabber_kick.wav", "gabber_gap.wav", "gabber_beat_1.wav"
    ], check=True, capture_output=True)

    subprocess.run([
        "sox"] + ["gabber_beat_1.wav"] * 8 + ["gabber_beat_8.wav"
    ], check=True, capture_output=True)

    beats_needed = int(DEMO_DURATION / BEAT_SEC) + 1
    patterns_needed = (beats_needed // 8) + 2
    subprocess.run([
        "sox"] + ["gabber_beat_8.wav"] * patterns_needed + ["gabber_long.wav"
    ], check=True, capture_output=True)

    subprocess.run([
        "sox", "gabber_long.wav", "gabber_final.wav", "trim", "0", str(DEMO_DURATION)
    ], check=True, capture_output=True)

    # Convert to mp3
    subprocess.run([
        "ffmpeg", "-y", "-i", "gabber_final.wav",
        "-codec:a", "libmp3lame", "-b:a", "192k", output
    ], check=True, capture_output=True)

    # Cleanup
    for f in ["gabber_kick.wav", "gabber_gap.wav", "gabber_beat_1.wav", "gabber_beat_8.wav", "gabber_long.wav", "gabber_final.wav"]:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output}")
    return output


def demo_02_acid_crawl():
    """303-style squelchy bass line with FM synthesis"""
    print("\n[02] Acid Crawl - 303-style squelchy bass")

    output = f"{DEMOS_DIR}/02_acid_crawl.mp3"

    # Generate acid bass using FM synthesis
    duration = DEMO_DURATION
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration))

    # Create 8-bar pattern (each bar = 4 beats)
    bar_duration = BEAT_SEC * 4

    # Base frequency pattern (classic acid sequence)
    base_notes = [55, 55, 82.5, 55, 55, 73.5, 55, 110]  # A1, A1, E2, A1, A1, D2, A1, A2

    # Generate FM bass
    audio = np.zeros_like(t)
    for bar_idx in range(int(duration / bar_duration) + 1):
        for note_idx, freq in enumerate(base_notes):
            note_start = bar_idx * bar_duration + note_idx * (bar_duration / 8)
            note_end = note_start + (bar_duration / 8) * 0.8

            mask = (t >= note_start) & (t < note_end)
            local_t = t[mask] - note_start

            # FM synthesis - carrier + modulator
            mod_freq = freq * 2
            mod_index = 30 * np.exp(-local_t * 8)  # Decay the modulation

            carrier = np.sin(2 * np.pi * freq * local_t + mod_index * np.sin(2 * np.pi * mod_freq * local_t))

            # Envelope
            env = np.exp(-local_t * 4)

            audio[mask] += carrier * env

    # Save raw
    save_audio(audio, "acid_raw.wav")

    # Apply effects with pedalboard
    board = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=80),
        Distortion(drive_db=15),
        LowpassFilter(cutoff_frequency_hz=3000),
        Compressor(threshold_db=-10, ratio=4),
    ])
    apply_pedalboard("acid_raw.wav", "acid_processed.wav", board)

    # Mix with base beat
    mix_with_beat(f"{DEMOS_DIR}/base_beat.wav", "acid_processed.wav", output, element_volume=0.5)

    # Cleanup
    for f in ["acid_raw.wav", "acid_processed.wav"]:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output}")
    return output


def demo_03_industrial_grind():
    """Metallic noise texture layer"""
    print("\n[03] Industrial Grind - Metallic noise texture")

    output = f"{DEMOS_DIR}/03_industrial_grind.mp3"

    # Generate metallic noise with sox
    subprocess.run([
        "sox", "-n", "-r", "44100", "grind_raw.wav",
        "synth", str(DEMO_DURATION), "brownnoise",
        "bandpass", "800", "400",
        "overdrive", "20", "0.8",
        "reverb", "70", "50", "100",
        "vol", "0.5"
    ], check=True, capture_output=True)

    # Add rhythmic gating with tremolo synced to beat
    tremolo_freq = BPM / 60 / 2  # Half-note tremolo
    subprocess.run([
        "sox", "grind_raw.wav", "grind_gated.wav",
        "tremolo", str(tremolo_freq), "80"
    ], check=True, capture_output=True)

    # Mix with beat
    mix_with_beat(f"{DEMOS_DIR}/base_beat.wav", "grind_gated.wav", output, element_volume=0.35)

    # Cleanup
    for f in ["grind_raw.wav", "grind_gated.wav"]:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output}")
    return output


def demo_04_dark_riser():
    """Slow building tension sweep"""
    print("\n[04] Dark Riser - Slow building tension sweep")

    output = f"{DEMOS_DIR}/04_dark_riser.mp3"

    # Generate rising sweep - starts quiet, builds throughout
    # Use brown noise with rising highpass filter
    subprocess.run([
        "sox", "-n", "-r", "44100", "riser_raw.wav",
        "synth", str(DEMO_DURATION), "brownnoise",
        "vol", "0.7"
    ], check=True, capture_output=True)

    # Apply rising filter sweep (100Hz to 4000Hz over duration)
    # Create segments with increasing highpass
    segments = 10
    segment_duration = DEMO_DURATION / segments
    segment_files = []

    for i in range(segments):
        start = i * segment_duration
        freq = 100 + (4000 - 100) * (i / segments)
        seg_file = f"riser_seg_{i}.wav"
        subprocess.run([
            "sox", "riser_raw.wav", seg_file,
            "trim", str(start), str(segment_duration),
            "highpass", str(freq),
            "vol", str(0.3 + 0.7 * (i / segments))  # Volume also rises
        ], check=True, capture_output=True)
        segment_files.append(seg_file)

    # Concatenate segments
    subprocess.run(["sox"] + segment_files + ["riser_swept.wav"], check=True, capture_output=True)

    # Add phaser for movement
    subprocess.run([
        "sox", "riser_swept.wav", "riser_phased.wav",
        "phaser", "0.6", "0.6", "4", "0.7", "2", "-t"
    ], check=True, capture_output=True)

    # Mix with beat
    mix_with_beat(f"{DEMOS_DIR}/base_beat.wav", "riser_phased.wav", output, element_volume=0.5)

    # Cleanup
    for f in ["riser_raw.wav", "riser_swept.wav", "riser_phased.wav"] + segment_files:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output}")
    return output


def demo_05_cyberpunk_stab():
    """Aggressive synth stabs on offbeats"""
    print("\n[05] Cyberpunk Stab - Aggressive detuned stabs")

    output = f"{DEMOS_DIR}/05_cyberpunk_stab.mp3"

    # Generate detuned saw stab
    duration = 0.15
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration))

    # Detuned saws (chord)
    freq1, freq2, freq3 = 220, 220 * 1.01, 277  # A3 detuned + C#4

    saw1 = 2 * (t * freq1 % 1) - 1
    saw2 = 2 * (t * freq2 % 1) - 1
    saw3 = 2 * (t * freq3 % 1) - 1

    stab = (saw1 + saw2 + saw3) / 3
    env = np.exp(-t * 20)
    stab = stab * env

    save_audio(stab, "stab_raw.wav")

    # Apply heavy distortion
    board = Pedalboard([
        Distortion(drive_db=25),
        HighpassFilter(cutoff_frequency_hz=200),
        LowpassFilter(cutoff_frequency_hz=5000),
        Reverb(room_size=0.3, damping=0.7),
    ])
    apply_pedalboard("stab_raw.wav", "stab_processed.wav", board)

    # Build offbeat pattern (hits on the & of each beat)
    half_beat = BEAT_SEC / 2
    silence = np.zeros(int(SAMPLE_RATE * half_beat))

    with AudioFile("stab_processed.wav") as f:
        stab_audio = f.read(f.frames)
        sr = f.samplerate

    # Ensure stab is right length
    stab_mono = stab_audio[0] if len(stab_audio.shape) > 1 else stab_audio

    # Build full pattern
    pattern = []
    for beat in range(int(DEMO_DURATION / BEAT_SEC)):
        # Silence for first half of beat
        pattern.extend([0] * int(SAMPLE_RATE * half_beat))
        # Stab on offbeat
        pattern.extend(stab_mono[:int(SAMPLE_RATE * half_beat)])

    pattern = np.array(pattern[:int(SAMPLE_RATE * DEMO_DURATION)])
    save_audio(pattern, "stab_pattern.wav")

    # Mix with beat
    mix_with_beat(f"{DEMOS_DIR}/base_beat.wav", "stab_pattern.wav", output, element_volume=0.45)

    # Cleanup
    for f in ["stab_raw.wav", "stab_processed.wav", "stab_pattern.wav"]:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output}")
    return output


def demo_06_machine_pulse():
    """Rhythmic tremolo bass"""
    print("\n[06] Machine Pulse - Rhythmic tremolo bass")

    output = f"{DEMOS_DIR}/06_machine_pulse.mp3"

    # Generate sub bass with tremolo
    duration = DEMO_DURATION
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration))

    # Sub sine
    freq = 55  # A1
    bass = np.sin(2 * np.pi * freq * t)

    # Tremolo synced to beat (16th notes)
    tremolo_freq = BPM / 60 * 4
    tremolo = (1 + np.sin(2 * np.pi * tremolo_freq * t)) / 2
    tremolo = 0.2 + 0.8 * tremolo  # Don't go fully silent

    bass = bass * tremolo

    save_audio(bass, "pulse_raw.wav")

    # Apply compression and subtle distortion
    board = Pedalboard([
        Compressor(threshold_db=-20, ratio=6),
        Distortion(drive_db=5),
        LowpassFilter(cutoff_frequency_hz=200),
    ])
    apply_pedalboard("pulse_raw.wav", "pulse_processed.wav", board)

    # Mix with beat
    mix_with_beat(f"{DEMOS_DIR}/base_beat.wav", "pulse_processed.wav", output, element_volume=0.6)

    # Cleanup
    for f in ["pulse_raw.wav", "pulse_processed.wav"]:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output}")
    return output


def demo_07_dystopia_pad():
    """Dark ambient texture underneath"""
    print("\n[07] Dystopia Pad - Dark ambient texture")

    output = f"{DEMOS_DIR}/07_dystopia_pad.mp3"

    # Generate dark FM pad
    duration = DEMO_DURATION
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration))

    # Multiple detuned oscillators for thick pad
    freqs = [55, 55.5, 82, 82.5, 110]  # A1, slight detune, E2, slight detune, A2

    pad = np.zeros_like(t)
    for freq in freqs:
        # Slow modulation
        mod = 5 * np.sin(2 * np.pi * 0.1 * t)
        pad += np.sin(2 * np.pi * (freq + mod) * t) / len(freqs)

    # Slow attack/release envelope
    env = np.ones_like(t)
    attack_samples = int(SAMPLE_RATE * 2)
    release_samples = int(SAMPLE_RATE * 2)
    env[:attack_samples] = np.linspace(0, 1, attack_samples)
    env[-release_samples:] = np.linspace(1, 0, release_samples)

    pad = pad * env

    save_audio(pad, "pad_raw.wav")

    # Pre-distortion reverb (cyberpunk technique)
    board = Pedalboard([
        Reverb(room_size=0.9, damping=0.3, wet_level=0.6),
        Distortion(drive_db=12),
        LowpassFilter(cutoff_frequency_hz=2000),
        HighpassFilter(cutoff_frequency_hz=60),
    ])
    apply_pedalboard("pad_raw.wav", "pad_processed.wav", board)

    # Mix with beat (quieter, it's ambient)
    mix_with_beat(f"{DEMOS_DIR}/base_beat.wav", "pad_processed.wav", output, element_volume=0.35)

    # Cleanup
    for f in ["pad_raw.wav", "pad_processed.wav"]:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output}")
    return output


def demo_08_pump_grind():
    """Sidechain-style pumping effect"""
    print("\n[08] Pump & Grind - Sidechain pumping effect")

    output = f"{DEMOS_DIR}/08_pump_grind.mp3"

    # Generate noise pad
    subprocess.run([
        "sox", "-n", "-r", "44100", "pump_noise.wav",
        "synth", str(DEMO_DURATION), "pinknoise",
        "lowpass", "1500",
        "vol", "0.6"
    ], check=True, capture_output=True)

    # Load and apply pumping envelope
    with AudioFile("pump_noise.wav") as f:
        audio = f.read(f.frames)
        sr = f.samplerate

    # Ensure stereo
    if len(audio.shape) == 1:
        audio = np.array([audio, audio])
    elif audio.shape[0] == 1:
        audio = np.vstack([audio, audio])

    # Create sidechain-style envelope (ducks on each beat)
    t = np.linspace(0, DEMO_DURATION, audio.shape[1])
    beat_phase = (t * BPM / 60) % 1

    # Pump envelope - quick attack, slower release
    env = np.where(beat_phase < 0.1,
                   beat_phase / 0.1,  # Attack
                   0.3 + 0.7 * (1 - np.exp(-(beat_phase - 0.1) * 5)))  # Release

    pumped = audio * env

    with AudioFile("pump_processed.wav", 'w', sr, num_channels=2) as f:
        f.write(pumped.astype(np.float32))

    # Mix with beat
    mix_with_beat(f"{DEMOS_DIR}/base_beat.wav", "pump_processed.wav", output, element_volume=0.5)

    # Cleanup
    for f in ["pump_noise.wav", "pump_processed.wav"]:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output}")
    return output


def demo_09_glitch_percussion():
    """Metallic hits and clicks"""
    print("\n[09] Glitch Percussion - Metallic hits and clicks")

    output = f"{DEMOS_DIR}/09_glitch_percussion.mp3"

    # Generate metallic hit
    subprocess.run([
        "sox", "-n", "-r", "44100", "glitch_hit.wav",
        "synth", "0.05", "square", "2000",
        "fade", "l", "0", "0.05", "0.04",
        "overdrive", "30",
        "reverb", "30", "30", "50"
    ], check=True, capture_output=True)

    # Generate click
    subprocess.run([
        "sox", "-n", "-r", "44100", "glitch_click.wav",
        "synth", "0.02", "noise",
        "highpass", "5000",
        "fade", "l", "0", "0.02", "0.01"
    ], check=True, capture_output=True)

    # Build semi-random pattern (hits on 16th notes, random selection)
    sixteenth = BEAT_SEC / 4
    silence_16th = f"sox -n -r 44100 glitch_silence.wav trim 0 {sixteenth}"
    subprocess.run(silence_16th, shell=True, check=True, capture_output=True)

    # Pattern: hit on some 16ths, creating glitchy rhythm
    pattern_elements = []
    np.random.seed(42)  # Reproducible

    for beat in range(int(DEMO_DURATION / BEAT_SEC)):
        for sixteenth_idx in range(4):
            r = np.random.random()
            if sixteenth_idx == 2 and r < 0.7:  # Favor the & of beat
                pattern_elements.append("glitch_hit.wav")
            elif r < 0.15:
                pattern_elements.append("glitch_click.wav")
            else:
                pattern_elements.append("glitch_silence.wav")

    # Build pattern
    subprocess.run(["sox"] + pattern_elements[:int(DEMO_DURATION / sixteenth)] + ["glitch_pattern.wav"],
                   check=True, capture_output=True)

    # Trim to exact length
    subprocess.run([
        "sox", "glitch_pattern.wav", "glitch_final.wav", "trim", "0", str(DEMO_DURATION)
    ], check=True, capture_output=True)

    # Mix with beat
    mix_with_beat(f"{DEMOS_DIR}/base_beat.wav", "glitch_final.wav", output, element_volume=0.4)

    # Cleanup
    for f in ["glitch_hit.wav", "glitch_click.wav", "glitch_silence.wav", "glitch_pattern.wav", "glitch_final.wav"]:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output}")
    return output


def demo_10_sub_terror():
    """Deep sub drops on phrase changes"""
    print("\n[10] Sub Terror - Deep sub drops")

    output = f"{DEMOS_DIR}/10_sub_terror.mp3"

    # Generate sub drop (pitch bend from 100Hz to 30Hz)
    drop_duration = 0.8
    t = np.linspace(0, drop_duration, int(SAMPLE_RATE * drop_duration))

    # Frequency sweep
    freq = 100 * np.exp(-t * 1.5)  # Exponential decay
    freq = np.maximum(freq, 30)

    # Generate with phase accumulation for smooth pitch
    phase = np.cumsum(2 * np.pi * freq / SAMPLE_RATE)
    drop = np.sin(phase)

    # Envelope
    env = np.exp(-t * 2)
    drop = drop * env

    save_audio(drop, "drop_raw.wav")

    # Apply compression
    board = Pedalboard([
        Compressor(threshold_db=-10, ratio=8),
        LowpassFilter(cutoff_frequency_hz=150),
    ])
    apply_pedalboard("drop_raw.wav", "drop_processed.wav", board)

    # Build pattern with drops every 8 beats (2 bars)
    bar_duration = BEAT_SEC * 4
    phrase_duration = bar_duration * 2

    with AudioFile("drop_processed.wav") as f:
        drop_audio = f.read(f.frames)
        sr = f.samplerate

    # Build full track with drops at phrase boundaries
    full_samples = int(SAMPLE_RATE * DEMO_DURATION)
    full_audio = np.zeros((2, full_samples))

    for phrase in range(int(DEMO_DURATION / phrase_duration) + 1):
        drop_start = int(phrase * phrase_duration * SAMPLE_RATE)
        drop_end = min(drop_start + drop_audio.shape[1], full_samples)
        drop_len = drop_end - drop_start

        if drop_len > 0:
            full_audio[:, drop_start:drop_end] += drop_audio[:, :drop_len]

    with AudioFile("drop_pattern.wav", 'w', sr, num_channels=2) as f:
        f.write(full_audio.astype(np.float32))

    # Mix with beat
    mix_with_beat(f"{DEMOS_DIR}/base_beat.wav", "drop_pattern.wav", output, element_volume=0.7)

    # Cleanup
    for f in ["drop_raw.wav", "drop_processed.wav", "drop_pattern.wav"]:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output}")
    return output


def demo_11_noise_wall():
    """Controlled chaos noise bursts"""
    print("\n[11] Noise Wall - Gated noise bursts")

    output = f"{DEMOS_DIR}/11_noise_wall.mp3"

    # Generate white noise burst
    subprocess.run([
        "sox", "-n", "-r", "44100", "wall_noise.wav",
        "synth", str(DEMO_DURATION), "whitenoise",
        "bandpass", "2000", "1000",
        "overdrive", "15"
    ], check=True, capture_output=True)

    # Gate it - only on certain beats (every 4th bar, fill style)
    with AudioFile("wall_noise.wav") as f:
        audio = f.read(f.frames)
        sr = f.samplerate

    # Ensure stereo
    if len(audio.shape) == 1:
        audio = np.array([audio, audio])
    elif audio.shape[0] == 1:
        audio = np.vstack([audio, audio])

    t = np.linspace(0, DEMO_DURATION, audio.shape[1])
    bar_duration = BEAT_SEC * 4

    # Gate envelope - bursts in last beat of every 4 bars
    env = np.zeros_like(t)
    for bar in range(int(DEMO_DURATION / bar_duration)):
        if (bar + 1) % 4 == 0:  # Every 4th bar
            burst_start = (bar + 0.75) * bar_duration  # Last beat of bar
            burst_end = (bar + 1) * bar_duration
            mask = (t >= burst_start) & (t < burst_end)
            env[mask] = 1.0

    gated = audio * env

    with AudioFile("wall_gated.wav", 'w', sr, num_channels=2) as f:
        f.write(gated.astype(np.float32))

    # Mix with beat
    mix_with_beat(f"{DEMOS_DIR}/base_beat.wav", "wall_gated.wav", output, element_volume=0.45)

    # Cleanup
    for f in ["wall_noise.wav", "wall_gated.wav"]:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output}")
    return output


def demo_12_full_industrial():
    """Combined: gabber kick + acid + noise - the full treatment"""
    print("\n[12] Full Industrial - Everything combined")

    output = f"{DEMOS_DIR}/12_full_industrial.mp3"

    # Generate gabber kick pattern
    subprocess.run([
        "sox", "-n", "-r", "44100", "full_kick.wav",
        "synth", "0.18", "sine", "180:50",
        "overdrive", "20", "0.5",
        "fade", "l", "0", "0.18", "0.08"
    ], check=True, capture_output=True)

    gap_duration = BEAT_SEC - 0.18
    subprocess.run([
        "sox", "-n", "-r", "44100", "full_gap.wav",
        "trim", "0", str(gap_duration)
    ], check=True, capture_output=True)

    subprocess.run(["sox", "full_kick.wav", "full_gap.wav", "full_beat_1.wav"], check=True, capture_output=True)
    subprocess.run(["sox"] + ["full_beat_1.wav"] * 8 + ["full_beat_8.wav"], check=True, capture_output=True)

    beats_needed = int(DEMO_DURATION / BEAT_SEC) + 1
    patterns_needed = (beats_needed // 8) + 2
    subprocess.run(["sox"] + ["full_beat_8.wav"] * patterns_needed + ["full_kick_long.wav"], check=True, capture_output=True)
    subprocess.run(["sox", "full_kick_long.wav", "full_kick_trim.wav", "trim", "0", str(DEMO_DURATION)], check=True, capture_output=True)

    # Generate acid layer (simpler version)
    t = np.linspace(0, DEMO_DURATION, int(SAMPLE_RATE * DEMO_DURATION))
    bar_duration = BEAT_SEC * 4

    acid = np.zeros_like(t)
    base_notes = [55, 55, 82.5, 55]
    for bar in range(int(DEMO_DURATION / bar_duration) + 1):
        for note_idx, freq in enumerate(base_notes):
            note_start = bar * bar_duration + note_idx * (bar_duration / 4)
            note_end = note_start + (bar_duration / 4) * 0.6

            mask = (t >= note_start) & (t < note_end)
            local_t = t[mask] - note_start

            mod_index = 20 * np.exp(-local_t * 6)
            carrier = np.sin(2 * np.pi * freq * local_t + mod_index * np.sin(2 * np.pi * freq * 2 * local_t))
            env = np.exp(-local_t * 3)

            acid[mask] += carrier * env * 0.5

    save_audio(acid, "full_acid_raw.wav")

    board = Pedalboard([
        Distortion(drive_db=10),
        HighpassFilter(cutoff_frequency_hz=100),
        LowpassFilter(cutoff_frequency_hz=2500),
    ])
    apply_pedalboard("full_acid_raw.wav", "full_acid.wav", board)

    # Generate noise texture
    subprocess.run([
        "sox", "-n", "-r", "44100", "full_noise.wav",
        "synth", str(DEMO_DURATION), "brownnoise",
        "bandpass", "800", "400",
        "overdrive", "15",
        "tremolo", str(BPM / 60 / 2), "70",
        "vol", "0.3"
    ], check=True, capture_output=True)

    # Mix all layers
    subprocess.run([
        "ffmpeg", "-y",
        "-i", "full_kick_trim.wav",
        "-i", "full_acid.wav",
        "-i", "full_noise.wav",
        "-filter_complex", "[0:a]volume=0.6[kick];[1:a]volume=0.4[acid];[2:a]volume=0.3[noise];[kick][acid][noise]amix=inputs=3:duration=first[out]",
        "-map", "[out]",
        "-ar", "44100",
        "-codec:a", "libmp3lame", "-b:a", "192k",
        output
    ], check=True, capture_output=True)

    # Cleanup
    cleanup = ["full_kick.wav", "full_gap.wav", "full_beat_1.wav", "full_beat_8.wav",
               "full_kick_long.wav", "full_kick_trim.wav", "full_acid_raw.wav",
               "full_acid.wav", "full_noise.wav"]
    for f in cleanup:
        if os.path.exists(f):
            os.remove(f)

    print(f"  Created: {output}")
    return output


def main():
    print("=" * 60)
    print("INDUSTRIAL TECHNO DEMO GENERATOR")
    print("=" * 60)

    ensure_dirs()

    # Generate base beat first
    base_beat_path = f"{DEMOS_DIR}/base_beat.wav"
    if not os.path.exists(base_beat_path):
        generate_base_beat(DEMO_DURATION, base_beat_path)
    else:
        print(f"\nBase beat already exists: {base_beat_path}")

    # Generate all demos
    demos = [
        demo_01_gabber_assault,
        demo_02_acid_crawl,
        demo_03_industrial_grind,
        demo_04_dark_riser,
        demo_05_cyberpunk_stab,
        demo_06_machine_pulse,
        demo_07_dystopia_pad,
        demo_08_pump_grind,
        demo_09_glitch_percussion,
        demo_10_sub_terror,
        demo_11_noise_wall,
        demo_12_full_industrial,
    ]

    results = []
    for demo_func in demos:
        try:
            result = demo_func()
            results.append(result)
        except Exception as e:
            print(f"  ERROR: {e}")
            results.append(None)

    print("\n" + "=" * 60)
    print("GENERATION COMPLETE")
    print("=" * 60)

    success = [r for r in results if r is not None]
    print(f"\nSuccessfully generated {len(success)}/{len(demos)} demos:")
    for r in success:
        print(f"  - {r}")

    print(f"\nOpen http://localhost:5050/demos to audition")
    print("Select your favorites and let me know which numbers you like!")


if __name__ == "__main__":
    main()
