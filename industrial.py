#!/usr/bin/env python3
"""
Industrial Sound Elements Module
Provides progressive industrial intensity layers for workout audio generation.
"""

import numpy as np
import subprocess
import os
import random
from pedalboard import Pedalboard, Reverb, Distortion, Compressor, HighpassFilter, LowpassFilter, Phaser
from pedalboard.io import AudioFile

SAMPLE_RATE = 44100

# Element categories for balanced layering
INDUSTRIAL_ELEMENTS = {
    'foundation': ['gabber_kick', 'machine_pulse', 'bitcrushed_kick', 'distorted_808'],
    'texture': ['industrial_grind', 'dystopia_pad', 'pump_grind', 'digital_decay', 'corrupted_tape', 'static_storm', 'buffer_overflow'],
    'accent': ['acid_crawl', 'cyberpunk_stab', 'glitch_percussion', 'metal_scrape', 'glitch_stutter', 'power_surge'],
    'impact': ['dark_riser', 'sub_terror', 'noise_wall', 'subsonic_drop'],
    # NEW CATEGORIES for cyberpunk synth integration
    'atmosphere': ['bass_drone'],
    'synth': ['reese_bass', 'minor_chord_pad', 'doom_pad'],
    'transition': ['filter_sweep_up', 'filter_sweep_down']
}

# Intensity level -> how many elements from each category
# Synth elements added at intensity 3+ for cyberpunk atmosphere
INTENSITY_CONFIG = {
    1: {'foundation': 1, 'texture': 0, 'accent': 0, 'impact': 0, 'synth': 0},  # 1 element
    2: {'foundation': 1, 'texture': 1, 'accent': 0, 'impact': 0, 'synth': 0},  # 2 elements
    3: {'foundation': 1, 'texture': 1, 'accent': 1, 'impact': 0, 'synth': 1},  # 4 elements (add synth)
    4: {'foundation': 2, 'texture': 2, 'accent': 1, 'impact': 1, 'synth': 1},  # 7 elements
    5: {'foundation': 2, 'texture': 3, 'accent': 3, 'impact': 2, 'synth': 2},  # 12 elements (climax)
}


def get_intensity_level(progress):
    """
    Map workout progress (0.0-1.0) to intensity level (1-5).

    Args:
        progress: Float between 0.0 and 1.0 representing workout completion

    Returns:
        Integer intensity level 1-5
    """
    if progress >= 1.0:
        return 5  # Final exercise = max intensity
    elif progress >= 0.75:
        return 4
    elif progress >= 0.50:
        return 3
    elif progress >= 0.25:
        return 2
    else:
        return 1


def select_elements_for_intensity(intensity_level, seed=None):
    """
    Select which industrial elements to use based on intensity level.
    Randomizes within categories for variation between workouts.

    Args:
        intensity_level: Integer 1-5
        seed: Optional random seed for reproducibility

    Returns:
        List of element names to generate
    """
    if seed is not None:
        random.seed(seed)

    config = INTENSITY_CONFIG.get(intensity_level, INTENSITY_CONFIG[1])
    selected = []

    for category, count in config.items():
        if count > 0:
            available = INDUSTRIAL_ELEMENTS[category].copy()
            random.shuffle(available)
            selected.extend(available[:count])

    return selected


def save_audio(samples, path, sr=SAMPLE_RATE):
    """Save numpy array as wav file"""
    if np.max(np.abs(samples)) > 0:
        samples = samples / np.max(np.abs(samples)) * 0.9
    samples = samples.astype(np.float32)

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


def loop_audio_to_duration(audio, sr, duration_sec, beat_sec):
    """Loop audio (mono or stereo) to fill duration, aligned to beats"""
    if len(audio.shape) == 1:
        audio = np.array([audio, audio])
    elif audio.shape[0] == 1:
        audio = np.vstack([audio, audio])

    # Create one beat pattern (audio + silence gap)
    audio_samples = audio.shape[1]
    beat_samples = int(sr * beat_sec)
    gap_samples = max(0, beat_samples - audio_samples)

    if gap_samples > 0:
        gap = np.zeros((2, gap_samples))
        beat_pattern = np.hstack([audio, gap])
    else:
        beat_pattern = audio[:, :beat_samples]

    # Loop to fill duration
    total_samples = int(sr * duration_sec)
    beats_needed = (total_samples // beat_pattern.shape[1]) + 1
    looped = np.tile(beat_pattern, beats_needed)[:, :total_samples]

    return looped


# ============================================================
# Individual Element Generators
# ============================================================

def generate_gabber_kick(duration_sec, bpm, output_path, volume=0.6):
    """Heavy distorted kicks replacing standard kick"""
    beat_sec = 60 / bpm

    # Generate gabber kick
    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_gabber_kick.wav",
        "synth", "0.18", "sine", "180:50",
        "overdrive", "25", "0.5",
        "compand", "0.002,0.05", "-60,-40,-10,-5,0,0", "-6",
        "fade", "l", "0", "0.18", "0.08"
    ], check=True, capture_output=True)

    gap_duration = beat_sec - 0.18
    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_gabber_gap.wav",
        "trim", "0", str(gap_duration)
    ], check=True, capture_output=True)

    subprocess.run([
        "sox", "temp_gabber_kick.wav", "temp_gabber_gap.wav", "temp_gabber_beat_1.wav"
    ], check=True, capture_output=True)

    subprocess.run([
        "sox"] + ["temp_gabber_beat_1.wav"] * 8 + ["temp_gabber_beat_8.wav"
    ], check=True, capture_output=True)

    beats_needed = int(duration_sec / beat_sec) + 1
    patterns_needed = (beats_needed // 8) + 2
    subprocess.run([
        "sox"] + ["temp_gabber_beat_8.wav"] * patterns_needed + ["temp_gabber_long.wav"
    ], check=True, capture_output=True)

    subprocess.run([
        "sox", "temp_gabber_long.wav", output_path,
        "trim", "0", str(duration_sec),
        "vol", str(volume)
    ], check=True, capture_output=True)

    for f in ["temp_gabber_kick.wav", "temp_gabber_gap.wav", "temp_gabber_beat_1.wav",
              "temp_gabber_beat_8.wav", "temp_gabber_long.wav"]:
        if os.path.exists(f):
            os.remove(f)


def generate_machine_pulse(duration_sec, bpm, output_path, volume=0.5):
    """Rhythmic tremolo bass"""
    t = np.linspace(0, duration_sec, int(SAMPLE_RATE * duration_sec))

    freq = 55  # A1
    bass = np.sin(2 * np.pi * freq * t)

    tremolo_freq = bpm / 60 * 4  # 16th notes
    tremolo = (1 + np.sin(2 * np.pi * tremolo_freq * t)) / 2
    tremolo = 0.2 + 0.8 * tremolo

    bass = bass * tremolo * volume

    save_audio(bass, "temp_pulse_raw.wav")

    board = Pedalboard([
        Compressor(threshold_db=-20, ratio=6),
        Distortion(drive_db=5),
        LowpassFilter(cutoff_frequency_hz=200),
    ])
    apply_pedalboard("temp_pulse_raw.wav", output_path, board)

    if os.path.exists("temp_pulse_raw.wav"):
        os.remove("temp_pulse_raw.wav")


def generate_industrial_grind(duration_sec, bpm, output_path, volume=0.35):
    """Metallic noise texture layer"""
    tremolo_freq = bpm / 60 / 2

    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_grind_raw.wav",
        "synth", str(duration_sec), "brownnoise",
        "bandpass", "800", "400",
        "overdrive", "20", "0.8",
        "reverb", "70", "50", "100",
        "tremolo", str(tremolo_freq), "80",
        "vol", str(volume)
    ], check=True, capture_output=True)

    subprocess.run([
        "sox", "temp_grind_raw.wav", output_path
    ], check=True, capture_output=True)

    if os.path.exists("temp_grind_raw.wav"):
        os.remove("temp_grind_raw.wav")


def generate_dystopia_pad(duration_sec, bpm, output_path, volume=0.35):
    """Dark ambient texture underneath"""
    t = np.linspace(0, duration_sec, int(SAMPLE_RATE * duration_sec))

    freqs = [55, 55.5, 82, 82.5, 110]

    pad = np.zeros_like(t)
    for freq in freqs:
        mod = 5 * np.sin(2 * np.pi * 0.1 * t)
        pad += np.sin(2 * np.pi * (freq + mod) * t) / len(freqs)

    # Envelope with fade in/out
    env = np.ones_like(t)
    attack_samples = int(SAMPLE_RATE * min(1.0, duration_sec * 0.1))
    release_samples = int(SAMPLE_RATE * min(1.0, duration_sec * 0.1))
    if attack_samples > 0:
        env[:attack_samples] = np.linspace(0, 1, attack_samples)
    if release_samples > 0:
        env[-release_samples:] = np.linspace(1, 0, release_samples)

    pad = pad * env * volume

    save_audio(pad, "temp_pad_raw.wav")

    board = Pedalboard([
        Reverb(room_size=0.9, damping=0.3, wet_level=0.6),
        Distortion(drive_db=12),
        LowpassFilter(cutoff_frequency_hz=2000),
        HighpassFilter(cutoff_frequency_hz=60),
    ])
    apply_pedalboard("temp_pad_raw.wav", output_path, board)

    if os.path.exists("temp_pad_raw.wav"):
        os.remove("temp_pad_raw.wav")


def generate_pump_grind(duration_sec, bpm, output_path, volume=0.45):
    """Sidechain-style pumping effect"""
    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_pump_noise.wav",
        "synth", str(duration_sec), "pinknoise",
        "lowpass", "1500",
        "vol", "0.6"
    ], check=True, capture_output=True)

    with AudioFile("temp_pump_noise.wav") as f:
        audio = f.read(f.frames)
        sr = f.samplerate

    if len(audio.shape) == 1:
        audio = np.array([audio, audio])
    elif audio.shape[0] == 1:
        audio = np.vstack([audio, audio])

    t = np.linspace(0, duration_sec, audio.shape[1])
    beat_phase = (t * bpm / 60) % 1

    env = np.where(beat_phase < 0.1,
                   beat_phase / 0.1,
                   0.3 + 0.7 * (1 - np.exp(-(beat_phase - 0.1) * 5)))

    pumped = audio * env * volume

    with AudioFile(output_path, 'w', sr, num_channels=2) as f:
        f.write(pumped.astype(np.float32))

    if os.path.exists("temp_pump_noise.wav"):
        os.remove("temp_pump_noise.wav")


def generate_acid_crawl(duration_sec, bpm, output_path, volume=0.45):
    """303-style squelchy bass line"""
    beat_sec = 60 / bpm
    bar_duration = beat_sec * 4
    t = np.linspace(0, duration_sec, int(SAMPLE_RATE * duration_sec))

    base_notes = [55, 55, 82.5, 55, 55, 73.5, 55, 110]

    audio = np.zeros_like(t)
    for bar_idx in range(int(duration_sec / bar_duration) + 1):
        for note_idx, freq in enumerate(base_notes):
            note_start = bar_idx * bar_duration + note_idx * (bar_duration / 8)
            note_end = note_start + (bar_duration / 8) * 0.8

            mask = (t >= note_start) & (t < note_end)
            local_t = t[mask] - note_start

            if len(local_t) == 0:
                continue

            mod_freq = freq * 2
            mod_index = 30 * np.exp(-local_t * 8)

            carrier = np.sin(2 * np.pi * freq * local_t + mod_index * np.sin(2 * np.pi * mod_freq * local_t))
            env = np.exp(-local_t * 4)

            audio[mask] += carrier * env

    audio = audio * volume
    save_audio(audio, "temp_acid_raw.wav")

    board = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=80),
        Distortion(drive_db=15),
        LowpassFilter(cutoff_frequency_hz=3000),
        Compressor(threshold_db=-10, ratio=4),
    ])
    apply_pedalboard("temp_acid_raw.wav", output_path, board)

    if os.path.exists("temp_acid_raw.wav"):
        os.remove("temp_acid_raw.wav")


def generate_cyberpunk_stab(duration_sec, bpm, output_path, volume=0.4):
    """Aggressive synth stabs on offbeats"""
    beat_sec = 60 / bpm
    half_beat = beat_sec / 2

    # Generate stab sound
    stab_duration = 0.15
    t = np.linspace(0, stab_duration, int(SAMPLE_RATE * stab_duration))

    freq1, freq2, freq3 = 220, 220 * 1.01, 277
    saw1 = 2 * (t * freq1 % 1) - 1
    saw2 = 2 * (t * freq2 % 1) - 1
    saw3 = 2 * (t * freq3 % 1) - 1

    stab = (saw1 + saw2 + saw3) / 3
    env = np.exp(-t * 20)
    stab = stab * env

    save_audio(stab, "temp_stab_raw.wav")

    board = Pedalboard([
        Distortion(drive_db=25),
        HighpassFilter(cutoff_frequency_hz=200),
        LowpassFilter(cutoff_frequency_hz=5000),
        Reverb(room_size=0.3, damping=0.7),
    ])
    apply_pedalboard("temp_stab_raw.wav", "temp_stab_processed.wav", board)

    with AudioFile("temp_stab_processed.wav") as f:
        stab_audio = f.read(f.frames)

    stab_mono = stab_audio[0] if len(stab_audio.shape) > 1 else stab_audio

    # Build pattern
    pattern = []
    for beat in range(int(duration_sec / beat_sec)):
        pattern.extend([0] * int(SAMPLE_RATE * half_beat))
        pattern.extend(stab_mono[:int(SAMPLE_RATE * half_beat)])

    pattern = np.array(pattern[:int(SAMPLE_RATE * duration_sec)]) * volume
    save_audio(pattern, output_path)

    for f in ["temp_stab_raw.wav", "temp_stab_processed.wav"]:
        if os.path.exists(f):
            os.remove(f)


def generate_glitch_percussion(duration_sec, bpm, output_path, volume=0.4):
    """Metallic hits and clicks"""
    beat_sec = 60 / bpm
    sixteenth = beat_sec / 4

    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_glitch_hit.wav",
        "synth", "0.05", "square", "2000",
        "fade", "l", "0", "0.05", "0.04",
        "overdrive", "30",
        "reverb", "30", "30", "50"
    ], check=True, capture_output=True)

    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_glitch_click.wav",
        "synth", "0.02", "noise",
        "highpass", "5000",
        "fade", "l", "0", "0.02", "0.01"
    ], check=True, capture_output=True)

    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_glitch_silence.wav",
        "trim", "0", str(sixteenth)
    ], check=True, capture_output=True)

    np.random.seed(42)
    pattern_elements = []

    for beat in range(int(duration_sec / beat_sec)):
        for sixteenth_idx in range(4):
            r = np.random.random()
            if sixteenth_idx == 2 and r < 0.7:
                pattern_elements.append("temp_glitch_hit.wav")
            elif r < 0.15:
                pattern_elements.append("temp_glitch_click.wav")
            else:
                pattern_elements.append("temp_glitch_silence.wav")

    max_elements = int(duration_sec / sixteenth)
    subprocess.run(
        ["sox"] + pattern_elements[:max_elements] + ["temp_glitch_pattern.wav"],
        check=True, capture_output=True
    )

    subprocess.run([
        "sox", "temp_glitch_pattern.wav", output_path,
        "trim", "0", str(duration_sec),
        "vol", str(volume)
    ], check=True, capture_output=True)

    for f in ["temp_glitch_hit.wav", "temp_glitch_click.wav",
              "temp_glitch_silence.wav", "temp_glitch_pattern.wav"]:
        if os.path.exists(f):
            os.remove(f)


def generate_dark_riser(duration_sec, bpm, output_path, volume=0.45):
    """Slow building tension sweep"""
    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_riser_raw.wav",
        "synth", str(duration_sec), "brownnoise",
        "vol", "0.7"
    ], check=True, capture_output=True)

    segments = min(10, max(2, int(duration_sec / 2)))
    segment_duration = duration_sec / segments
    segment_files = []

    for i in range(segments):
        start = i * segment_duration
        freq = 100 + (4000 - 100) * (i / segments)
        seg_file = f"temp_riser_seg_{i}.wav"
        subprocess.run([
            "sox", "temp_riser_raw.wav", seg_file,
            "trim", str(start), str(segment_duration),
            "highpass", str(freq),
            "vol", str(0.3 + 0.7 * (i / segments))
        ], check=True, capture_output=True)
        segment_files.append(seg_file)

    subprocess.run(["sox"] + segment_files + ["temp_riser_swept.wav"], check=True, capture_output=True)

    subprocess.run([
        "sox", "temp_riser_swept.wav", output_path,
        "phaser", "0.6", "0.6", "4", "0.7", "2", "-t",
        "vol", str(volume)
    ], check=True, capture_output=True)

    for f in ["temp_riser_raw.wav", "temp_riser_swept.wav"] + segment_files:
        if os.path.exists(f):
            os.remove(f)


def generate_sub_terror(duration_sec, bpm, output_path, volume=0.6):
    """Deep sub drops on phrase changes"""
    beat_sec = 60 / bpm
    bar_duration = beat_sec * 4
    phrase_duration = bar_duration * 2

    # Generate drop sound
    drop_duration = 0.8
    t = np.linspace(0, drop_duration, int(SAMPLE_RATE * drop_duration))

    freq = 100 * np.exp(-t * 1.5)
    freq = np.maximum(freq, 30)

    phase = np.cumsum(2 * np.pi * freq / SAMPLE_RATE)
    drop = np.sin(phase)
    env = np.exp(-t * 2)
    drop = drop * env

    save_audio(drop, "temp_drop_raw.wav")

    board = Pedalboard([
        Compressor(threshold_db=-10, ratio=8),
        LowpassFilter(cutoff_frequency_hz=150),
    ])
    apply_pedalboard("temp_drop_raw.wav", "temp_drop_processed.wav", board)

    with AudioFile("temp_drop_processed.wav") as f:
        drop_audio = f.read(f.frames)
        sr = f.samplerate

    full_samples = int(SAMPLE_RATE * duration_sec)
    full_audio = np.zeros((2, full_samples))

    for phrase in range(int(duration_sec / phrase_duration) + 1):
        drop_start = int(phrase * phrase_duration * SAMPLE_RATE)
        drop_end = min(drop_start + drop_audio.shape[1], full_samples)
        drop_len = drop_end - drop_start

        if drop_len > 0:
            full_audio[:, drop_start:drop_end] += drop_audio[:, :drop_len] * volume

    with AudioFile(output_path, 'w', sr, num_channels=2) as f:
        f.write(full_audio.astype(np.float32))

    for f in ["temp_drop_raw.wav", "temp_drop_processed.wav"]:
        if os.path.exists(f):
            os.remove(f)


def generate_noise_wall(duration_sec, bpm, output_path, volume=0.4):
    """Controlled chaos noise bursts"""
    beat_sec = 60 / bpm
    bar_duration = beat_sec * 4

    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_wall_noise.wav",
        "synth", str(duration_sec), "whitenoise",
        "bandpass", "2000", "1000",
        "overdrive", "15"
    ], check=True, capture_output=True)

    with AudioFile("temp_wall_noise.wav") as f:
        audio = f.read(f.frames)
        sr = f.samplerate

    if len(audio.shape) == 1:
        audio = np.array([audio, audio])
    elif audio.shape[0] == 1:
        audio = np.vstack([audio, audio])

    t = np.linspace(0, duration_sec, audio.shape[1])

    # Bursts in last beat of every 4 bars
    env = np.zeros_like(t)
    for bar in range(int(duration_sec / bar_duration)):
        if (bar + 1) % 4 == 0:
            burst_start = (bar + 0.75) * bar_duration
            burst_end = (bar + 1) * bar_duration
            mask = (t >= burst_start) & (t < burst_end)
            env[mask] = 1.0

    gated = audio * env * volume

    with AudioFile(output_path, 'w', sr, num_channels=2) as f:
        f.write(gated.astype(np.float32))

    if os.path.exists("temp_wall_noise.wav"):
        os.remove("temp_wall_noise.wav")


# ============================================================
# NEW EXPERIMENTAL SOUNDS - Foundation (4)
# ============================================================

def generate_bitcrushed_kick(duration_sec, bpm, output_path, volume=0.55):
    """8-bit style crushed kick with aliasing artifacts"""
    beat_sec = 60 / bpm
    kick_duration = 0.2

    # Generate low sine sweep
    t = np.linspace(0, kick_duration, int(SAMPLE_RATE * kick_duration))
    freq = 150 * np.exp(-t * 10) + 40
    phase = np.cumsum(2 * np.pi * freq / SAMPLE_RATE)
    kick = np.sin(phase)

    # Envelope
    env = np.exp(-t * 6)
    kick = kick * env

    # Bitcrush: reduce bit depth to 8-bit equivalent
    bit_depth = 8
    max_val = 2 ** (bit_depth - 1)
    kick = np.round(kick * max_val) / max_val

    # Downsample effect (sample and hold)
    downsample_factor = 6
    for i in range(0, len(kick), downsample_factor):
        end = min(i + downsample_factor, len(kick))
        kick[i:end] = kick[i]

    # Hard clip for extra crunch
    kick = np.clip(kick * 2, -0.9, 0.9)

    save_audio(kick, "temp_bc_kick.wav")

    # Create gap
    gap_samples = int(SAMPLE_RATE * (beat_sec - kick_duration))
    if gap_samples > 0:
        gap = np.zeros(gap_samples)
        save_audio(gap, "temp_bc_gap.wav")

        # Concatenate using sox
        subprocess.run([
            "sox", "temp_bc_kick.wav", "temp_bc_gap.wav", "temp_bc_beat.wav"
        ], check=True, capture_output=True)
    else:
        subprocess.run([
            "sox", "temp_bc_kick.wav", "temp_bc_beat.wav",
            "trim", "0", str(beat_sec)
        ], check=True, capture_output=True)

    beats_needed = int(duration_sec / beat_sec) + 2
    subprocess.run(
        ["sox"] + ["temp_bc_beat.wav"] * beats_needed + ["temp_bc_long.wav"],
        check=True, capture_output=True
    )

    subprocess.run([
        "sox", "temp_bc_long.wav", output_path,
        "trim", "0", str(duration_sec),
        "vol", str(volume)
    ], check=True, capture_output=True)

    for f in ["temp_bc_kick.wav", "temp_bc_gap.wav", "temp_bc_beat.wav", "temp_bc_long.wav"]:
        if os.path.exists(f):
            os.remove(f)


def generate_distorted_808(duration_sec, bpm, output_path, volume=0.6):
    """Sub-heavy 808 through tube saturation with harmonics"""
    beat_sec = 60 / bpm
    t = np.linspace(0, 0.5, int(SAMPLE_RATE * 0.5))

    # 808: sine with pitch decay + harmonics
    freq_env = 60 * np.exp(-t * 2) + 40
    phase = np.cumsum(2 * np.pi * freq_env / SAMPLE_RATE)

    # Fundamental + harmonics for warmth
    kick = np.sin(phase)
    kick += 0.3 * np.sin(phase * 2)  # 2nd harmonic
    kick += 0.15 * np.sin(phase * 3)  # 3rd harmonic

    # Amplitude envelope
    env = np.exp(-t * 3)
    kick = kick * env

    # Tube saturation waveshaping
    kick = np.tanh(kick * 3) * 0.8

    save_audio(kick, "temp_808_raw.wav")

    board = Pedalboard([
        Compressor(threshold_db=-15, ratio=8),
        LowpassFilter(cutoff_frequency_hz=120),
        Distortion(drive_db=8),
    ])
    apply_pedalboard("temp_808_raw.wav", "temp_808_sat.wav", board)

    # Create gap and loop
    gap_duration = beat_sec - 0.5
    if gap_duration > 0:
        subprocess.run([
            "sox", "-n", "-r", "44100", "temp_808_gap.wav",
            "trim", "0", str(gap_duration)
        ], check=True, capture_output=True)
        subprocess.run([
            "sox", "temp_808_sat.wav", "temp_808_gap.wav", "temp_808_beat.wav"
        ], check=True, capture_output=True)
    else:
        subprocess.run([
            "sox", "temp_808_sat.wav", "temp_808_beat.wav",
            "trim", "0", str(beat_sec)
        ], check=True, capture_output=True)

    beats_needed = int(duration_sec / beat_sec) + 2
    subprocess.run(
        ["sox"] + ["temp_808_beat.wav"] * beats_needed + ["temp_808_long.wav"],
        check=True, capture_output=True
    )

    subprocess.run([
        "sox", "temp_808_long.wav", output_path,
        "trim", "0", str(duration_sec),
        "vol", str(volume)
    ], check=True, capture_output=True)

    for f in ["temp_808_raw.wav", "temp_808_sat.wav", "temp_808_gap.wav",
              "temp_808_beat.wav", "temp_808_long.wav"]:
        if os.path.exists(f):
            os.remove(f)


def generate_digital_decay(duration_sec, bpm, output_path, volume=0.35):
    """Granular-style degrading texture with random pitch/speed modulation"""
    # Generate base noise
    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_decay_raw.wav",
        "synth", str(duration_sec), "pinknoise",
        "vol", "0.5"
    ], check=True, capture_output=True)

    with AudioFile("temp_decay_raw.wav") as f:
        audio = f.read(f.frames)
        sr = f.samplerate

    # Ensure stereo
    if len(audio.shape) == 1:
        audio = np.array([audio, audio])
    elif audio.shape[0] == 1:
        audio = np.vstack([audio, audio])

    # Granular-style random amplitude gates
    np.random.seed(42)
    grain_size = int(sr * 0.05)  # 50ms grains
    num_grains = audio.shape[1] // grain_size

    for i in range(num_grains):
        start = i * grain_size
        end = min(start + grain_size, audio.shape[1])

        # Random grain processing
        if np.random.random() < 0.3:
            # Reverse grain
            audio[:, start:end] = audio[:, start:end][:, ::-1]
        if np.random.random() < 0.2:
            # Mute grain
            audio[:, start:end] *= 0.1
        if np.random.random() < 0.4:
            # Pitch shift (simple by skipping samples)
            factor = np.random.choice([0.5, 0.75, 1.5, 2.0])
            grain = audio[:, start:end]
            if factor > 1:
                indices = np.linspace(0, grain.shape[1] - 1, int(grain.shape[1] / factor)).astype(int)
                new_grain = grain[:, indices]
                audio[:, start:start + len(indices)] = new_grain

    with AudioFile("temp_decay_gran.wav", 'w', sr, num_channels=2) as f:
        f.write(audio.astype(np.float32))

    board = Pedalboard([
        Reverb(room_size=0.7, wet_level=0.5),
        LowpassFilter(cutoff_frequency_hz=3000),
    ])
    apply_pedalboard("temp_decay_gran.wav", output_path, board)

    subprocess.run([
        "sox", output_path, "temp_decay_vol.wav",
        "vol", str(volume)
    ], check=True, capture_output=True)
    subprocess.run(["mv", "temp_decay_vol.wav", output_path], check=True)

    for f in ["temp_decay_raw.wav", "temp_decay_gran.wav"]:
        if os.path.exists(f):
            os.remove(f)


def generate_corrupted_tape(duration_sec, bpm, output_path, volume=0.3):
    """Wow/flutter warble with dropouts"""
    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_tape_raw.wav",
        "synth", str(duration_sec), "brownnoise",
        "vol", "0.6"
    ], check=True, capture_output=True)

    with AudioFile("temp_tape_raw.wav") as f:
        audio = f.read(f.frames)
        sr = f.samplerate

    # Ensure stereo
    if len(audio.shape) == 1:
        audio = np.array([audio, audio])
    elif audio.shape[0] == 1:
        audio = np.vstack([audio, audio])

    t = np.linspace(0, duration_sec, audio.shape[1])

    # Wow and flutter modulation
    wow = np.sin(2 * np.pi * 0.5 * t) * 0.3  # Slow wow
    flutter = np.sin(2 * np.pi * 6 * t) * 0.05  # Fast flutter
    pitch_mod = 1 + wow + flutter

    # Random dropouts
    np.random.seed(43)
    dropout_mask = np.ones(audio.shape[1])
    num_dropouts = int(duration_sec * 2)  # 2 dropouts per second on average

    for _ in range(num_dropouts):
        start = np.random.randint(0, audio.shape[1] - int(sr * 0.1))
        length = np.random.randint(int(sr * 0.02), int(sr * 0.15))
        dropout_mask[start:start + length] *= 0.05

    audio = audio * dropout_mask * volume

    with AudioFile("temp_tape_mod.wav", 'w', sr, num_channels=2) as f:
        f.write(audio.astype(np.float32))

    # Heavy chorus for tape warble
    subprocess.run([
        "sox", "temp_tape_mod.wav", output_path,
        "chorus", "0.7", "0.9", "55", "0.4", "0.25", "2", "-t",
        "chorus", "0.7", "0.9", "45", "0.4", "0.25", "2", "-t"
    ], check=True, capture_output=True)

    for f in ["temp_tape_raw.wav", "temp_tape_mod.wav"]:
        if os.path.exists(f):
            os.remove(f)


def generate_static_storm(duration_sec, bpm, output_path, volume=0.35):
    """Rhythmic static bursts with resonance, sync'd to BPM"""
    beat_sec = 60 / bpm
    sixteenth = beat_sec / 4

    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_static_raw.wav",
        "synth", str(duration_sec), "whitenoise"
    ], check=True, capture_output=True)

    with AudioFile("temp_static_raw.wav") as f:
        audio = f.read(f.frames)
        sr = f.samplerate

    # Ensure stereo
    if len(audio.shape) == 1:
        audio = np.array([audio, audio])
    elif audio.shape[0] == 1:
        audio = np.vstack([audio, audio])

    t = np.linspace(0, duration_sec, audio.shape[1])

    # BPM-synced tremolo envelope
    sixteenth_phase = (t / sixteenth) % 1
    env = np.where(sixteenth_phase < 0.3, 1.0, 0.1)

    # Bandpass sweep over time
    center_freq = 1000 + 2000 * np.sin(2 * np.pi * 0.25 * t)

    audio = audio * env * volume

    with AudioFile("temp_static_env.wav", 'w', sr, num_channels=2) as f:
        f.write(audio.astype(np.float32))

    # Apply bandpass
    subprocess.run([
        "sox", "temp_static_env.wav", output_path,
        "bandpass", "2000", "1000"
    ], check=True, capture_output=True)

    for f in ["temp_static_raw.wav", "temp_static_env.wav"]:
        if os.path.exists(f):
            os.remove(f)


def generate_buffer_overflow(duration_sec, bpm, output_path, volume=0.35):
    """Audio glitching/repeating effect at 16th note divisions"""
    beat_sec = 60 / bpm
    sixteenth = beat_sec / 4

    # Generate source material
    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_buffer_src.wav",
        "synth", str(duration_sec), "pinknoise",
        "lowpass", "2000"
    ], check=True, capture_output=True)

    with AudioFile("temp_buffer_src.wav") as f:
        audio = f.read(f.frames)
        sr = f.samplerate

    # Ensure stereo
    if len(audio.shape) == 1:
        audio = np.array([audio, audio])
    elif audio.shape[0] == 1:
        audio = np.vstack([audio, audio])

    # Create stutter/repeat at 16th divisions
    np.random.seed(46)
    sixteenth_samples = int(sr * sixteenth)
    num_sixteenths = audio.shape[1] // sixteenth_samples

    output = np.zeros_like(audio)

    for i in range(num_sixteenths):
        start = i * sixteenth_samples
        end = min(start + sixteenth_samples, audio.shape[1])

        if np.random.random() < 0.4:
            # Repeat previous slice (buffer repeat glitch)
            if i > 0:
                prev_start = (i - 1) * sixteenth_samples
                prev_end = min(prev_start + sixteenth_samples, audio.shape[1])
                repeat_slice = audio[:, prev_start:prev_end]
                slice_len = min(end - start, repeat_slice.shape[1])
                output[:, start:start + slice_len] = repeat_slice[:, :slice_len]
            else:
                output[:, start:end] = audio[:, start:end]
        elif np.random.random() < 0.3:
            # Micro-stutter: repeat tiny section
            micro_len = sixteenth_samples // 8
            if end - start >= micro_len:
                micro = audio[:, start:start + micro_len]
                for j in range(0, end - start, micro_len):
                    slice_end = min(start + j + micro_len, end)
                    slice_len = slice_end - (start + j)
                    output[:, start + j:slice_end] = micro[:, :slice_len]
        else:
            output[:, start:end] = audio[:, start:end]

    output = output * volume

    with AudioFile(output_path, 'w', sr, num_channels=2) as f:
        f.write(output.astype(np.float32))

    if os.path.exists("temp_buffer_src.wav"):
        os.remove("temp_buffer_src.wav")


def generate_metal_scrape(duration_sec, bpm, output_path, volume=0.35):
    """Industrial metal-on-metal texture"""
    beat_sec = 60 / bpm

    # High filtered noise with resonance
    subprocess.run([
        "sox", "-n", "-r", "44100", "temp_scrape_raw.wav",
        "synth", str(duration_sec), "whitenoise",
        "bandpass", "4000", "500",
        "overdrive", "25", "0.5"
    ], check=True, capture_output=True)

    with AudioFile("temp_scrape_raw.wav") as f:
        audio = f.read(f.frames)
        sr = f.samplerate

    # Ensure stereo
    if len(audio.shape) == 1:
        audio = np.array([audio, audio])
    elif audio.shape[0] == 1:
        audio = np.vstack([audio, audio])

    t = np.linspace(0, duration_sec, audio.shape[1])

    # Rhythmic gating on beats
    beat_phase = (t / beat_sec) % 1
    env = np.where(beat_phase < 0.3, 1.0, 0.2)

    audio = audio * env * volume

    with AudioFile("temp_scrape_env.wav", 'w', sr, num_channels=2) as f:
        f.write(audio.astype(np.float32))

    board = Pedalboard([
        Distortion(drive_db=15),
        Reverb(room_size=0.4, wet_level=0.4),
    ])
    apply_pedalboard("temp_scrape_env.wav", output_path, board)

    for f in ["temp_scrape_raw.wav", "temp_scrape_env.wav"]:
        if os.path.exists(f):
            os.remove(f)


def generate_glitch_stutter(duration_sec, bpm, output_path, volume=0.4):
    """Rapid-fire micro-samples at 64th note divisions"""
    beat_sec = 60 / bpm
    sixtyfourth = beat_sec / 16  # 64th note

    samples = int(SAMPLE_RATE * duration_sec)
    sixtyfourth_samples = int(SAMPLE_RATE * sixtyfourth)

    audio = np.zeros(samples)

    np.random.seed(48)

    for i in range(samples // sixtyfourth_samples):
        start = i * sixtyfourth_samples
        end = min(start + sixtyfourth_samples, samples)

        if np.random.random() < 0.6:
            # Noise burst
            burst = np.random.randn(end - start)
            burst *= np.exp(-np.arange(end - start) / (sixtyfourth_samples * 0.3))

            # Random filter/pitch
            if np.random.random() < 0.5:
                # High pass character
                burst = np.diff(burst, prepend=0)

            audio[start:end] = burst * np.random.uniform(0.3, 1.0)

    audio = audio * volume
    save_audio(audio, "temp_stutter_raw.wav")

    board = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=500),
        Distortion(drive_db=8),
    ])
    apply_pedalboard("temp_stutter_raw.wav", output_path, board)

    if os.path.exists("temp_stutter_raw.wav"):
        os.remove("temp_stutter_raw.wav")


def generate_power_surge(duration_sec, bpm, output_path, volume=0.4):
    """Electrical hum spike with harmonic burst"""
    beat_sec = 60 / bpm
    bar_duration = beat_sec * 4

    samples = int(SAMPLE_RATE * duration_sec)
    t = np.linspace(0, duration_sec, samples)

    # Base hum (50/60Hz with harmonics)
    hum = np.sin(2 * np.pi * 50 * t)
    hum += 0.5 * np.sin(2 * np.pi * 100 * t)
    hum += 0.25 * np.sin(2 * np.pi * 150 * t)
    hum *= 0.2

    audio = hum.copy()

    # Surges at bar boundaries
    for bar in range(int(duration_sec / bar_duration)):
        surge_time = bar * bar_duration
        surge_start = int(surge_time * SAMPLE_RATE)
        surge_len = int(SAMPLE_RATE * 0.3)
        surge_end = min(surge_start + surge_len, samples)

        if surge_start < samples:
            t_surge = np.arange(surge_end - surge_start) / SAMPLE_RATE

            # Amplitude spike
            surge_env = 3 * np.exp(-t_surge * 10)

            # Add harmonic burst
            burst = np.sin(2 * np.pi * 50 * t_surge)
            burst += np.sin(2 * np.pi * 100 * t_surge)
            burst += np.sin(2 * np.pi * 200 * t_surge)
            burst += np.sin(2 * np.pi * 400 * t_surge) * 0.5

            audio[surge_start:surge_end] += burst * surge_env

    audio = audio * volume
    save_audio(audio, "temp_surge_raw.wav")

    board = Pedalboard([
        Distortion(drive_db=12),
        LowpassFilter(cutoff_frequency_hz=2000),
    ])
    apply_pedalboard("temp_surge_raw.wav", output_path, board)

    if os.path.exists("temp_surge_raw.wav"):
        os.remove("temp_surge_raw.wav")


def generate_subsonic_drop(duration_sec, bpm, output_path, volume=0.65):
    """Feel-it-in-your-chest sub drop at phrase boundaries"""
    beat_sec = 60 / bpm
    phrase_duration = beat_sec * 8  # 2 bars

    drop_duration = 1.5
    t = np.linspace(0, drop_duration, int(SAMPLE_RATE * drop_duration))

    # Start at 20Hz, pitch up to 60Hz
    freq = 20 + 40 * (1 - np.exp(-t * 1.5))
    phase = np.cumsum(2 * np.pi * freq / SAMPLE_RATE)

    drop = np.sin(phase)

    # Amplitude envelope: slow attack, long sustain
    env = np.minimum(t / 0.3, 1.0) * np.exp(-t * 0.3)
    drop = drop * env

    save_audio(drop, "temp_subdrop_raw.wav")

    board = Pedalboard([
        LowpassFilter(cutoff_frequency_hz=80),
        Compressor(threshold_db=-6, ratio=10),
    ])
    apply_pedalboard("temp_subdrop_raw.wav", "temp_subdrop_proc.wav", board)

    with AudioFile("temp_subdrop_proc.wav") as f:
        drop_audio = f.read(f.frames)
        sr = f.samplerate

    full_samples = int(sr * duration_sec)
    full_audio = np.zeros((2, full_samples))

    # Place at phrase boundaries
    for phrase in range(int(duration_sec / phrase_duration)):
        start = int(phrase * phrase_duration * sr)
        end = min(start + drop_audio.shape[1], full_samples)
        drop_len = end - start
        if drop_len > 0:
            full_audio[:, start:end] += drop_audio[:, :drop_len] * volume

    with AudioFile(output_path, 'w', sr, num_channels=2) as f:
        f.write(full_audio.astype(np.float32))

    for f in ["temp_subdrop_raw.wav", "temp_subdrop_proc.wav"]:
        if os.path.exists(f):
            os.remove(f)


# ============================================================
# CYBERPUNK SYNTH ELEMENTS - Atmosphere, Synth, Transition
# ============================================================

def generate_bass_drone(duration_sec, bpm, output_path, volume=0.3):
    """Deep continuous bass drone at 50Hz with subtle movement.
    Multi-oscillator sine drone with slight detune and LFO on volume for breathing effect.
    """
    t = np.linspace(0, duration_sec, int(SAMPLE_RATE * duration_sec))

    # Base frequency at 50Hz with slight detune for width
    freq1 = 50
    freq2 = 50.3  # Slight detune
    freq3 = 49.7  # Slight detune other direction

    # Three oscillators for thickness
    osc1 = np.sin(2 * np.pi * freq1 * t)
    osc2 = np.sin(2 * np.pi * freq2 * t) * 0.7
    osc3 = np.sin(2 * np.pi * freq3 * t) * 0.7

    drone = (osc1 + osc2 + osc3) / 2.4

    # LFO for breathing effect (slow volume modulation)
    lfo_freq = 0.15  # Very slow breathing
    lfo = 0.7 + 0.3 * np.sin(2 * np.pi * lfo_freq * t)
    drone = drone * lfo

    # Subtle pitch drift LFO
    pitch_lfo = np.sin(2 * np.pi * 0.05 * t) * 0.5
    drone += 0.15 * np.sin(2 * np.pi * (freq1 + pitch_lfo) * t)

    # Fade in/out envelope
    env = np.ones_like(t)
    fade_samples = int(SAMPLE_RATE * min(2.0, duration_sec * 0.1))
    if fade_samples > 0:
        env[:fade_samples] = np.linspace(0, 1, fade_samples)
        env[-fade_samples:] = np.linspace(1, 0, fade_samples)

    drone = drone * env * volume

    save_audio(drone, "temp_drone_raw.wav")

    board = Pedalboard([
        LowpassFilter(cutoff_frequency_hz=120),
        Compressor(threshold_db=-15, ratio=4),
    ])
    apply_pedalboard("temp_drone_raw.wav", output_path, board)

    if os.path.exists("temp_drone_raw.wav"):
        os.remove("temp_drone_raw.wav")


def generate_filter_sweep(duration_sec, bpm, output_path, direction='up', volume=0.35):
    """Filter sweep for transitions - sawtooth through opening/closing filter.
    Rich sawtooth at 60Hz with filter cutoff sweeping 100Hz to 2000Hz (up) or reverse (down).
    """
    t = np.linspace(0, duration_sec, int(SAMPLE_RATE * duration_sec))

    # Rich sawtooth at 60Hz
    freq = 60
    saw = 2 * (t * freq % 1) - 1

    # Add harmonics for richness
    saw += 0.5 * (2 * (t * freq * 2 % 1) - 1)  # 2nd harmonic
    saw += 0.25 * (2 * (t * freq * 3 % 1) - 1)  # 3rd harmonic
    saw = saw / 1.75  # Normalize

    # Filter sweep envelope
    if direction == 'up':
        cutoff = 100 + (2000 - 100) * (t / duration_sec)
    else:
        cutoff = 2000 - (2000 - 100) * (t / duration_sec)

    # Simulate filter sweep by applying time-varying lowpass
    # We'll do this in chunks for efficiency
    chunk_size = int(SAMPLE_RATE * 0.05)  # 50ms chunks
    filtered = np.zeros_like(saw)

    for i in range(0, len(saw), chunk_size):
        end = min(i + chunk_size, len(saw))
        chunk = saw[i:end]
        freq_at_chunk = cutoff[i]

        # Simple 1-pole lowpass approximation
        rc = 1 / (2 * np.pi * freq_at_chunk)
        dt = 1 / SAMPLE_RATE
        alpha = dt / (rc + dt)

        for j in range(1, len(chunk)):
            chunk[j] = chunk[j - 1] + alpha * (chunk[j] - chunk[j - 1])

        filtered[i:end] = chunk

    # Amplitude envelope
    env = np.ones_like(t)
    attack = int(SAMPLE_RATE * 0.1)
    release = int(SAMPLE_RATE * 0.2)
    if attack > 0:
        env[:attack] = np.linspace(0, 1, attack)
    if release > 0:
        env[-release:] = np.linspace(1, 0, release)

    filtered = filtered * env * volume

    save_audio(filtered, "temp_sweep_raw.wav")

    board = Pedalboard([
        Reverb(room_size=0.5, wet_level=0.3),
        Compressor(threshold_db=-10, ratio=3),
    ])
    apply_pedalboard("temp_sweep_raw.wav", output_path, board)

    if os.path.exists("temp_sweep_raw.wav"):
        os.remove("temp_sweep_raw.wav")


def generate_reese_bass(duration_sec, bpm, output_path, volume=0.3):
    """Phasing reese bass - two detuned saws with LFO modulation.
    Classic DnB reese sound with slow phasing for movement.
    """
    t = np.linspace(0, duration_sec, int(SAMPLE_RATE * duration_sec))

    # Base frequency (sub bass range)
    freq = 55  # A1

    # Two detuned sawtooths
    detune = 0.5  # Hz
    saw1 = 2 * (t * freq % 1) - 1
    saw2 = 2 * (t * (freq + detune) % 1) - 1

    # LFO modulates the mix/phase relationship
    lfo_freq = 0.3  # Slow phasing
    lfo = np.sin(2 * np.pi * lfo_freq * t)

    # Mix with LFO-controlled balance
    mix = 0.5 + 0.3 * lfo
    reese = saw1 * mix + saw2 * (1 - mix)

    # Add sub layer for weight
    sub = np.sin(2 * np.pi * freq * t) * 0.5
    reese = (reese + sub) / 1.5

    # Envelope
    env = np.ones_like(t)
    fade_samples = int(SAMPLE_RATE * min(0.5, duration_sec * 0.05))
    if fade_samples > 0:
        env[:fade_samples] = np.linspace(0, 1, fade_samples)
        env[-fade_samples:] = np.linspace(1, 0, fade_samples)

    reese = reese * env * volume

    save_audio(reese, "temp_reese_raw.wav")

    board = Pedalboard([
        LowpassFilter(cutoff_frequency_hz=300),
        Distortion(drive_db=8),
        Compressor(threshold_db=-12, ratio=6),
    ])
    apply_pedalboard("temp_reese_raw.wav", output_path, board)

    if os.path.exists("temp_reese_raw.wav"):
        os.remove("temp_reese_raw.wav")


def generate_minor_chord_pad(duration_sec, bpm, output_path, volume=0.2):
    """Minor chord pad (A minor: A, C, E) with envelope.
    Triangle waves for soft character with attack/release envelope.
    """
    t = np.linspace(0, duration_sec, int(SAMPLE_RATE * duration_sec))

    # A minor chord: A2=110Hz, C3=130.81Hz, E3=164.81Hz
    freqs = [110, 130.81, 164.81]

    pad = np.zeros_like(t)
    for freq in freqs:
        # Triangle wave (softer than saw)
        phase = (t * freq) % 1
        triangle = 2 * np.abs(2 * phase - 1) - 1
        pad += triangle / len(freqs)

    # Slow LFO for subtle movement
    lfo = 0.85 + 0.15 * np.sin(2 * np.pi * 0.2 * t)
    pad = pad * lfo

    # ADSR-style envelope
    attack_time = min(1.0, duration_sec * 0.15)
    release_time = min(1.5, duration_sec * 0.2)

    attack_samples = int(SAMPLE_RATE * attack_time)
    release_samples = int(SAMPLE_RATE * release_time)

    env = np.ones_like(t)
    if attack_samples > 0:
        env[:attack_samples] = np.linspace(0, 1, attack_samples) ** 0.5  # Curved attack
    if release_samples > 0:
        env[-release_samples:] = np.linspace(1, 0, release_samples) ** 2  # Curved release

    pad = pad * env * volume

    save_audio(pad, "temp_pad_raw.wav")

    board = Pedalboard([
        Reverb(room_size=0.8, damping=0.4, wet_level=0.5),
        LowpassFilter(cutoff_frequency_hz=2500),
        HighpassFilter(cutoff_frequency_hz=80),
    ])
    apply_pedalboard("temp_pad_raw.wav", output_path, board)

    if os.path.exists("temp_pad_raw.wav"):
        os.remove("temp_pad_raw.wav")


def generate_doom_pad(duration_sec, bpm, output_path, volume=0.2):
    """Heavy doom pad with distortion and LFO.
    Low minor chord with soft clipping and volume LFO for breathing.
    """
    t = np.linspace(0, duration_sec, int(SAMPLE_RATE * duration_sec))

    # Lower doom chord: A1=55Hz, C2=65.41Hz, E2=82.41Hz
    freqs = [55, 65.41, 82.41]

    pad = np.zeros_like(t)
    for freq in freqs:
        # Sawtooth for aggressive character
        saw = 2 * (t * freq % 1) - 1
        pad += saw / len(freqs)

    # Add 5th for power (E1 = 41.2Hz)
    pad += 0.3 * np.sin(2 * np.pi * 41.2 * t)

    # Soft clipping / saturation
    pad = np.tanh(pad * 2) * 0.8

    # Volume LFO for breathing/pulsing
    lfo_freq = bpm / 60 / 4  # Quarter note pulse
    lfo = 0.6 + 0.4 * (np.sin(2 * np.pi * lfo_freq * t) * 0.5 + 0.5)
    pad = pad * lfo

    # Envelope
    env = np.ones_like(t)
    attack = int(SAMPLE_RATE * min(0.8, duration_sec * 0.1))
    release = int(SAMPLE_RATE * min(1.0, duration_sec * 0.15))
    if attack > 0:
        env[:attack] = np.linspace(0, 1, attack)
    if release > 0:
        env[-release:] = np.linspace(1, 0, release)

    pad = pad * env * volume

    save_audio(pad, "temp_doom_raw.wav")

    board = Pedalboard([
        Distortion(drive_db=10),
        LowpassFilter(cutoff_frequency_hz=500),
        Reverb(room_size=0.9, damping=0.2, wet_level=0.4),
        Compressor(threshold_db=-15, ratio=4),
    ])
    apply_pedalboard("temp_doom_raw.wav", output_path, board)

    if os.path.exists("temp_doom_raw.wav"):
        os.remove("temp_doom_raw.wav")


# Element generator mapping
ELEMENT_GENERATORS = {
    # Original elements
    'gabber_kick': generate_gabber_kick,
    'machine_pulse': generate_machine_pulse,
    'industrial_grind': generate_industrial_grind,
    'dystopia_pad': generate_dystopia_pad,
    'pump_grind': generate_pump_grind,
    'acid_crawl': generate_acid_crawl,
    'cyberpunk_stab': generate_cyberpunk_stab,
    'glitch_percussion': generate_glitch_percussion,
    'dark_riser': generate_dark_riser,
    'sub_terror': generate_sub_terror,
    'noise_wall': generate_noise_wall,
    # NEW Foundation (2)
    'bitcrushed_kick': generate_bitcrushed_kick,
    'distorted_808': generate_distorted_808,
    # NEW Texture (4)
    'digital_decay': generate_digital_decay,
    'corrupted_tape': generate_corrupted_tape,
    'static_storm': generate_static_storm,
    'buffer_overflow': generate_buffer_overflow,
    # NEW Accent (3)
    'metal_scrape': generate_metal_scrape,
    'glitch_stutter': generate_glitch_stutter,
    'power_surge': generate_power_surge,
    # NEW Impact (1)
    'subsonic_drop': generate_subsonic_drop,
    # CYBERPUNK SYNTH ELEMENTS
    # Atmosphere
    'bass_drone': generate_bass_drone,
    # Synth
    'reese_bass': generate_reese_bass,
    'minor_chord_pad': generate_minor_chord_pad,
    'doom_pad': generate_doom_pad,
    # Transition
    'filter_sweep_up': lambda d, b, o, v=0.35: generate_filter_sweep(d, b, o, 'up', v),
    'filter_sweep_down': lambda d, b, o, v=0.35: generate_filter_sweep(d, b, o, 'down', v),
}


def generate_industrial_layer(elements, duration_sec, bpm, output_path, work_dir="."):
    """
    Generate combined industrial layer from selected elements.

    Args:
        elements: List of element names to include
        duration_sec: Duration in seconds
        bpm: Beats per minute
        output_path: Where to save the combined layer
        work_dir: Working directory for temp files

    Returns:
        Path to generated file
    """
    if not elements:
        # Generate silence if no elements
        subprocess.run([
            "sox", "-n", "-r", "44100", output_path,
            "trim", "0", str(duration_sec)
        ], check=True, capture_output=True)
        return output_path

    original_dir = os.getcwd()
    try:
        os.chdir(work_dir)

        element_files = []
        for i, element in enumerate(elements):
            if element in ELEMENT_GENERATORS:
                elem_path = f"temp_ind_elem_{i}_{element}.wav"
                try:
                    ELEMENT_GENERATORS[element](duration_sec, bpm, elem_path)
                    element_files.append(elem_path)
                except Exception as e:
                    print(f"  Warning: Failed to generate {element}: {e}")

        if not element_files:
            subprocess.run([
                "sox", "-n", "-r", "44100", output_path,
                "trim", "0", str(duration_sec)
            ], check=True, capture_output=True)
            return output_path

        if len(element_files) == 1:
            subprocess.run([
                "sox", element_files[0], output_path
            ], check=True, capture_output=True)
        else:
            # Mix all elements together
            inputs = []
            filter_parts = []
            labels = []

            for i, elem_file in enumerate(element_files):
                inputs.extend(["-i", elem_file])
                label = f"e{i}"
                # Reduce volume per element to prevent clipping when mixing many
                vol = 0.8 / (len(element_files) ** 0.5)
                filter_parts.append(f"[{i}:a]volume={vol}[{label}]")
                labels.append(f"[{label}]")

            mix_inputs = "".join(labels)
            filter_parts.append(f"{mix_inputs}amix=inputs={len(element_files)}:duration=longest[out]")

            cmd = [
                "ffmpeg", "-y", *inputs,
                "-filter_complex", ";".join(filter_parts),
                "-map", "[out]",
                "-ar", "44100",
                output_path
            ]

            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                print(f"  FFmpeg mix error: {result.stderr[:200]}")
                # Fallback: just use first element
                subprocess.run([
                    "sox", element_files[0], output_path
                ], check=True, capture_output=True)

        # Cleanup temp files
        for f in element_files:
            if os.path.exists(f):
                os.remove(f)

        return output_path

    finally:
        os.chdir(original_dir)
