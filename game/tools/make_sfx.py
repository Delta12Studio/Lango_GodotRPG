"""Sound effects for The Legend of Kiana, synthesised from scratch (CC0).

    python3 game/tools/make_sfx.py            # writes game/assets/audio/sfx/*.wav
    python3 game/tools/make_sfx.py sword_swing explosion   # just these

Every sound is a function below; its name is the file name and the name gameplay code
passes to Audio.sfx(). See STUDIO.md "Audio".
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from audio_synth import (SR, RNG, bandpass, env_adsr, env_exp, fade, highpass, hz, lowpass, midi,  # noqa: E402
                         nes_noise, osc, place, reverb, seconds, sweep_lowpass, write_wav)

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "audio", "sfx")


# ----------------------------------------------------------------------------- building blocks

def sweep(f0: float, f1: float, dur: float, curve: float = 1.0) -> np.ndarray:
    n = seconds(dur)
    t = np.linspace(0, 1, n) ** curve
    return f0 * (f1 / f0) ** t


def tone(kind: str, f0: float, f1: float, dur: float, decay: float | None = None, duty=0.5,
         vib: float = 0.0, vib_rate: float = 0.0, curve: float = 1.0, attack=0.002) -> np.ndarray:
    f = sweep(f0, f1, dur, curve)
    if vib:
        f = f * (1 + vib * np.sin(2 * np.pi * vib_rate * np.arange(len(f)) / SR))
    x = osc(kind, f, duty=duty)
    e = env_exp(len(x), decay if decay else dur / 3, attack)
    return fade(x * e)


def noise_burst(dur: float, f0: float, f1: float, decay: float, attack=0.001, nes: float = 0) -> np.ndarray:
    n = seconds(dur)
    x = nes_noise(n, nes) if nes else RNG.uniform(-1, 1, n)
    x = sweep_lowpass(x, f0, f1)
    return fade(x * env_exp(n, decay, attack))


def note(m: float, dur: float, kind="pulse", duty=0.25, vel=1.0, a=0.003, d=0.08, s=0.6, r=0.08,
         vib=0.0) -> np.ndarray:
    n = seconds(dur + r)
    f = np.full(n, hz(m))
    if vib:
        t = np.arange(n) / SR
        f *= 1 + vib * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.12) * 4, 0, 1)
    return osc(kind, f, duty=duty) * env_adsr(n, a, d, s, r, gate=seconds(dur)) * vel


def seq(notes, step: float, kind="pulse", duty=0.25, legato=0.9, **kw) -> np.ndarray:
    """notes: list of (midi or name or None, steps)."""
    total = sum(s for _, s in notes) * step + 0.6
    buf = np.zeros(seconds(total))
    t = 0.0
    for m, steps in notes:
        if m is not None:
            mm = midi(m) if isinstance(m, str) else m
            place(buf, note(mm, steps * step * legato, kind, duty, **kw), t)
        t += steps * step
    return buf


def pluck(f: float, dur: float, bright: float = 0.5) -> np.ndarray:
    """Karplus-Strong string."""
    n = seconds(dur)
    p = max(2, int(SR / f))
    buf = RNG.uniform(-1, 1, p)
    out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % p]
        nxt = buf[(i + 1) % p]
        buf[i % p] = (bright * out[i] + (1 - bright) * nxt) * 0.996 if i % p != p - 1 else 0.5 * (out[i] + nxt) * 0.996
    return fade(out)


def metal(f: float, dur: float, decay: float, partials=(1.0, 2.76, 5.40, 8.93), amps=(1, 0.6, 0.4, 0.25)) -> np.ndarray:
    n = seconds(dur)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for p, a in zip(partials, amps):
        x += a * np.sin(2 * np.pi * f * p * t + RNG.uniform(0, 6)) * np.exp(-t / (decay / (0.6 + p * 0.25)))
    return fade(x, 0.0005)


def mix(*parts, length: float | None = None) -> np.ndarray:
    """parts: (array, start_seconds, gain)."""
    end = max(seconds(at) + len(x) for x, at, _ in parts)
    buf = np.zeros(max(end, seconds(length or 0)))
    for x, at, g in parts:
        place(buf, x * g, at)
    return buf


# ----------------------------------------------------------------------------- sword & combat

def sword_swing():
    n = seconds(0.2)
    x = RNG.uniform(-1, 1, n)
    t = np.linspace(0, 1, n)
    out = np.zeros(n)
    # band-passed noise whose centre swings up then down: the "swish"
    for i, (lo, hi) in enumerate(((900, 2200), (1500, 4200), (2600, 6500), (1800, 4500), (900, 2400))):
        seg = slice(i * n // 5, (i + 1) * n // 5)
        out[seg] = bandpass(x, lo, hi)[seg]
    e = np.sin(np.pi * np.clip(t * 1.15, 0, 1)) ** 2
    return fade(out * e + 0.12 * tone("tri", 900, 1500, 0.2, 0.08))


def sword_swing_heavy():
    n = seconds(0.28)
    x = RNG.uniform(-1, 1, n)
    t = np.linspace(0, 1, n)
    out = sweep_lowpass(x, 700, 5000) - sweep_lowpass(x, 300, 1800)
    e = np.sin(np.pi * np.clip(t * 1.1, 0, 1)) ** 1.5
    return fade(mix((out * e, 0, 1.4), (tone("tri", 500, 900, 0.25, 0.1), 0, 0.15)))


def sword_charge():
    # rising shimmer while the sword gathers power
    f = sweep(300, 1400, 0.5, 0.7)
    x = osc("pulse", f, duty=0.125) * 0.5 + osc("pulse", f * 1.5, duty=0.25) * 0.25
    trem = 0.6 + 0.4 * np.sin(2 * np.pi * 22 * np.arange(len(f)) / SR)
    return fade(x * trem * np.linspace(0.3, 1, len(f)), 0.05, 0.05)


def charge_ready():
    a = note(midi("E6"), 0.08, "pulse", 0.125, a=0.001, d=0.1, s=0.3, r=0.25)
    b = note(midi("B6"), 0.25, "pulse", 0.125, a=0.001, d=0.2, s=0.25, r=0.35)
    shine = metal(2637, 0.6, 0.25) * 0.4
    return reverb(mix((a, 0, 0.7), (b, 0.06, 0.6), (shine, 0.06, 0.5)), 0.3, 0.25)


def spin_attack():
    n = seconds(0.5)
    x = RNG.uniform(-1, 1, n)
    t = np.arange(n) / SR
    # two and a half turns of a whoosh: the band moves in a circle
    centre = 2200 + 1500 * np.sin(2 * np.pi * 5.0 * t)
    out = np.zeros(n)
    for i in range(20):
        seg = slice(i * n // 20, (i + 1) * n // 20)
        c = float(np.mean(centre[seg]))
        out[seg] = bandpass(x, c * 0.5, c * 1.6)[seg]
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 0.8
    ring = metal(1320, 0.5, 0.3) * 0.25
    return fade(mix((out * e, 0, 1.3), (ring, 0, 1.0), (tone("pulse", 400, 1200, 0.45, 0.3, 0.25), 0, 0.25)))


def sword_wave():
    f = sweep(2400, 600, 0.3, 0.6)
    x = osc("pulse", f, duty=0.125) * env_exp(len(f), 0.12)
    arp = seq([(88, 1), (84, 1), (79, 1), (76, 1)], 0.035, "pulse", 0.125, vel=0.5, r=0.04)
    return reverb(fade(mix((x, 0, 0.5), (arp, 0, 0.6))), 0.2, 0.2)


def sword_clang():
    hit = metal(1650, 0.5, 0.18) + metal(2410, 0.5, 0.12) * 0.6
    click = noise_burst(0.03, 9000, 3000, 0.008)
    return mix((hit, 0, 0.8), (click, 0, 0.7))


def hit():
    body = tone("pulse", 420, 70, 0.12, 0.05, 0.5)
    crunch = noise_burst(0.1, 5000, 600, 0.03, nes=12000)
    thump = tone("sine", 160, 45, 0.12, 0.06)
    return mix((body, 0, 0.6), (crunch, 0, 0.7), (thump, 0, 0.8))


def hit_heavy():
    body = tone("pulse", 300, 45, 0.2, 0.08, 0.5)
    crunch = noise_burst(0.2, 6000, 300, 0.06, nes=9000)
    thump = tone("sine", 120, 35, 0.22, 0.1)
    return mix((body, 0, 0.6), (crunch, 0, 0.8), (thump, 0, 1.0))


def enemy_die():
    arp = seq([(72, 1), (67, 1), (63, 1), (60, 1), (55, 1)], 0.04, "pulse", 0.5, vel=0.6, r=0.03)
    poof = noise_burst(0.35, 3000, 300, 0.12, 0.01, nes=7000)
    return mix((arp, 0, 0.6), (poof, 0.05, 0.8))


def kiana_hurt():
    f = sweep(950, 230, 0.18, 0.8)
    f *= 1 + 0.06 * np.sin(2 * np.pi * 40 * np.arange(len(f)) / SR)
    x = osc("pulse", f, duty=0.25) * env_exp(len(f), 0.09)
    return mix((fade(x), 0, 0.7), (noise_burst(0.08, 4000, 800, 0.03), 0, 0.5))


def kiana_fall():
    notes = [("A5", 2), ("E5", 2), ("C5", 2), ("A4", 2), ("F4", 2), ("E4", 6)]
    return reverb(seq(notes, 0.09, "pulse", 0.25, vel=0.7, r=0.3, vib=0.01), 0.5, 0.3)


def low_health():
    a = note(midi("B5"), 0.06, "pulse", 0.5, a=0.001, d=0.02, s=0.8, r=0.02)
    return mix((a, 0, 0.5), (a, 0.12, 0.5))


def dash():
    n = seconds(0.22)
    x = RNG.uniform(-1, 1, n)
    out = sweep_lowpass(x, 5000, 400) - sweep_lowpass(x, 1200, 150)
    e = env_exp(n, 0.07, 0.01)
    step = tone("sine", 140, 60, 0.08, 0.03)
    return fade(mix((out * e, 0, 1.0), (step, 0, 0.5)))


# ----------------------------------------------------------------------------- shield & items

def shield_up():
    shink = highpass(noise_burst(0.08, 12000, 6000, 0.025), 2500)
    ring = metal(1180, 0.25, 0.08) * 0.5
    return mix((shink, 0, 0.6), (ring, 0.005, 0.6), (tone("sine", 220, 160, 0.08, 0.03), 0, 0.4))


def shield_block():
    clang = metal(980, 0.6, 0.2) + metal(1530, 0.6, 0.15) * 0.7
    ping = note(midi("E6"), 0.05, "pulse", 0.25, a=0.001, d=0.1, s=0.2, r=0.15)
    thud = tone("sine", 180, 60, 0.12, 0.05)
    return mix((clang, 0, 0.7), (ping, 0, 0.3), (thud, 0, 0.7), (noise_burst(0.04, 8000, 2000, 0.01), 0, 0.6))


def bow_draw():
    n = seconds(0.3)
    t = np.arange(n) / SR
    f = 70 + 60 * (t / t[-1])
    creak = osc("saw", f) * (0.55 + 0.45 * (np.sin(2 * np.pi * 38 * t) > 0))
    creak = bandpass(creak, 400, 2600)
    return fade(creak * np.linspace(0.2, 1, n) * env_adsr(n, 0.02, 0.1, 0.8, 0.05), 0.01, 0.03)


def arrow_shoot():
    twang = pluck(196, 0.35, 0.6)
    n = seconds(0.25)
    whoosh = bandpass(RNG.uniform(-1, 1, n), 1500, 6000) * env_exp(n, 0.06, 0.01)
    return mix((twang, 0, 0.8), (whoosh, 0.02, 0.5))


def arrow_hit():
    thunk = tone("sine", 260, 70, 0.1, 0.04)
    click = noise_burst(0.03, 4000, 1200, 0.008)
    wobble = tone("tri", 330, 300, 0.15, 0.05, vib=0.08, vib_rate=40)
    return mix((thunk, 0, 0.9), (click, 0, 0.6), (wobble, 0.01, 0.25))


def bomb_place():
    thud = tone("sine", 150, 70, 0.1, 0.04)
    n = seconds(0.45)
    hiss = highpass(RNG.uniform(-1, 1, n), 4500) * env_adsr(n, 0.05, 0.1, 0.5, 0.2, gate=seconds(0.25))
    crackle = (RNG.uniform(0, 1, n) > 0.997) * RNG.uniform(-1, 1, n)
    return mix((thud, 0, 0.9), (hiss, 0.06, 0.25), (lowpass(crackle, 6000), 0.06, 0.6))


def explosion():
    n = seconds(1.3)
    x = nes_noise(n, 6000)
    body = sweep_lowpass(x, 4000, 120) * env_exp(n, 0.35, 0.002)
    boom = tone("sine", 90, 28, 1.0, 0.35)
    crack = noise_burst(0.08, 10000, 3000, 0.02)
    return fade(mix((body, 0, 1.0), (boom, 0, 0.9), (crack, 0, 0.6)), 0.001, 0.2)


def explosion_small():
    n = seconds(0.6)
    body = sweep_lowpass(nes_noise(n, 8000), 5000, 200) * env_exp(n, 0.14)
    return fade(mix((body, 0, 1.0), (tone("sine", 110, 40, 0.5, 0.15), 0, 0.7)), 0.001, 0.1)


# ----------------------------------------------------------------------------- world

def bush_cut():
    n = seconds(0.25)
    out = np.zeros(n)
    for at in (0.0, 0.03, 0.07, 0.11):
        b = bandpass(RNG.uniform(-1, 1, seconds(0.08)), 2000, 7000) * env_exp(seconds(0.08), 0.02)
        place(out, b * RNG.uniform(0.5, 1.0), at)
    return fade(mix((out, 0, 1.0), (tone("tri", 500, 300, 0.06, 0.02), 0, 0.3)))


def rock_break():
    out = mix((tone("sine", 120, 45, 0.25, 0.08), 0, 1.0))
    for at in (0.0, 0.05, 0.09, 0.16, 0.22, 0.3):
        g = noise_burst(0.12, RNG.uniform(1500, 3500), 300, 0.03, nes=5000)
        out = mix((out, 0, 1.0), (g, at, RNG.uniform(0.4, 0.8)))
    return fade(out)


def pickup_glimmer():
    a = note(midi("E6"), 0.05, "pulse", 0.125, a=0.001, d=0.05, s=0.5, r=0.03)
    b = note(midi("B6"), 0.14, "pulse", 0.125, a=0.001, d=0.1, s=0.4, r=0.12)
    return mix((a, 0, 0.6), (b, 0.055, 0.6))


def pickup_heart():
    notes = [("C6", 1), ("E6", 1), ("G6", 1), ("C7", 3)]
    return reverb(seq(notes, 0.045, "tri", vel=0.9, r=0.12) + seq(notes, 0.045, "pulse", 0.125, vel=0.25, r=0.1), 0.2, 0.2)


def pickup_item():
    notes = [("G5", 1), ("D6", 1), ("G6", 2)]
    return seq(notes, 0.05, "pulse", 0.25, vel=0.6, r=0.08)


def key_get():
    notes = [("A5", 1), ("C#6", 1), ("E6", 1), ("A6", 1), ("C#7", 1), ("E7", 3)]
    shine = metal(3520, 0.7, 0.3) * 0.25
    return reverb(mix((seq(notes, 0.05, "pulse", 0.125, vel=0.6, r=0.15), 0, 1), (shine, 0.25, 1)), 0.4, 0.25)


def chest_open():
    n = seconds(0.45)
    t = np.arange(n) / SR
    creak = bandpass(osc("saw", 90 + 40 * np.sin(2 * np.pi * 2.0 * t)) * (np.sin(2 * np.pi * 30 * t) > 0.2), 300, 2000)
    creak *= env_adsr(n, 0.03, 0.1, 0.7, 0.1, gate=seconds(0.35))
    lid = tone("sine", 140, 60, 0.15, 0.05)
    sparkle = seq([(84, 1), (88, 1), (91, 1), (96, 2)], 0.04, "pulse", 0.125, vel=0.35, r=0.1)
    return reverb(mix((creak, 0, 0.6), (lid, 0.38, 0.9), (sparkle, 0.42, 0.7)), 0.3, 0.2)


def item_fanfare():
    """Short 'you got something' jingle (original)."""
    lead = [("D5", 1), ("F#5", 1), ("A5", 1), ("D6", 5)]
    low = [("A4", 1), ("D5", 1), ("F#5", 1), ("A5", 5)]
    bass = [("D3", 3), ("D3", 5)]
    s = 0.09
    x = mix((seq(lead, s, "pulse", 0.25, vel=0.7, r=0.25, vib=0.008), 0, 1.0),
            (seq(low, s, "pulse", 0.5, vel=0.35, r=0.2), 0, 1.0),
            (seq(bass, s, "tri", vel=0.8, r=0.2), 0, 1.0))
    return reverb(x, 0.4, 0.25)


def heart_container():
    lead = [("C5", 1), ("E5", 1), ("G5", 1), ("C6", 2), ("B5", 1), ("C6", 1), ("E6", 1), ("G6", 6)]
    harm = [("G4", 1), ("C5", 1), ("E5", 1), ("G5", 2), ("G5", 1), ("G5", 1), ("C6", 1), ("E6", 6)]
    s = 0.085
    x = mix((seq(lead, s, "pulse", 0.25, vel=0.7, r=0.3, vib=0.008), 0, 1.0),
            (seq(harm, s, "pulse", 0.5, vel=0.3, r=0.3), 0, 1.0),
            (seq([("C3", 5), ("G3", 3), ("C3", 6)], s, "tri", vel=0.8, r=0.3), 0, 1.0))
    return reverb(x, 0.5, 0.3)


def secret():
    """Puzzle solved: a rising run that resolves (original)."""
    run = [("G5", 1), ("F#5", 1), ("D#5", 1), ("A4", 1), ("G#4", 1), ("E5", 1), ("G#5", 1), ("C6", 4)]
    return reverb(seq(run, 0.075, "pulse", 0.25, vel=0.65, r=0.25) +
                  seq([(None, 7), ("E5", 4)], 0.075, "pulse", 0.5, vel=0.3, r=0.25), 0.5, 0.3)


def door_open():
    n = seconds(0.7)
    grind = sweep_lowpass(nes_noise(n, 1800), 900, 300) * env_adsr(n, 0.05, 0.1, 0.8, 0.15, gate=seconds(0.55))
    grind *= 0.7 + 0.3 * np.sin(2 * np.pi * 14 * np.arange(n) / SR)
    return fade(mix((grind, 0, 1.0), (tone("sine", 70, 50, 0.7, 0.4), 0, 0.4), (tone("sine", 130, 60, 0.12, 0.05), 0.58, 0.8)))


def door_slam():
    thud = tone("sine", 110, 35, 0.4, 0.12)
    crash = noise_burst(0.35, 3000, 200, 0.08, nes=4000)
    rattle = metal(420, 0.4, 0.1) * 0.3
    return mix((thud, 0, 1.0), (crash, 0, 0.8), (rattle, 0.01, 1.0))


def switch_press():
    click = noise_burst(0.02, 6000, 2000, 0.004)
    clunk = tone("sine", 220, 110, 0.1, 0.04)
    blip = note(midi("C6"), 0.05, "pulse", 0.25, a=0.001, d=0.05, s=0.3, r=0.05)
    return mix((click, 0, 0.7), (clunk, 0.005, 0.8), (blip, 0.04, 0.25))


def push_block():
    n = seconds(0.45)
    g = sweep_lowpass(nes_noise(n, 2500), 700, 500) * env_adsr(n, 0.04, 0.1, 0.9, 0.08, gate=seconds(0.38))
    g *= 0.6 + 0.4 * (RNG.uniform(0, 1, n) > 0.3)
    return fade(lowpass(g, 1200))


def brazier_light():
    n = seconds(0.7)
    whoosh = sweep_lowpass(RNG.uniform(-1, 1, n), 600, 3500) * env_adsr(n, 0.08, 0.2, 0.4, 0.3, gate=seconds(0.35))
    crackle = lowpass((RNG.uniform(0, 1, n) > 0.995) * RNG.uniform(-1, 1, n), 5000) * np.linspace(1, 0.2, n)
    return fade(mix((whoosh, 0, 0.8), (crackle, 0, 1.2), (tone("sine", 80, 120, 0.3, 0.15), 0, 0.4)))


def warp():
    f = sweep(300, 1800, 0.55, 1.4)
    x = osc("pulse", f, duty=0.25) * (0.5 + 0.5 * np.sin(2 * np.pi * 18 * np.arange(len(f)) / SR))
    return reverb(fade(x * env_adsr(len(f), 0.05, 0.2, 0.6, 0.2), 0.02, 0.1), 0.5, 0.3)


def stairs():
    out = np.zeros(seconds(0.6))
    for i, at in enumerate((0.0, 0.14, 0.28, 0.42)):
        place(out, mix((tone("sine", 160 - i * 15, 70, 0.08, 0.03), 0, 1.0), (noise_burst(0.05, 2000, 400, 0.01), 0, 0.3)), at)
    return out


def sand_sink():
    n = seconds(0.35)
    x = sweep_lowpass(RNG.uniform(-1, 1, n), 2500, 700) * env_adsr(n, 0.06, 0.1, 0.6, 0.12, gate=seconds(0.22))
    return fade(mix((x, 0, 0.8), (tone("sine", 120, 70, 0.2, 0.08), 0, 0.3)))


def splash():
    n = seconds(0.4)
    x = bandpass(RNG.uniform(-1, 1, n), 800, 5000) * env_exp(n, 0.08, 0.005)
    bloop = tone("sine", 300, 700, 0.12, 0.05)
    return mix((x, 0, 0.8), (bloop, 0, 0.4))


# ----------------------------------------------------------------------------- creatures

def slime_hop():
    return tone("sine", 220, 480, 0.1, 0.04, curve=0.6) * 0.8


def slime_squish():
    f = sweep(500, 120, 0.15)
    x = osc("sine", f * (1 + 0.15 * np.sin(2 * np.pi * 45 * np.arange(len(f)) / SR)))
    return fade(x * env_exp(len(f), 0.05))


def bat_screech():
    f = sweep(3200, 2400, 0.16) * (1 + 0.05 * np.sin(2 * np.pi * 70 * np.arange(seconds(0.16)) / SR))
    return fade(osc("pulse", f, duty=0.125) * env_exp(len(f), 0.05) * 0.5)


def boar_grunt():
    n = seconds(0.35)
    t = np.arange(n) / SR
    f = 95 * (1 + 0.25 * np.sin(2 * np.pi * 3 * t)) * (1 + 0.04 * RNG.standard_normal(n).cumsum() / 200)
    v = bandpass(osc("saw", f), 200, 1400) * env_adsr(n, 0.02, 0.1, 0.7, 0.1, gate=seconds(0.25))
    return fade(v * (0.6 + 0.4 * (np.sin(2 * np.pi * 26 * t) > 0)))


def wolf_howl():
    n = seconds(1.4)
    t = np.arange(n) / SR
    f = np.interp(t, [0, 0.3, 0.9, 1.4], [380, 620, 600, 420]) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t))
    v = osc("tri", f) * 0.7 + osc("sine", f * 2) * 0.2
    v = bandpass(v + 0.05 * RNG.uniform(-1, 1, n), 300, 2400)
    return reverb(fade(v * env_adsr(n, 0.15, 0.3, 0.8, 0.4, gate=seconds(1.0)), 0.05, 0.1), 0.7, 0.35)


def wolf_snarl():
    n = seconds(0.3)
    t = np.arange(n) / SR
    f = 140 + 30 * np.sin(2 * np.pi * 9 * t)
    v = bandpass(osc("saw", f) + 0.3 * RNG.uniform(-1, 1, n), 300, 2500)
    return fade(v * env_adsr(n, 0.01, 0.05, 0.8, 0.08, gate=seconds(0.22)) * (0.5 + 0.5 * (np.sin(2 * np.pi * 32 * t) > -0.3)))


# ----------------------------------------------------------------------------- boss

def boss_roar():
    n = seconds(1.5)
    t = np.arange(n) / SR
    f = np.interp(t, [0, 0.25, 1.0, 1.5], [70, 115, 100, 60]) * (1 + 0.05 * np.sin(2 * np.pi * 7 * t))
    rough = osc("saw", f) + 0.6 * osc("pulse", f * 1.01, duty=0.3)
    rough *= 0.7 + 0.3 * np.sin(2 * np.pi * 31 * t)   # growl flutter
    formant = bandpass(rough, 250, 900) * 1.2 + bandpass(rough, 1100, 2600) * 0.6
    breath = bandpass(RNG.uniform(-1, 1, n), 500, 3000) * 0.25
    e = env_adsr(n, 0.08, 0.2, 0.85, 0.4, gate=seconds(1.1))
    return reverb(fade((formant + breath) * e, 0.01, 0.1), 0.6, 0.3)


def boss_grunt():
    n = seconds(0.3)
    t = np.arange(n) / SR
    f = np.interp(t, [0, 0.3], [150, 85])
    v = bandpass(osc("saw", f) * (0.7 + 0.3 * np.sin(2 * np.pi * 28 * t)), 200, 1500)
    return fade(v * env_adsr(n, 0.01, 0.08, 0.6, 0.1, gate=seconds(0.2)))


def boss_smash():
    boom = tone("sine", 95, 30, 0.6, 0.18)
    n = seconds(0.6)
    dirt = sweep_lowpass(nes_noise(n, 3000), 2500, 150) * env_exp(n, 0.12)
    out = mix((boom, 0, 1.0), (dirt, 0, 0.9))
    for at in (0.08, 0.15, 0.24):
        out = mix((out, 0, 1.0), (noise_burst(0.08, 2500, 400, 0.02, nes=6000), at, 0.3))
    return fade(out, 0.001, 0.1)


def boss_step():
    return mix((tone("sine", 80, 40, 0.2, 0.06), 0, 1.0), (noise_burst(0.1, 900, 200, 0.03), 0, 0.5))


def boss_leap():
    n = seconds(0.45)
    whoosh = sweep_lowpass(RNG.uniform(-1, 1, n), 300, 4000) * np.linspace(0.3, 1, n) * env_exp(n, 0.3)
    return fade(mix((whoosh, 0, 0.8), (boss_grunt(), 0, 0.7)), 0.01, 0.05)


def boss_crash():
    """He runs into a wall: a big crunch and a dizzy chime."""
    boom = boss_smash()
    dizzy = seq([(86, 1), (83, 1), (86, 1), (83, 1), (86, 1), (83, 1)], 0.08, "pulse", 0.125, vel=0.3, r=0.05)
    return mix((boom, 0, 1.0), (dizzy, 0.25, 1.0))


def rock_land():
    return mix((tone("sine", 160, 60, 0.12, 0.04), 0, 0.8), (noise_burst(0.12, 2500, 300, 0.03, nes=5000), 0, 0.6))


def alert():
    a = note(midi("A6"), 0.05, "pulse", 0.5, a=0.001, d=0.02, s=0.8, r=0.03)
    b = note(midi("E7"), 0.07, "pulse", 0.5, a=0.001, d=0.03, s=0.7, r=0.06)
    return mix((a, 0, 0.35), (b, 0.06, 0.35))


def boss_defeat():
    n = seconds(2.2)
    t = np.arange(n) / SR
    f = np.interp(t, [0, 1.6, 2.2], [120, 45, 35])
    v = bandpass(osc("saw", f) * (0.7 + 0.3 * np.sin(2 * np.pi * 24 * t)), 150, 1200)
    v *= env_adsr(n, 0.05, 0.3, 0.8, 0.6, gate=seconds(1.6))
    return reverb(fade(v, 0.01, 0.2), 0.7, 0.35)


def victory():
    """Boss beaten fanfare (original), ~3 s."""
    s = 0.11
    lead = [("G4", 1), ("C5", 1), ("E5", 1), ("G5", 3), ("F5", 2), ("A5", 1), ("G5", 3),
            ("E5", 1), ("F5", 1), ("D5", 1), ("C5", 1), ("E5", 1), ("G5", 1), ("C6", 8)]
    harm = [("E4", 1), ("G4", 1), ("C5", 1), ("E5", 3), ("C5", 2), ("F5", 1), ("D5", 3),
            ("C5", 1), ("C5", 1), ("B4", 1), ("G4", 1), ("C5", 1), ("E5", 1), ("G5", 8)]
    bass = [("C3", 3), ("C3", 3), ("F3", 3), ("G3", 3), ("A3", 2), ("G3", 2), ("C3", 8)]
    x = mix((seq(lead, s, "pulse", 0.25, vel=0.7, r=0.4, vib=0.01), 0, 1.0),
            (seq(harm, s, "pulse", 0.5, vel=0.3, r=0.3), 0, 1.0),
            (seq(bass, s, "tri", vel=0.9, r=0.4), 0, 1.0))
    snare = noise_burst(0.12, 6000, 1500, 0.04, nes=14000)
    for at in (0.0, 0.33, 0.66, 0.99, 1.43):
        x = mix((x, 0, 1.0), (snare, at, 0.25))
    return reverb(x, 0.5, 0.3)


# ----------------------------------------------------------------------------- UI

def ui_move():
    return note(midi("A6"), 0.025, "pulse", 0.25, a=0.001, d=0.02, s=0.4, r=0.02) * 0.5


def ui_select():
    return mix((note(midi("E6"), 0.04, "pulse", 0.25, a=0.001, d=0.03, s=0.5, r=0.03), 0, 0.5),
               (note(midi("A6"), 0.07, "pulse", 0.25, a=0.001, d=0.05, s=0.4, r=0.06), 0.045, 0.5))


def ui_back():
    return mix((note(midi("A6"), 0.04, "pulse", 0.25, a=0.001, d=0.03, s=0.5, r=0.03), 0, 0.45),
               (note(midi("D6"), 0.06, "pulse", 0.25, a=0.001, d=0.05, s=0.4, r=0.05), 0.045, 0.45))


def ui_error():
    return mix((note(midi("C4"), 0.07, "pulse", 0.5, a=0.001, d=0.02, s=0.8, r=0.02), 0, 0.4),
               (note(midi("C4"), 0.12, "pulse", 0.5, a=0.001, d=0.02, s=0.8, r=0.04), 0.1, 0.4))


def pause_open():
    return seq([("C6", 1), ("G6", 1), ("C7", 2)], 0.035, "pulse", 0.125, vel=0.5, r=0.06)


def pause_close():
    return seq([("C7", 1), ("G6", 1), ("C6", 2)], 0.035, "pulse", 0.125, vel=0.5, r=0.06)


def text_blip():
    return note(midi("G5"), 0.018, "pulse", 0.5, a=0.001, d=0.01, s=0.5, r=0.012) * 0.35


def dialogue_next():
    return note(midi("D6"), 0.03, "tri", a=0.001, d=0.02, s=0.5, r=0.03) * 0.6


def save_chime():
    notes = [("G5", 1), ("C6", 1), ("E6", 1), ("G6", 3)]
    return reverb(seq(notes, 0.06, "tri", vel=0.8, r=0.2) + seq(notes, 0.06, "pulse", 0.125, vel=0.15, r=0.2), 0.4, 0.3)


def quest_update():
    notes = [("E5", 1), ("A5", 1), ("B5", 1), ("E6", 3)]
    return reverb(seq(notes, 0.07, "pulse", 0.25, vel=0.55, r=0.2) +
                  seq([("C#5", 1), ("E5", 1), ("G#5", 1), ("B5", 3)], 0.07, "pulse", 0.5, vel=0.2, r=0.2), 0.4, 0.25)


def buy():
    coins = mix((pickup_glimmer(), 0, 0.7), (metal(2900, 0.3, 0.08) * 0.3, 0.03, 1.0), (metal(3300, 0.3, 0.08) * 0.25, 0.09, 1.0))
    return mix((coins, 0, 1.0), (seq([("C6", 1), ("E6", 1), ("G6", 2)], 0.05, "tri", vel=0.6, r=0.1), 0.12, 0.8))


def start_game():
    notes = [("D5", 1), ("A5", 1), ("D6", 1), ("F#6", 1), ("A6", 4)]
    return reverb(seq(notes, 0.05, "pulse", 0.25, vel=0.6, r=0.3), 0.6, 0.35)


# ----------------------------------------------------------------------------- Sunscar Temple

def hook_fire():
    """Sunhook launch: a spring thunk and the chain rattling out."""
    thunk = tone("sine", 220, 90, 0.08, 0.03)
    n = seconds(0.32)
    t = np.arange(n) / SR
    rattle = bandpass(RNG.uniform(-1, 1, n), 2500, 7000) * (np.sin(2 * np.pi * 34 * t) > 0.2) * env_exp(n, 0.2, 0.005)
    return mix((thunk, 0, 0.8), (rattle, 0.01, 0.45), (metal(1800, 0.12, 0.04) * 0.3, 0, 1.0))


def hook_clank():
    return mix((metal(1400, 0.25, 0.07), 0, 0.6), (noise_burst(0.04, 5000, 1500, 0.01), 0, 0.5))


def hook_latch():
    """The hook bites into a post: a bright clack and a taut chain."""
    return mix((metal(2100, 0.3, 0.06), 0, 0.55), (tone("sine", 300, 120, 0.08, 0.03), 0, 0.7),
               (tone("tri", 900, 1300, 0.18, 0.08), 0.03, 0.2))


def land():
    return mix((tone("sine", 140, 60, 0.1, 0.04), 0, 0.8), (noise_burst(0.08, 1800, 400, 0.03), 0, 0.35))


def mirror_turn():
    """A stone mirror grinds a quarter turn and rings."""
    n = seconds(0.22)
    grind = bandpass(RNG.uniform(-1, 1, n), 300, 1600) * env_adsr(n, 0.02, 0.05, 0.7, 0.08)
    return mix((grind, 0, 0.6), (metal(1250, 0.5, 0.15) * 0.35, 0.15, 1.0))


def sun_hum():
    """A sun crystal wakes up: a warm rising chord."""
    return reverb(mix((tone("sine", 440, 660, 0.5, 0.3), 0, 0.3), (tone("sine", 660, 990, 0.5, 0.3), 0.04, 0.25),
                      (metal(2640, 0.6, 0.2) * 0.25, 0.1, 1.0)), 0.5, 0.3)


def sand_drain():
    """A quicksand pool pours away through the floor."""
    n = seconds(1.2)
    x = sweep_lowpass(RNG.uniform(-1, 1, n), 3000, 300) * env_adsr(n, 0.1, 0.2, 0.8, 0.5)
    rumble = tone("sine", 70, 40, 1.0, 0.6)
    return fade(mix((x, 0, 0.7), (rumble, 0, 0.5)))


def scarab_click():
    return mix((noise_burst(0.02, 6000, 2500, 0.005), 0, 0.6), (noise_burst(0.02, 5000, 2200, 0.005), 0.05, 0.5))


def scarab_flip():
    return mix((metal(900, 0.2, 0.05) * 0.6, 0, 1.0), (tone("sine", 250, 500, 0.12, 0.06), 0.02, 0.5),
               (noise_burst(0.05, 4000, 1000, 0.02), 0, 0.4))


def scorpion_hiss():
    n = seconds(0.9)
    hiss = bandpass(RNG.uniform(-1, 1, n), 2000, 7000) * env_adsr(n, 0.05, 0.2, 0.7, 0.4)
    growl = tone("saw", 90, 70, 0.8, 0.5, vib=0.1, vib_rate=25)
    return fade(mix((hiss, 0, 0.6), (lowpass(growl, 900), 0, 0.6)))


def burrow():
    n = seconds(0.7)
    x = sweep_lowpass(RNG.uniform(-1, 1, n), 1800, 250) * env_adsr(n, 0.05, 0.1, 0.8, 0.3)
    return fade(mix((x, 0, 0.8), (tone("sine", 90, 45, 0.6, 0.4), 0, 0.6)))


# ----------------------------------------------------------------------------- combat timing

def parry():
    """Perfect parry: a bright double ping over the block clang."""
    ring = metal(2100, 0.7, 0.25) + metal(3150, 0.7, 0.18) * 0.6
    ping = mix((note(midi("B6"), 0.04, "pulse", 0.25, a=0.001, d=0.08, s=0.3, r=0.2), 0, 0.5),
               (note(midi("E7"), 0.05, "pulse", 0.25, a=0.001, d=0.08, s=0.3, r=0.25), 0.05, 0.45))
    snap = noise_burst(0.04, 12000, 4000, 0.008)
    return reverb(mix((ring, 0, 0.6), (ping, 0, 0.7), (snap, 0, 0.6)), 0.25, 0.2)


def perfect_dodge():
    """Time slows: a reversed whoosh and a falling shimmer."""
    n = seconds(0.45)
    x = RNG.uniform(-1, 1, n)
    whoosh = (sweep_lowpass(x, 300, 6000) - sweep_lowpass(x, 120, 900)) * env_adsr(n, 0.2, 0.05, 0.6, 0.15)
    shimmer = seq([(91, 1), (88, 1), (84, 1), (79, 2)], 0.05, "pulse", 0.125, vel=0.4, r=0.1)
    return reverb(fade(mix((whoosh, 0, 0.8), (shimmer, 0.1, 0.6))), 0.35, 0.25)


def guard_break():
    """The shield gives way: a crack and a dull thud."""
    crack = noise_burst(0.12, 9000, 900, 0.03, nes=6000)
    clank = metal(620, 0.4, 0.1) + metal(870, 0.4, 0.08) * 0.6
    thud = tone("sine", 140, 40, 0.25, 0.1)
    return mix((crack, 0, 0.8), (clank, 0, 0.5), (thud, 0.01, 0.9))


def stamina_empty():
    """Out of breath: a short dry rasp, two quick low blips."""
    rasp = bandpass(noise_burst(0.12, 3000, 1200, 0.06), 700, 2600)
    a = note(midi("D4"), 0.04, "pulse", 0.5, a=0.001, d=0.02, s=0.6, r=0.02)
    return mix((rasp, 0, 0.6), (a, 0, 0.35), (a, 0.07, 0.3))


def counter_hit():
    """A riposte or counter lands: the heavy hit with a sharp high crack on top."""
    crack = highpass(noise_burst(0.05, 14000, 5000, 0.01), 3000)
    ping = metal(2600, 0.3, 0.08) * 0.5
    return mix((hit_heavy(), 0, 0.9), (crack, 0, 0.7), (ping, 0, 0.5))


def danger():
    """Red telegraph: an unblockable attack is coming. A low rising two-note sting."""
    a = note(midi("A3"), 0.07, "pulse", 0.5, vel=0.8, a=0.002, d=0.04, s=0.7, r=0.04)
    b = note(midi("D#4"), 0.1, "pulse", 0.5, vel=0.8, a=0.002, d=0.04, s=0.7, r=0.06)
    return mix((a, 0, 0.6), (b, 0.08, 0.6), (tone("sine", 90, 70, 0.2, 0.1), 0, 0.5))


def slime_gurgle():
    """A slime squashes down before it pounces."""
    n = seconds(0.3)
    t = np.arange(n) / SR
    f = 180 + 60 * np.sin(2 * np.pi * 14 * t)
    return fade(osc("sine", f) * env_adsr(n, 0.02, 0.05, 0.8, 0.08, gate=seconds(0.24)) * 0.8)


def scarab_rattle():
    """The scarab clicks its shell before it rushes."""
    out = np.zeros(seconds(0.32))
    for i in range(7):
        c = noise_burst(0.02, 9000, 2500, 0.004)
        place(out, c * 0.7, i * 0.045)
    return out


# ----------------------------------------------------------------------------- fury-survivors monster folk

def fury_claw():
    """Cat Girl / Kitsune: a quick hiss before the claws."""
    return fade(noise_burst(0.18, 7000, 2500, 0.06) * 0.7)


def fury_hiss():
    """Lamia rears up: a long snake hiss."""
    n = seconds(0.55)
    return fade(bandpass(RNG.uniform(-1, 1, n), 3500, 9000) * env_adsr(n, 0.05, 0.1, 0.8, 0.15, gate=seconds(0.4)) * 0.6)


def fury_wail():
    """Ghost Girl / Banshee lock on: a thin falling wail."""
    n = seconds(0.6)
    t = np.arange(n) / SR
    f = np.interp(t, [0, 0.6], [900, 620]) * (1 + 0.02 * np.sin(2 * np.pi * 6 * t))
    return reverb(fade(osc("sine", f) * env_adsr(n, 0.08, 0.1, 0.7, 0.2, gate=seconds(0.4)) * 0.6), 0.6, 0.3)


def fury_kiss():
    """Dusk Imp blows a heart: two soft rising blips."""
    return mix((tone("sine", 700, 1100, 0.08, 0.03), 0, 0.6), (tone("sine", 900, 1500, 0.1, 0.04), 0.09, 0.6))


def fury_foxfire():
    """Foxfire flung: a breathy whoosh with a bright tail."""
    return mix((noise_burst(0.25, 1500, 5000, 0.08), 0, 0.5), (tone("tri", 600, 1200, 0.18, 0.06), 0.02, 0.25))


SOUNDS = {name: fn for name, fn in globals().items()
          if callable(fn) and fn.__module__ == __name__ and not name.startswith("_")
          and name not in {"sweep", "tone", "noise_burst", "note", "seq", "pluck", "metal", "mix", "main"}}


def main(names: list[str]) -> None:
    os.makedirs(OUT, exist_ok=True)
    for name in names or sorted(SOUNDS):
        x = SOUNDS[name]()
        # trim trailing silence
        nz = np.nonzero(np.abs(x) > 1e-3 * np.max(np.abs(x)))[0]
        if len(nz):
            x = fade(x[: nz[-1] + 1], 0.0005, 0.005)
        write_wav(os.path.join(OUT, name + ".wav"), x, -1.0)
        print(f"{name:18s} {len(x) / SR:5.2f}s")


if __name__ == "__main__":
    main(sys.argv[1:])
