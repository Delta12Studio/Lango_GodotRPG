"""Small chiptune synth used by tools/make_audio.py.

Everything here is made from scratch for The Legend of Kiana (no samples), so the
output is ours to license: CC0. Needs numpy + scipy; ffmpeg for the OGG music.
"""
from __future__ import annotations

import math
import re
import subprocess
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
RNG = np.random.default_rng(7)

# ----------------------------------------------------------------------------- notes

_NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(name: str) -> int:
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name)
    if not m:
        raise ValueError(name)
    n = _NOTE[m.group(1)] + (1 if m.group(2) == "#" else -1 if m.group(2) == "b" else 0)
    return n + 12 * (int(m.group(3)) + 1)


def hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12.0)


# ----------------------------------------------------------------------------- oscillators

def _blep(t: np.ndarray, dt: np.ndarray) -> np.ndarray:
    out = np.zeros_like(t)
    a = t < dt
    x = t[a] / dt[a]
    out[a] = x + x - x * x - 1.0
    b = t > 1.0 - dt
    x = (t[b] - 1.0) / dt[b]
    out[b] = x * x + x + x + 1.0
    return out


def phase_of(freq) -> tuple[np.ndarray, np.ndarray]:
    dt = np.asarray(freq, dtype=np.float64) / SR
    ph = np.cumsum(dt) % 1.0
    return ph, dt


def osc(kind: str, freq, n: int | None = None, duty: float = 0.5) -> np.ndarray:
    """freq: scalar (needs n) or per-sample array."""
    if np.isscalar(freq):
        freq = np.full(n, float(freq))
    ph, dt = phase_of(freq)
    dt = np.clip(dt, 1e-6, 0.5)
    if kind == "sine":
        return np.sin(2 * np.pi * ph)
    if kind == "tri":
        return 4.0 * np.abs(ph - 0.5) - 1.0
    if kind == "saw":
        return 2.0 * ph - 1.0 - _blep(ph, dt)
    if kind == "pulse":
        sq = np.where(ph < duty, 1.0, -1.0)
        sq += _blep(ph, dt) - _blep((ph - duty) % 1.0, dt)
        return sq - (2 * duty - 1)
    if kind == "noise":
        return RNG.uniform(-1, 1, len(freq))
    raise ValueError(kind)


def nes_noise(n: int, rate: float, short: bool = False) -> np.ndarray:
    """Sample-and-hold noise (NES style): lower rate = grittier, darker."""
    hold = max(1, int(SR / rate))
    k = n // hold + 2
    vals = RNG.uniform(-1, 1, k)
    if short:   # metallic "short mode": a repeating 93-step pattern
        vals = np.resize(RNG.uniform(-1, 1, 93), k)
    return np.repeat(vals, hold)[:n]


# ----------------------------------------------------------------------------- envelopes & filters

def env_adsr(n: int, a=0.005, d=0.05, s=0.7, r=0.05, gate: int | None = None) -> np.ndarray:
    gate = n if gate is None else min(gate, n)
    t = np.arange(n) / SR
    e = np.empty(n)
    ga = t < a
    e[ga] = t[ga] / max(a, 1e-6)
    gd = (t >= a) & (t < a + d)
    e[gd] = 1.0 - (1.0 - s) * (t[gd] - a) / max(d, 1e-6)
    gs = t >= a + d
    e[gs] = s
    g_end = e[gate - 1] if gate > 0 else 0
    tail = np.arange(n - gate) / SR
    e[gate:] = g_end * np.clip(1.0 - tail / max(r, 1e-6), 0, 1)
    return e


def env_exp(n: int, decay: float, attack: float = 0.002) -> np.ndarray:
    t = np.arange(n) / SR
    e = np.exp(-t / max(decay, 1e-5))
    na = int(attack * SR)
    if na > 0:
        e[:na] *= np.linspace(0, 1, na)
    return e


def lowpass(x: np.ndarray, cutoff: float, order=2) -> np.ndarray:
    cutoff = min(cutoff, SR * 0.45)
    return sosfilt(butter(order, cutoff, "low", fs=SR, output="sos"), x)


def highpass(x: np.ndarray, cutoff: float, order=2) -> np.ndarray:
    return sosfilt(butter(order, cutoff, "high", fs=SR, output="sos"), x)


def bandpass(x: np.ndarray, lo: float, hi: float, order=2) -> np.ndarray:
    return sosfilt(butter(order, [lo, min(hi, SR * 0.45)], "band", fs=SR, output="sos"), x)


def sweep_lowpass(x: np.ndarray, f0: float, f1: float, chunks=48) -> np.ndarray:
    """Time-varying low-pass by filtering in chunks (exponential sweep f0 -> f1)."""
    out = np.zeros_like(x)
    edges = np.linspace(0, len(x), chunks + 1).astype(int)
    from scipy.signal import sosfilt_zi
    zi = None
    for i in range(chunks):
        f = f0 * (f1 / f0) ** (i / max(chunks - 1, 1))
        sos = butter(2, min(f, SR * 0.45), "low", fs=SR, output="sos")
        if zi is None:
            zi = sosfilt_zi(sos) * 0
        seg, zi = sosfilt(sos, x[edges[i]:edges[i + 1]], zi=zi)
        out[edges[i]:edges[i + 1]] = seg
    return out


def echo(x: np.ndarray, delay: float, fb: float, mix: float, damp: float = 3500) -> np.ndarray:
    d = int(delay * SR)
    out = x.copy()
    tap = x.copy()
    for _ in range(12):
        tap = lowpass(np.concatenate([np.zeros(d), tap[:-d]]) * fb, damp, 1)
        if np.max(np.abs(tap)) < 1e-4:
            break
        out = out + tap * mix
    return out


def reverb(x: np.ndarray, size: float = 0.5, mix: float = 0.2) -> np.ndarray:
    """Cheap Schroeder-ish room: a few comb delays in parallel, damped."""
    wet = np.zeros_like(x)
    for dl, g in ((0.0297, 0.80), (0.0371, 0.78), (0.0411, 0.76), (0.0437, 0.74)):
        d = int(dl * SR * (0.6 + size))
        tap = x
        acc = np.zeros_like(x)
        for _ in range(int(6 + 10 * size)):
            tap = np.concatenate([np.zeros(d), tap[:-d]]) * g
            acc += tap
        wet += acc
    wet = lowpass(wet, 4000, 1) * 0.12
    return x + wet * mix * 4


def fade(x: np.ndarray, fin=0.002, fout=0.01) -> np.ndarray:
    x = x.copy()
    a, b = int(fin * SR), int(fout * SR)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def seconds(t: float) -> int:
    return int(round(t * SR))


def place(buf: np.ndarray, x: np.ndarray, at: float) -> None:
    i = seconds(at)
    j = min(len(buf), i + len(x))
    if j > i:
        buf[i:j] += x[: j - i]


# ----------------------------------------------------------------------------- output

def normalize(x: np.ndarray, peak_db: float = -1.0) -> np.ndarray:
    p = np.max(np.abs(x))
    return x if p == 0 else x * (10 ** (peak_db / 20.0) / p)


def write_wav(path: str, x: np.ndarray, peak_db: float | None = -1.0) -> None:
    if peak_db is not None:
        x = normalize(x, peak_db)
    data = (np.clip(x, -1, 1) * 32767).astype("<i2")
    ch = 1 if data.ndim == 1 else 2
    with wave.open(path, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def write_ogg(path: str, stereo: np.ndarray, quality: int = 4, normalize_peak: bool = True) -> None:
    tmp = path + ".tmp.wav"
    write_wav(tmp, stereo, -1.0 if normalize_peak else None)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-c:a", "libvorbis",
                    "-q:a", str(quality), path], check=True)
    import os
    os.remove(tmp)
