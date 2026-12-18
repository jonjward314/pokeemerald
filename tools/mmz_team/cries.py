#!/usr/bin/env python3
"""Synthesises the cries of the five new android Pokemon as 8-bit mono
10512 Hz WAVs (like the other cries) plus 44.1 kHz previews.

Usage: python3 tools/mmz_team/cries.py [preview-dir]
Writes sound/direct_sound_samples/cries/<name>.wav.
"""
import os, sys, wave
import numpy as np

SR = 10512
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def make(dur, seed, layers):
    t = np.arange(int(SR * dur)) / SR
    rng = np.random.default_rng(seed)

    def interp(pts):
        xs, ys = zip(*pts)
        return np.interp(t, xs, ys)

    sig = np.zeros_like(t)
    for kind, freq, env, amp, extra in layers:
        f = interp(freq)
        if extra.get('vib'):
            f = f * (1 + extra['vib'] * np.sin(2 * np.pi * extra.get('vibf', 16) * t))
        ph = 2 * np.pi * np.cumsum(f) / SR
        if kind == 'square':
            w = 0.6 * np.sign(np.sin(ph)) + 0.4 * np.sin(2 * ph)
        elif kind == 'saw':
            w = 2 * ((ph / (2 * np.pi)) % 1) - 1
        elif kind == 'sine':
            w = np.sin(ph) + 0.3 * np.sin(3 * ph)
        else:  # filtered noise
            n = rng.uniform(-1, 1, len(t))
            k = extra.get('smooth', 4)
            w = np.convolve(n, np.ones(k) / k, 'same')
        sig += amp * w * interp(env)
    sig = np.round(sig * 10) / 10  # slight bit-crush for a robotic edge
    sig /= np.max(np.abs(sig)) / 0.92
    sig *= np.minimum(1, (len(t) - np.arange(len(t))) / (0.02 * SR))
    return sig


CRIES = {
    # wind gust and a bright two-note whistle
    'verdagale': (0.70, 1, [
        ('noise', [(0, 0), (0.7, 0)], [(0, 0), (0.05, 1), (0.3, 0.5), (0.7, 0)], 0.6, {'smooth': 3}),
        ('square', [(0, 700), (0.12, 900), (0.2, 820), (0.26, 1100), (0.55, 1050), (0.7, 900)],
         [(0, 0), (0.04, 0.8), (0.18, 0.6), (0.21, 0.1), (0.24, 1), (0.6, 0.6), (0.7, 0)], 0.7, {'vib': 0.03, 'vibf': 20}),
    ]),
    # low roaring engine and a crackle of fire
    'cinderfist': (0.85, 2, [
        ('saw', [(0, 80), (0.15, 150), (0.5, 120), (0.85, 70)], [(0, 0), (0.05, 1), (0.6, 0.8), (0.85, 0)], 0.9, {'vib': 0.05, 'vibf': 9}),
        ('noise', [(0, 0), (0.85, 0)], [(0, 0), (0.08, 0.9), (0.4, 0.4), (0.85, 0)], 0.5, {'smooth': 2}),
        ('square', [(0, 300), (0.2, 380), (0.5, 330), (0.85, 260)], [(0, 0), (0.1, 0), (0.15, 0.8), (0.7, 0.6), (0.85, 0)], 0.5, {}),
    ]),
    # cold ringing chime that falls like dripping water
    'glacilance': (0.80, 3, [
        ('sine', [(0, 1400), (0.1, 1300), (0.35, 1000), (0.8, 760)], [(0, 0), (0.02, 1), (0.4, 0.6), (0.8, 0)], 0.8, {'vib': 0.02, 'vibf': 12}),
        ('square', [(0, 520), (0.15, 600), (0.4, 560), (0.8, 480)], [(0, 0), (0.08, 0.6), (0.5, 0.5), (0.8, 0)], 0.5, {'vib': 0.04, 'vibf': 7}),
        ('noise', [(0, 0), (0.8, 0)], [(0, 0.6), (0.06, 0), (0.8, 0)], 0.3, {'smooth': 1}),
    ]),
    # hushed whisper sliding down into a ghostly hum
    'duskunai': (0.75, 4, [
        ('noise', [(0, 0), (0.75, 0)], [(0, 0), (0.03, 0.9), (0.15, 0.2), (0.75, 0)], 0.6, {'smooth': 6}),
        ('sine', [(0, 900), (0.2, 600), (0.5, 420), (0.75, 300)], [(0, 0), (0.08, 0.2), (0.2, 0.9), (0.6, 0.6), (0.75, 0)], 0.9, {'vib': 0.06, 'vibf': 6}),
    ]),
    # regal three-note digital fanfare over a deep hum
    'replix': (0.90, 5, [
        ('saw', [(0, 110), (0.9, 110)], [(0, 0), (0.05, 0.7), (0.7, 0.5), (0.9, 0)], 0.6, {}),
        ('square', [(0, 520), (0.14, 520), (0.16, 660), (0.32, 660), (0.34, 880), (0.9, 840)],
         [(0, 0), (0.03, 0.9), (0.13, 0.7), (0.15, 0.2), (0.17, 0.9), (0.31, 0.7), (0.33, 0.2), (0.36, 1), (0.75, 0.7), (0.9, 0)], 0.8, {'vib': 0.025, 'vibf': 14}),
    ]),
}


def write8(path, s):
    w = wave.open(path, 'wb'); w.setnchannels(1); w.setsampwidth(1); w.setframerate(SR)
    w.writeframes(np.clip(np.round(s * 127 + 128), 0, 255).astype(np.uint8).tobytes()); w.close()


def write_preview(path, s):
    idx = (np.arange(int(len(s) * 44100 / SR)) * SR / 44100).astype(int)
    w = wave.open(path, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
    w.writeframes((np.clip(s[idx], -1, 1) * 30000).astype('<i2').tobytes()); w.close()


if '--force' not in sys.argv:
    sys.exit('The Zero team now uses voiced cries (tools/mmz_team/voice/import.py); pass --force to overwrite them with synth placeholders')
sys.argv.remove('--force')
for name, (dur, seed, layers) in CRIES.items():
    s = make(dur, seed, layers)
    write8(f'{ROOT}/sound/direct_sound_samples/cries/{name}.wav', s)
    if len(sys.argv) > 1:
        write_preview(os.path.join(sys.argv[1], f'{name}-cry.wav'), s)
    print(name, len(s), 'samples')
