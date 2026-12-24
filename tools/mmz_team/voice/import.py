#!/usr/bin/env python3
"""Install the Zero team's voiced battle cries.

Usage: import.py <folder with the *_gba.wav files>

The clips are ElevenLabs voice lines (free plan: non-commercial, credit
required; see README.md) already converted to 10512 Hz 8-bit mono. This
script maps each clip to its Pokemon, trims the room tone at both ends and
writes sound/direct_sound_samples/cries/<pokemon>.wav. Phantom_naive.wav is
a deliberately bad conversion kept for comparison and is never used.
"""
import os
import sys
import wave

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
RATE = 10512
# Clip file -> Pokemon. The source MP3s were spelled Harpunia/leviathin;
# the converted files use the character names below.
CLIPS = {
    'Zero_gba.wav': 'zeroid',
    'Harpuia_gba.wav': 'verdagale',
    'Fefnir_gba.wav': 'cinderfist',
    'Leviathan_gba.wav': 'glacilance',
    'Phantom_gba.wav': 'duskunai',
    'CopyX_gba.wav': 'replix',
}
THRESHOLD = 6           # |sample - 128| counted as sound
PAD = RATE * 40 // 1000  # keep 40 ms either side


def trim(data):
    loud = [i for i, b in enumerate(data) if abs(b - 128) > THRESHOLD]
    if not loud:
        return data
    start = max(0, loud[0] - PAD)
    end = min(len(data), loud[-1] + PAD)
    clip = bytearray(data[start:end])
    fade = min(64, len(clip) // 4)  # short fades so the cut never clicks
    for i in range(fade):
        k = i / fade
        clip[i] = round(128 + (clip[i] - 128) * k)
        clip[-1 - i] = round(128 + (clip[-1 - i] - 128) * k)
    return bytes(clip)


def main():
    src = sys.argv[1]
    for name, mon in CLIPS.items():
        w = wave.open(os.path.join(src, name))
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 1, RATE), name
        data = w.readframes(w.getnframes())
        w.close()
        out = trim(data)
        path = os.path.join(ROOT, 'sound', 'direct_sound_samples', 'cries', mon + '.wav')
        o = wave.open(path, 'wb')
        o.setnchannels(1); o.setsampwidth(1); o.setframerate(RATE)
        o.writeframes(out)
        o.close()
        print(f'{name:18} -> {mon:11} {len(data)/RATE:.2f}s -> {len(out)/RATE:.2f}s')


if __name__ == '__main__':
    main()
