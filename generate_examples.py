#!/usr/bin/env python3
"""
Generate 16 audio examples demonstrating different synth integration approaches.
Each example is ~30 seconds with kick beat + atmospheric elements.
"""

import numpy as np
import subprocess
import os

SAMPLE_RATE = 44100
BPM = 132
BEAT_SEC = 60 / BPM
DURATION = 30  # seconds
OUTPUT_DIR = "audio_examples"

def save_wav(samples, filename):
    """Save numpy array as WAV file"""
    # Normalize to prevent clipping
    samples = samples / (np.max(np.abs(samples)) + 0.001)
    samples = (samples * 32767).astype(np.int16)

    import wave
    with wave.open(filename, 'w') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(samples.tobytes())

def generate_kick_pattern(duration_sec):
    """Generate basic kick pattern at 132 BPM"""
    total_samples = int(duration_sec * SAMPLE_RATE)
    output = np.zeros(total_samples)

    beat_samples = int(BEAT_SEC * SAMPLE_RATE)
    kick_duration = int(0.1 * SAMPLE_RATE)

    for beat in range(int(duration_sec / BEAT_SEC)):
        start = beat * beat_samples
        if start + kick_duration > total_samples:
            break

        t = np.linspace(0, 0.1, kick_duration)
        # Kick: sine wave with pitch drop
        freq = 150 * np.exp(-t * 30) + 40
        kick = np.sin(2 * np.pi * freq * t) * np.exp(-t * 25) * 0.6

        end = min(start + kick_duration, total_samples)
        output[start:end] += kick[:end-start]

    return output

def generate_bass_drone(duration_sec, freq=50, filter_env=None, volume=0.3):
    """Generate deep bass drone with optional filter envelope"""
    total_samples = int(duration_sec * SAMPLE_RATE)
    t = np.linspace(0, duration_sec, total_samples)

    # Multi-oscillator for richness
    drone = np.sin(2 * np.pi * freq * t) * 0.6
    drone += np.sin(2 * np.pi * (freq * 1.01) * t) * 0.3  # slight detune
    drone += np.sin(2 * np.pi * (freq * 2) * t) * 0.1  # octave

    # Apply filter envelope if provided
    if filter_env is not None:
        # Simple lowpass via moving average (crude but effective)
        cutoff_samples = (filter_env * 0.01 * SAMPLE_RATE).astype(int)
        cutoff_samples = np.clip(cutoff_samples, 1, 500)
        # Interpolate filter
        filtered = np.zeros_like(drone)
        for i in range(len(drone)):
            window = cutoff_samples[i]
            start = max(0, i - window)
            filtered[i] = np.mean(drone[start:i+1])
        drone = filtered

    return drone * volume

def generate_saw_drone(duration_sec, freq=55, volume=0.2):
    """Generate sawtooth drone"""
    total_samples = int(duration_sec * SAMPLE_RATE)
    t = np.linspace(0, duration_sec, total_samples)

    # Sawtooth wave
    phase = (t * freq) % 1
    saw = 2 * phase - 1

    # Add detuned layer
    phase2 = (t * freq * 1.008) % 1
    saw += 2 * phase2 - 1

    return saw * volume * 0.5

def simple_lowpass(signal, cutoff_ratio):
    """Simple one-pole lowpass filter"""
    alpha = cutoff_ratio
    output = np.zeros_like(signal)
    output[0] = signal[0]
    for i in range(1, len(signal)):
        output[i] = alpha * signal[i] + (1 - alpha) * output[i-1]
    return output

def generate_filter_sweep(duration_sec, direction='up', volume=0.4):
    """Generate filter sweep sound"""
    total_samples = int(duration_sec * SAMPLE_RATE)
    t = np.linspace(0, duration_sec, total_samples)

    # Rich sawtooth
    freq = 60
    phase = (t * freq) % 1
    signal = 2 * phase - 1
    phase2 = (t * freq * 2.01) % 1
    signal += (2 * phase2 - 1) * 0.5

    # Filter envelope (0.01 = very closed, 0.5 = open)
    if direction == 'up':
        filter_env = 0.02 + 0.4 * (t / duration_sec) ** 1.5
    else:
        filter_env = 0.42 - 0.4 * (t / duration_sec) ** 1.5

    # Apply time-varying filter by chunks
    chunk_size = int(SAMPLE_RATE * 0.02)  # 20ms chunks
    filtered = np.zeros_like(signal)

    for i in range(0, len(signal), chunk_size):
        chunk_end = min(i + chunk_size, len(signal))
        chunk = signal[i:chunk_end]
        mid_idx = min(i + chunk_size//2, len(filter_env)-1)
        alpha = filter_env[mid_idx]
        filtered[i:chunk_end] = simple_lowpass(chunk, alpha)

    return filtered * volume

def generate_minor_chord(duration_sec, root=110, volume=0.25):
    """Generate minor chord pad"""
    total_samples = int(duration_sec * SAMPLE_RATE)
    t = np.linspace(0, duration_sec, total_samples)

    # A minor: A, C, E
    freqs = [root, root * 1.189, root * 1.498]  # minor third, perfect fifth

    chord = np.zeros(total_samples)
    for f in freqs:
        # Triangle wave for softer sound
        phase = (t * f) % 1
        wave = 2 * np.abs(2 * phase - 1) - 1
        chord += wave

    # Envelope
    attack = int(0.3 * SAMPLE_RATE)
    release = int(0.5 * SAMPLE_RATE)
    env = np.ones(total_samples)
    env[:attack] = np.linspace(0, 1, attack)
    env[-release:] = np.linspace(1, 0, release)

    return chord * env * volume / 3

def generate_reese_bass(duration_sec, freq=55, volume=0.3):
    """Generate phasing reese bass"""
    total_samples = int(duration_sec * SAMPLE_RATE)
    t = np.linspace(0, duration_sec, total_samples)

    # Two detuned saws that phase against each other
    lfo = np.sin(2 * np.pi * 0.5 * t) * 2  # slow LFO

    phase1 = (t * freq) % 1
    phase2 = (t * (freq + lfo)) % 1

    reese = (2 * phase1 - 1) + (2 * phase2 - 1)

    # Simple lowpass
    reese = simple_lowpass(reese, 0.15)

    return reese * volume * 0.5

def generate_doom_pad(duration_sec, volume=0.2):
    """Generate heavy doom pad"""
    total_samples = int(duration_sec * SAMPLE_RATE)
    t = np.linspace(0, duration_sec, total_samples)

    # Low minor chord with distortion
    freqs = [55, 65.4, 82.4]  # A1, C2, E2

    pad = np.zeros(total_samples)
    for f in freqs:
        phase = (t * f) % 1
        pad += 2 * phase - 1

    # Soft distortion
    pad = np.tanh(pad * 1.5)

    # LFO volume modulation
    lfo = 0.7 + 0.3 * np.sin(2 * np.pi * 0.3 * t)
    pad *= lfo

    # Simple lowpass
    pad = simple_lowpass(pad, 0.1)

    return pad * volume

def intensity_envelope(duration_sec, style='linear'):
    """Generate intensity envelope (0-1) over duration"""
    total_samples = int(duration_sec * SAMPLE_RATE)
    t = np.linspace(0, 1, total_samples)

    if style == 'linear':
        # Linear rise then fall
        env = np.where(t < 0.7, t / 0.7, 1 - (t - 0.7) / 0.3)
    elif style == 'exponential':
        env = np.where(t < 0.7, (t / 0.7) ** 2, 1 - ((t - 0.7) / 0.3) ** 0.5)
    elif style == 'breathing':
        # Multiple cycles
        env = 0.3 + 0.7 * (0.5 + 0.5 * np.sin(2 * np.pi * t * 3 - np.pi/2))
    elif style == 'step':
        # Step increases at milestones
        env = np.zeros(total_samples)
        env[t > 0.25] = 0.4
        env[t > 0.5] = 0.7
        env[t > 0.75] = 1.0
        env[t > 0.9] = 0.3
    else:
        env = np.ones(total_samples)

    return env

def mix_and_export(layers, filename, normalize=True):
    """Mix layers and export as MP3"""
    # Find max length
    max_len = max(len(l) for l in layers)

    # Pad and sum
    mixed = np.zeros(max_len)
    for layer in layers:
        padded = np.zeros(max_len)
        padded[:len(layer)] = layer
        mixed += padded

    if normalize:
        mixed = mixed / (np.max(np.abs(mixed)) + 0.001) * 0.9

    # Save as WAV first
    wav_path = filename.replace('.mp3', '.wav')
    save_wav(mixed, wav_path)

    # Convert to MP3
    subprocess.run([
        'ffmpeg', '-y', '-i', wav_path,
        '-codec:a', 'libmp3lame', '-b:a', '192k',
        filename
    ], capture_output=True)

    # Cleanup WAV
    os.remove(wav_path)
    print(f"  Generated: {filename}")

# ============================================
# APPROACH A: Continuous Atmosphere Layer
# ============================================

def approach_a_minimal():
    """Just drone"""
    kick = generate_kick_pattern(DURATION)
    env = intensity_envelope(DURATION, 'linear')
    filter_env = 100 + 400 * env
    drone = generate_bass_drone(DURATION, freq=50, volume=0.35)
    mix_and_export([kick, drone], f"{OUTPUT_DIR}/approach_a_minimal.mp3")

def approach_a_sweeps():
    """Drone + filter sweeps"""
    kick = generate_kick_pattern(DURATION)
    drone = generate_bass_drone(DURATION, freq=50, volume=0.3)

    # Add sweep at 10s and 20s
    sweep1 = np.zeros(int(DURATION * SAMPLE_RATE))
    sweep2 = np.zeros(int(DURATION * SAMPLE_RATE))

    s1 = generate_filter_sweep(3, 'up', 0.3)
    s2 = generate_filter_sweep(3, 'up', 0.35)

    start1 = int(10 * SAMPLE_RATE)
    start2 = int(20 * SAMPLE_RATE)
    sweep1[start1:start1+len(s1)] = s1
    sweep2[start2:start2+len(s2)] = s2

    mix_and_export([kick, drone, sweep1, sweep2], f"{OUTPUT_DIR}/approach_a_sweeps.mp3")

def approach_a_chords():
    """Drone + chords"""
    kick = generate_kick_pattern(DURATION)
    drone = generate_bass_drone(DURATION, freq=50, volume=0.25)

    # Chord swells
    env = intensity_envelope(DURATION, 'linear')
    chord = generate_minor_chord(DURATION, root=110, volume=0.2) * env

    mix_and_export([kick, drone, chord], f"{OUTPUT_DIR}/approach_a_chords.mp3")

def approach_a_full():
    """Full texture: drone + sweeps + chords"""
    kick = generate_kick_pattern(DURATION)
    drone = generate_bass_drone(DURATION, freq=50, volume=0.25)

    env = intensity_envelope(DURATION, 'linear')
    chord = generate_minor_chord(DURATION, root=110, volume=0.15) * env
    saw = generate_saw_drone(DURATION, freq=55, volume=0.15) * env

    # Sweep at peak
    sweep = np.zeros(int(DURATION * SAMPLE_RATE))
    s = generate_filter_sweep(4, 'up', 0.25)
    start = int(18 * SAMPLE_RATE)
    sweep[start:start+len(s)] = s

    mix_and_export([kick, drone, chord, saw, sweep], f"{OUTPUT_DIR}/approach_a_full.mp3")

# ============================================
# APPROACH B: Per-Exercise Micro-Arcs
# ============================================

def approach_b_slow():
    """Slow filter movement (one arc over 30s)"""
    kick = generate_kick_pattern(DURATION)

    # Slow filter opening and closing
    env = intensity_envelope(DURATION, 'linear')
    total_samples = int(DURATION * SAMPLE_RATE)
    filter_env = 100 + 800 * env

    drone = generate_bass_drone(DURATION, freq=55, filter_env=filter_env, volume=0.35)
    saw = generate_saw_drone(DURATION, freq=55, volume=0.2) * env

    mix_and_export([kick, drone, saw], f"{OUTPUT_DIR}/approach_b_slow.mp3")

def approach_b_fast():
    """Fast filter movement (3 arcs in 30s)"""
    kick = generate_kick_pattern(DURATION)

    env = intensity_envelope(DURATION, 'breathing')
    total_samples = int(DURATION * SAMPLE_RATE)

    drone = generate_bass_drone(DURATION, freq=55, volume=0.3)
    saw = generate_saw_drone(DURATION, freq=55, volume=0.25) * env

    mix_and_export([kick, drone, saw], f"{OUTPUT_DIR}/approach_b_fast.mp3")

def approach_b_aggressive():
    """Aggressive with distortion"""
    kick = generate_kick_pattern(DURATION)

    env = intensity_envelope(DURATION, 'breathing')

    # Heavier elements
    drone = generate_bass_drone(DURATION, freq=50, volume=0.3)
    reese = generate_reese_bass(DURATION, freq=55, volume=0.35) * env

    # Add distorted layer
    total_samples = int(DURATION * SAMPLE_RATE)
    t = np.linspace(0, DURATION, total_samples)
    dist = np.sin(2 * np.pi * 55 * t) * env
    dist = np.tanh(dist * 3) * 0.2

    mix_and_export([kick, drone, reese, dist], f"{OUTPUT_DIR}/approach_b_aggressive.mp3")

def approach_b_subtle():
    """Subtle, minimal movement"""
    kick = generate_kick_pattern(DURATION)

    env = intensity_envelope(DURATION, 'breathing')
    env = 0.3 + 0.3 * env  # Compress range

    drone = generate_bass_drone(DURATION, freq=55, volume=0.25)
    chord = generate_minor_chord(DURATION, root=110, volume=0.1) * env

    mix_and_export([kick, drone, chord], f"{OUTPUT_DIR}/approach_b_subtle.mp3")

# ============================================
# APPROACH C: Milestone Sweeps + Layered Drones
# ============================================

def approach_c_sub():
    """Sub-heavy (feel more than hear)"""
    kick = generate_kick_pattern(DURATION)

    # Deep sub
    total_samples = int(DURATION * SAMPLE_RATE)
    t = np.linspace(0, DURATION, total_samples)
    sub = np.sin(2 * np.pi * 35 * t) * 0.4

    # Milestone sweeps
    env = intensity_envelope(DURATION, 'step')
    sweep_layer = np.zeros(total_samples)

    for milestone in [7.5, 15, 22.5]:
        s = generate_filter_sweep(2, 'up', 0.25)
        start = int(milestone * SAMPLE_RATE)
        end = min(start + len(s), total_samples)
        sweep_layer[start:end] += s[:end-start]

    mix_and_export([kick, sub, sweep_layer], f"{OUTPUT_DIR}/approach_c_sub.mp3")

def approach_c_mid():
    """Mid-focused (more audible)"""
    kick = generate_kick_pattern(DURATION)

    env = intensity_envelope(DURATION, 'step')

    # Mid-range drone that layers in
    drone = generate_bass_drone(DURATION, freq=80, volume=0.25)
    saw = generate_saw_drone(DURATION, freq=110, volume=0.2) * env

    # Sweeps at milestones
    total_samples = int(DURATION * SAMPLE_RATE)
    sweep_layer = np.zeros(total_samples)

    for milestone in [7.5, 15, 22.5]:
        s = generate_filter_sweep(2.5, 'up', 0.3)
        start = int(milestone * SAMPLE_RATE)
        end = min(start + len(s), total_samples)
        sweep_layer[start:end] += s[:end-start]

    mix_and_export([kick, drone, saw, sweep_layer], f"{OUTPUT_DIR}/approach_c_mid.mp3")

def approach_c_full():
    """Full-range (all frequencies)"""
    kick = generate_kick_pattern(DURATION)

    env = intensity_envelope(DURATION, 'step')

    # Multiple layers
    sub = generate_bass_drone(DURATION, freq=40, volume=0.2)
    mid = generate_bass_drone(DURATION, freq=80, volume=0.15) * env
    chord = generate_minor_chord(DURATION, root=110, volume=0.15) * env

    # Sweeps
    total_samples = int(DURATION * SAMPLE_RATE)
    sweep_layer = np.zeros(total_samples)

    for i, milestone in enumerate([7.5, 15, 22.5]):
        intensity = (i + 1) / 3
        s = generate_filter_sweep(3, 'up', 0.2 + 0.15 * intensity)
        start = int(milestone * SAMPLE_RATE)
        end = min(start + len(s), total_samples)
        sweep_layer[start:end] += s[:end-start]

    mix_and_export([kick, sub, mid, chord, sweep_layer], f"{OUTPUT_DIR}/approach_c_full.mp3")

def approach_c_sparse():
    """Sparse layers (minimalist)"""
    kick = generate_kick_pattern(DURATION)

    # Just sub + one big sweep at 75%
    total_samples = int(DURATION * SAMPLE_RATE)
    t = np.linspace(0, DURATION, total_samples)
    sub = np.sin(2 * np.pi * 45 * t) * 0.3

    sweep = np.zeros(total_samples)
    s = generate_filter_sweep(5, 'up', 0.4)
    start = int(20 * SAMPLE_RATE)
    end = min(start + len(s), total_samples)
    sweep[start:end] = s[:end-start]

    mix_and_export([kick, sub, sweep], f"{OUTPUT_DIR}/approach_c_sparse.mp3")

# ============================================
# APPROACH D: Hybrid (Atmosphere + Reactive)
# ============================================

def approach_d_drone():
    """Drone emphasis"""
    kick = generate_kick_pattern(DURATION)

    # Strong continuous drone
    drone = generate_bass_drone(DURATION, freq=50, volume=0.35)

    # Reactive layer that follows intensity
    env = intensity_envelope(DURATION, 'linear')
    reactive = generate_saw_drone(DURATION, freq=55, volume=0.15) * env

    mix_and_export([kick, drone, reactive], f"{OUTPUT_DIR}/approach_d_drone.mp3")

def approach_d_reactive():
    """Reactive emphasis"""
    kick = generate_kick_pattern(DURATION)

    # Subtle continuous drone
    drone = generate_bass_drone(DURATION, freq=50, volume=0.2)

    # Strong reactive elements
    env = intensity_envelope(DURATION, 'linear')
    reese = generate_reese_bass(DURATION, freq=55, volume=0.3) * env
    chord = generate_minor_chord(DURATION, root=110, volume=0.2) * env

    # Transition sweeps
    total_samples = int(DURATION * SAMPLE_RATE)
    sweeps = np.zeros(total_samples)

    for t in [5, 15, 25]:
        s = generate_filter_sweep(2, 'up', 0.2)
        start = int(t * SAMPLE_RATE)
        end = min(start + len(s), total_samples)
        sweeps[start:end] += s[:end-start]

    mix_and_export([kick, drone, reese, chord, sweeps], f"{OUTPUT_DIR}/approach_d_reactive.mp3")

def approach_d_balanced():
    """Balanced drone + reactive"""
    kick = generate_kick_pattern(DURATION)

    # Medium drone
    drone = generate_bass_drone(DURATION, freq=50, volume=0.25)

    # Medium reactive
    env = intensity_envelope(DURATION, 'linear')
    saw = generate_saw_drone(DURATION, freq=55, volume=0.2) * env
    chord = generate_minor_chord(DURATION, root=110, volume=0.15) * env

    # Rest period doom swells (simulated)
    doom = generate_doom_pad(DURATION, volume=0.15)
    rest_env = np.where(env < 0.3, 1, 0)  # Only during "rest" moments
    doom *= rest_env

    mix_and_export([kick, drone, saw, chord, doom], f"{OUTPUT_DIR}/approach_d_balanced.mp3")

def approach_d_intense():
    """Maximum intensity version"""
    kick = generate_kick_pattern(DURATION)

    # Full stack
    drone = generate_bass_drone(DURATION, freq=45, volume=0.25)

    env = intensity_envelope(DURATION, 'exponential')
    reese = generate_reese_bass(DURATION, freq=55, volume=0.3) * env
    saw = generate_saw_drone(DURATION, freq=55, volume=0.2) * env
    doom = generate_doom_pad(DURATION, volume=0.2) * env

    # Multiple sweeps
    total_samples = int(DURATION * SAMPLE_RATE)
    sweeps = np.zeros(total_samples)

    for t in [8, 16, 22]:
        s = generate_filter_sweep(3, 'up', 0.3)
        start = int(t * SAMPLE_RATE)
        end = min(start + len(s), total_samples)
        sweeps[start:end] += s[:end-start]

    mix_and_export([kick, drone, reese, saw, doom, sweeps], f"{OUTPUT_DIR}/approach_d_intense.mp3")

# ============================================
# MAIN
# ============================================

if __name__ == "__main__":
    print("Generating 16 audio examples...")
    print()

    print("Approach A: Continuous Atmosphere Layer")
    approach_a_minimal()
    approach_a_sweeps()
    approach_a_chords()
    approach_a_full()

    print()
    print("Approach B: Per-Exercise Micro-Arcs")
    approach_b_slow()
    approach_b_fast()
    approach_b_aggressive()
    approach_b_subtle()

    print()
    print("Approach C: Milestone Sweeps + Layered Drones")
    approach_c_sub()
    approach_c_mid()
    approach_c_full()
    approach_c_sparse()

    print()
    print("Approach D: Hybrid (Atmosphere + Reactive)")
    approach_d_drone()
    approach_d_reactive()
    approach_d_balanced()
    approach_d_intense()

    print()
    print("Done! 16 examples in audio_examples/")
