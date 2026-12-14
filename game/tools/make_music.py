"""Looping music for The Legend of Kiana, composed in code and synthesised from scratch (CC0).

    python3 game/tools/make_music.py           # writes game/assets/audio/music/*.ogg
    python3 game/tools/make_music.py forest    # just one

Each track is a little score: chords per bar, a lead melody, and a style for the bass,
arpeggio and drums. The whole file loops: the reverb/echo tail is folded back onto the
start, so it repeats without a seam (Audio sets loop = true on the stream).

Score notation: bars are separated by "|". Inside a bar every token is one step of the
part's resolution: a note ("F#5", "Bb4"), "." holds the previous note, "_" is silence.
Chords: one or more per bar ("C D" splits the bar), e.g. "Am", "F#m", "D7", "Esus4".
"""
from __future__ import annotations

import os
import sys
import re
import subprocess
from dataclasses import dataclass, field

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from audio_synth import (SR, RNG, bandpass, env_adsr, env_exp, fade, highpass, hz, lowpass, midi,  # noqa: E402
                         nes_noise, osc, place, reverb, seconds, sweep_lowpass, write_ogg)

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "audio", "music")

QUALITY = {"": [0, 4, 7], "m": [0, 3, 7], "7": [0, 4, 7, 10], "m7": [0, 3, 7, 10], "maj7": [0, 4, 7, 11],
           "sus2": [0, 2, 7], "sus4": [0, 5, 7], "dim": [0, 3, 6], "aug": [0, 4, 8], "5": [0, 7, 12],
           "add9": [0, 4, 7, 14], "m6": [0, 3, 7, 9]}


def parse_chord(c: str) -> tuple[int, list[int]]:
    root = c[0]
    rest = c[1:]
    if rest[:1] in ("#", "b"):
        root += rest[0]
        rest = rest[1:]
    return midi(root + "2") % 12, QUALITY[rest]


def bars(s: str) -> list[list[str]]:
    return [b.split() for b in s.split("|") if b.strip()]


# ----------------------------------------------------------------------------- instruments

@dataclass
class Voice:
    kind: str = "pulse"
    duty: float = 0.25
    a: float = 0.01
    d: float = 0.12
    s: float = 0.6
    r: float = 0.08
    vib: float = 0.0          # vibrato depth (ratio), delayed
    vib_rate: float = 5.5
    cutoff: float = 0.0       # 0 = none
    detune: float = 0.0       # cents for a second, detuned osc (pads)
    slide: float = 0.0        # seconds of pitch slide up into the note


def render_note(v: Voice, m: float, dur: float, vel: float) -> np.ndarray:
    n = seconds(dur + v.r)
    t = np.arange(n) / SR
    f = np.full(n, hz(m))
    if v.vib:
        f *= 1 + v.vib * np.sin(2 * np.pi * v.vib_rate * t) * np.clip((t - 0.15) * 3, 0, 1)
    if v.slide:
        f *= 2 ** (-np.clip(1 - t / v.slide, 0, 1) * 1.0 / 12)
    x = osc(v.kind, f, duty=v.duty)
    if v.detune:
        x = 0.6 * x + 0.6 * osc(v.kind, f * 2 ** (v.detune / 1200), duty=v.duty)
    x *= env_adsr(n, v.a, v.d, v.s, v.r, gate=seconds(dur))
    if v.cutoff:
        x = lowpass(x, v.cutoff)
    return x * vel


# drums ---------------------------------------------------------------------------

def _sweep(f0, f1, dur):
    return f0 * (f1 / f0) ** np.linspace(0, 1, seconds(dur))


def kick():
    x = osc("sine", _sweep(160, 42, 0.16)) * env_exp(seconds(0.16), 0.06)
    return fade(x + 0.15 * lowpass(RNG.uniform(-1, 1, len(x)), 2000) * env_exp(len(x), 0.005), 0.0005)


def snare():
    n = seconds(0.16)
    body = osc("tri", _sweep(240, 160, 0.16)) * env_exp(n, 0.04)
    rattle = highpass(nes_noise(n, 16000), 1500) * env_exp(n, 0.05)
    return fade(body * 0.5 + rattle * 0.8, 0.0005)


def hat():
    n = seconds(0.04)
    return fade(highpass(RNG.uniform(-1, 1, n), 7000) * env_exp(n, 0.012), 0.0005)


def ohat():
    n = seconds(0.16)
    return fade(highpass(RNG.uniform(-1, 1, n), 6000) * env_exp(n, 0.06), 0.0005)


def tom_lo():
    return fade(osc("sine", _sweep(140, 80, 0.25)) * env_exp(seconds(0.25), 0.09), 0.0005)


def tom_hi():
    return fade(osc("sine", _sweep(220, 130, 0.2)) * env_exp(seconds(0.2), 0.07), 0.0005)


def dum():
    x = osc("sine", _sweep(130, 75, 0.3)) * env_exp(seconds(0.3), 0.12)
    return fade(x + 0.1 * bandpass(RNG.uniform(-1, 1, len(x)), 200, 800) * env_exp(len(x), 0.02), 0.0005)


def tek():
    n = seconds(0.07)
    x = bandpass(RNG.uniform(-1, 1, n), 1800, 6000) * env_exp(n, 0.015)
    return fade(x + 0.4 * osc("sine", np.full(n, 620.0)) * env_exp(n, 0.02), 0.0005)


def shaker():
    n = seconds(0.06)
    return fade(bandpass(RNG.uniform(-1, 1, n), 5000, 12000) * env_adsr(n, 0.01, 0.02, 0.4, 0.02), 0.0005)


def crash():
    n = seconds(1.2)
    return fade(highpass(RNG.uniform(-1, 1, n), 4000) * env_exp(n, 0.35), 0.0005)


DRUMS = {"k": (kick, 1.0, 0.0), "s": (snare, 0.7, 0.0), "h": (hat, 0.25, 0.25), "o": (ohat, 0.25, 0.25),
         "t": (tom_lo, 0.8, -0.2), "T": (tom_hi, 0.7, 0.2), "d": (dum, 0.9, 0.0), "e": (tek, 0.45, 0.15),
         "x": (shaker, 0.2, -0.25), "c": (crash, 0.35, 0.1)}


# ----------------------------------------------------------------------------- track

@dataclass
class Part:
    notes: str
    voice: Voice
    res: int = 2                 # steps per beat (2 = 8ths, 4 = 16ths)
    gain: float = 0.5
    pan: float = 0.0
    octave: int = 0
    harmony: bool = False        # add a diatonic third below
    harmony_gain: float = 0.45
    echo: float = 0.0            # dotted-8th echo mix
    legato: float = 0.92
    harmony_only: bool = False   # play just the harmony line (a second voice)


@dataclass
class Track:
    name: str
    bpm: float
    beats: int                   # per bar
    scale: list[int]             # pitch classes of the key, for the auto harmony
    chords: str
    parts: list[Part]
    bass: str = "root"           # style
    bass_voice: Voice = field(default_factory=lambda: Voice("tri", a=0.005, d=0.05, s=0.85, r=0.04))
    bass_gain: float = 0.8
    bass_octave: int = 2
    arp: str = ""                # "", "up", "updown", "broken"
    arp_voice: Voice = field(default_factory=lambda: Voice("pulse", 0.125, a=0.002, d=0.08, s=0.3, r=0.04,
                                                           cutoff=5000))
    arp_gain: float = 0.18
    arp_octave: int = 5
    arp_bars: tuple = ()         # which bars (0-based) get the arp; empty = all
    pad: bool = False
    pad_gain: float = 0.12
    drums: dict = field(default_factory=dict)   # name -> list of bar patterns (cycled)
    drum_gain: float = 0.6
    reverb: float = 0.2
    lufs: float = -16.0          # loudness target, so tracks match and sounds sit on top
    drum_fills: dict = field(default_factory=dict)  # bar index -> {lane: pattern}


def harmony_below(m: int, scale: list[int]) -> int:
    pcs = sorted(scale)
    pc = m % 12
    if pc not in pcs:
        return m - 3
    i = pcs.index(pc)
    j = i - 2
    oct_shift = 0
    while j < 0:
        j += len(pcs)
        oct_shift -= 12
    return (m - pc) + pcs[j] + oct_shift


def render(tr: Track) -> np.ndarray:
    beat = 60.0 / tr.bpm
    chord_bars = bars(tr.chords)
    nbars = len(chord_bars)
    bar_len = beat * tr.beats
    loop = bar_len * nbars
    total = loop + 4.0
    L = np.zeros(seconds(total))
    R = np.zeros(seconds(total))

    def add(x, at, gain, pan):
        place(L, x * gain * np.sqrt(0.5 * (1 - pan)), at)
        place(R, x * gain * np.sqrt(0.5 * (1 + pan)), at)

    # chord timeline: (start, dur, root_pc, intervals)
    timeline = []
    for b, cs in enumerate(chord_bars):
        for i, c in enumerate(cs):
            d = bar_len / len(cs)
            timeline.append((b * bar_len + i * d, d) + parse_chord(c))

    # melodic parts
    for p in tr.parts:
        step = beat / p.res
        bus = np.zeros(seconds(total))
        hbus = np.zeros(seconds(total))
        tokens = [t for b in bars(p.notes) for t in b]
        i = 0
        while i < len(tokens):
            t = tokens[i]
            if t in (".", "_"):
                i += 1
                continue
            j = i + 1
            while j < len(tokens) and tokens[j] == ".":
                j += 1
            m = midi(t) + 12 * p.octave
            dur = (j - i) * step * p.legato
            place(bus, render_note(p.voice, m, dur, 1.0), i * step)
            if p.harmony:
                place(hbus, render_note(p.voice, harmony_below(m, tr.scale), dur, 1.0), i * step)
            i = j
        if p.echo:
            d = seconds(beat * 0.75)
            tap = bus.copy()
            wet = np.zeros_like(bus)
            for _ in range(4):
                tap = lowpass(np.concatenate([np.zeros(d), tap[:-d]]) * 0.45, 3000, 1)
                wet += tap
            add(wet, 0, p.gain * p.echo, -p.pan if p.pan else 0.35)
        if not p.harmony_only:
            add(bus, 0, p.gain, p.pan)
        if p.harmony:
            add(hbus, 0, p.gain * p.harmony_gain, p.pan + 0.3)

    # bass
    bv = tr.bass_voice
    for start, d, root, iv in timeline:
        base = 12 * (tr.bass_octave + 1) + root
        fifth = base + 7
        e8 = beat / 2
        n8 = max(1, round(d / e8))
        if tr.bass == "root":          # held root, re-struck each beat
            for k in range(round(d / beat)):
                place_note = render_note(bv, base, beat * 0.9, 1.0)
                add(place_note, start + k * beat, tr.bass_gain, 0)
        elif tr.bass == "drive":       # 8ths with octave bounce
            pat = [0, 0, 12, 0, 0, 0, 12, 7]
            for k in range(n8):
                add(render_note(bv, base + pat[k % 8], e8 * 0.8, 1.0), start + k * e8, tr.bass_gain, 0)
        elif tr.bass == "march":       # root - fifth on quarters
            for k in range(round(d / beat)):
                add(render_note(bv, base if k % 2 == 0 else fifth - 12 if fifth - 12 >= base - 5 else fifth,
                                beat * 0.7, 1.0), start + k * beat, tr.bass_gain, 0)
        elif tr.bass == "long":        # one held note per chord, soft
            add(render_note(bv, base, d * 0.98, 1.0), start, tr.bass_gain, 0)
        elif tr.bass == "waltz":       # oom-pah-pah: root, then chord on 2 and 3
            add(render_note(bv, base, beat * 0.9, 1.0), start, tr.bass_gain, 0)
            for k in range(1, round(d / beat)):
                for ivl in iv[:3]:
                    add(render_note(Voice("pulse", 0.5, a=0.003, d=0.06, s=0.25, r=0.05, cutoff=2500),
                                    48 + root + ivl + (12 if root + ivl < 5 else 0), beat * 0.35, 1.0),
                        start + k * beat, 0.07, 0.2)
        elif tr.bass == "drone":       # pedal on the chord root with a pulse on beat 1 and the "and" of 2
            add(render_note(bv, base, d * 0.98, 0.7), start, tr.bass_gain, 0)
            for off in (0.0, beat * 1.5, beat * 3):
                if off < d:
                    add(render_note(bv, base - 12 if base - 12 >= 28 else base, beat * 0.4, 0.6), start + off,
                        tr.bass_gain, 0)
        elif tr.bass == "gallop":      # 16th gallop: x . x x
            s16 = beat / 4
            for k in range(round(d / s16)):
                if k % 4 in (0, 2, 3):
                    add(render_note(bv, base + (12 if k % 8 == 6 else 0), s16 * 0.8, 1.0), start + k * s16,
                        tr.bass_gain, 0)

    # arpeggio (16ths)
    if tr.arp:
        s16 = beat / 4
        for start, d, root, iv in timeline:
            b = int(start // bar_len)
            if tr.arp_bars and b not in tr.arp_bars:
                continue
            tones = [12 * (tr.arp_octave + 1) + root + x for x in iv[:3]]
            if tr.arp == "up":
                seqn = tones + [tones[0] + 12]
            elif tr.arp == "updown":
                seqn = tones + [tones[0] + 12, tones[2], tones[1]]
                seqn = seqn[:6]
            else:  # broken
                seqn = [tones[0], tones[2], tones[1], tones[2]]
            for k in range(round(d / s16)):
                add(render_note(tr.arp_voice, seqn[k % len(seqn)], s16 * 0.7, 1.0), start + k * s16,
                    tr.arp_gain, -0.35)

    # pad
    if tr.pad:
        pv = Voice("saw", a=0.5, d=0.3, s=0.8, r=0.6, detune=9, cutoff=1400)
        for start, d, root, iv in timeline:
            for x in iv[:3]:
                m = 12 * 5 + root + x
                add(render_note(pv, m if m < 72 else m - 12, d * 0.98, 1.0), start, tr.pad_gain, 0.0)

    # drums
    if tr.drums:
        steps = tr.beats * 4
        s16 = beat / 4
        for b in range(nbars):
            lanes = dict(tr.drums)
            if b in tr.drum_fills:
                lanes.update(tr.drum_fills[b])
            for lane, pats in lanes.items():
                pat = pats[b % len(pats)] if isinstance(pats, list) else pats
                pat = pat.replace(" ", "")
                for k, ch in enumerate(pat[:steps]):
                    if ch == ".":
                        continue
                    fn, g, pan = DRUMS[ch]
                    vel = 1.0 if k % 4 == 0 else 0.8
                    swing = s16 * 0.12 if (k % 2 == 1 and lane in ("h", "x")) else 0
                    add(fn() * vel, b * bar_len + k * s16 + swing, g * tr.drum_gain, pan)

    # room + fold the tail back onto the start: seamless loop
    if tr.reverb:
        L = reverb(L, 0.45, tr.reverb)
        R = reverb(R, 0.5, tr.reverb)
    n = seconds(loop)
    out = np.stack([L, R], axis=1)
    loop_buf = out[:n].copy()
    tail = out[n:]
    loop_buf[: len(tail)] += tail[: n]
    # gentle glue: a soft clip on the loudest peaks only
    loop_buf = np.tanh(loop_buf / max(1e-6, np.max(np.abs(loop_buf))) * 1.1)
    return loop_buf


def loudness(path: str) -> float:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])


# ----------------------------------------------------------------------------- the score

def lead(**kw):
    return Voice("pulse", 0.25, a=0.012, d=0.12, s=0.65, r=0.09, vib=0.010, cutoff=6000, **kw)


C_MAJ = [0, 2, 4, 5, 7, 9, 11]


def T(pcs, root):
    return sorted((p + root) % 12 for p in pcs)


TRACKS: dict[str, Track] = {}

# Whisperwood (overworld forest): bright, adventurous, G major, 24 bars.
TRACKS["forest"] = Track(
    "forest", bpm=124, beats=4, scale=T(C_MAJ, 7),
    chords="G | D | Em | C | G | D | C | D |"
           "G | D | Em | C | G | D | C D | G |"
           "Em | C | G | D | Em | C | Am | D",
    parts=[Part(
        "D5 . G5 . A5 . B5 . | A5 . . . F#5 . D5 . | E5 . G5 . B5 . A5 G5 | A5 . . . . . _ _ |"
        "D5 . G5 . A5 . B5 . | D6 . . . C6 B5 A5 . | G5 . E5 . C6 . B5 A5 | A5 . . . . . _ _ |"
        "D5 . G5 . A5 . B5 . | A5 . . . F#5 . D5 . | E5 . G5 . B5 . A5 G5 | A5 . . . . . _ _ |"
        "D5 . G5 . A5 . B5 . | D6 . . . C6 B5 A5 . | E6 . D6 . C6 . A5 . | G5 . . . . . _ _ |"
        "B5 . . A5 G5 . E5 . | G5 . . . E5 . C5 . | D5 . G5 . B5 . D6 . | A5 . . . F#5 . A5 . |"
        "B5 . . A5 G5 . E5 . | E6 . . D6 C6 . G5 . | A5 . C6 . E6 . D6 C6 | D6 . . . A5 . F#5 . ",
        lead(), gain=0.42, pan=-0.1, echo=0.25)],
    bass="drive", bass_gain=0.75,
    arp="updown", arp_bars=tuple(range(8, 24)), arp_gain=0.13,
    drums={"k": ["k.......k.k....."], "s": ["....s.......s..."],
           "h": ["h.h.h.h.h.h.h.hh"]},
    drum_fills={7: {"T": "........TT.T....", "t": "............t.t."}, 15: {"s": "....s.......ssss"},
                23: {"T": "........T.T.", "t": "..........t.tt.t", "s": "....s..........."}},
    drum_gain=0.5, reverb=0.18,
)
# second voice in the B section: the melody a third below
TRACKS["forest"].parts.append(Part(
    "_ _ _ _ _ _ _ _ |" * 16 +
    "B5 . . A5 G5 . E5 . | G5 . . . E5 . C5 . | D5 . G5 . B5 . D6 . | A5 . . . F#5 . A5 . |"
    "B5 . . A5 G5 . E5 . | E6 . . D6 C6 . G5 . | A5 . C6 . E6 . D6 C6 | D6 . . . A5 . F#5 . ",
    Voice("pulse", 0.5, a=0.01, d=0.1, s=0.5, r=0.08, cutoff=3500), gain=0.2, harmony=True,
    harmony_only=True, harmony_gain=1.0, pan=-0.05))

# Mossroot Shrine (dungeon): D minor, slow, echoing arpeggios, 16 bars.
TRACKS["shrine"] = Track(
    "shrine", bpm=84, beats=4, scale=T([0, 2, 3, 5, 7, 8, 10], 2),
    chords="Dm | Dm | Bb | Bb | Gm | Gm | A | A | Dm | F | Bb | Gm | Gm | Eb | A | A7",
    parts=[Part(
        "_ _ _ _ _ _ _ _ | _ _ _ _ _ _ _ _ | _ _ _ _ _ _ _ _ | _ _ _ _ _ _ _ _ |"
        "D5 . . . . . Bb4 . | C5 . D5 . . . _ _ | E5 . . . C#5 . . . | A4 . . . . . _ _ |"
        "F5 . . . E5 . D5 . | C5 . . . A4 . C5 . | D5 . . . F5 . . . | G5 . . . F5 . D5 . |"
        "D5 . . . . . _ _ | Eb5 . . . G5 . Bb5 . | A5 . . . G5 . E5 . | C#5 . . . . . _ _",
        Voice("pulse", 0.5, a=0.03, d=0.2, s=0.55, r=0.25, vib=0.012, cutoff=3200),
        gain=0.34, pan=0.1, echo=0.45)],
    bass="long", bass_gain=0.7,
    arp="updown", arp_gain=0.16, arp_octave=4,
    arp_voice=Voice("pulse", 0.125, a=0.002, d=0.15, s=0.2, r=0.15, cutoff=3000),
    pad=True, pad_gain=0.07,
    drums={"k": ["k..............."], "h": ["......h.......h."], "t": ["................", "..........t....."]},
    drum_gain=0.35, reverb=0.4, lufs=-18.0,
)

# Gorrak the Goblin Chief: E minor, fast and driving, 16 bars.
TRACKS["boss"] = Track(
    "boss", bpm=152, beats=4, scale=T([0, 2, 3, 5, 7, 8, 10], 4),
    chords="Em | Em | C | D | Em | Em | F | B | Am | Am | Em | Em | C | D | B | B",
    parts=[Part(
        "E5 . . . G5 . F#5 . | E5 . B4 . . . . . | C5 . E5 . G5 . F#5 E5 | F#5 . . . D5 . . . |"
        "E5 . . . G5 . B5 . | A5 G5 F#5 . E5 . . . | F5 . . . A5 . C6 . | B5 . . . D#5 . F#5 . |"
        "A5 . . . C6 . B5 A5 | E5 . . . . . A5 . | G5 . . . F#5 . E5 . | B4 . . . . . . . |"
        "C5 . E5 . G5 . C6 . | D6 . . . C6 . A5 . | B5 . . . A5 . F#5 . | D#5 . . . F#5 . B5 . ",
        Voice("pulse", 0.5, a=0.005, d=0.1, s=0.7, r=0.05, vib=0.008, cutoff=5000),
        gain=0.36, pan=-0.1, echo=0.15, harmony=True, harmony_gain=0.35)],
    bass="gallop", bass_gain=0.7,
    bass_voice=Voice("pulse", 0.5, a=0.003, d=0.05, s=0.8, r=0.03, cutoff=1200),
    arp="broken", arp_gain=0.1, arp_octave=4,
    drums={"k": ["k.....k.k.......", "k.....k.k...k..."], "s": ["....s.......s..."],
           "h": ["hhhhhhhhhhhhhhhh"]},
    drum_fills={7: {"t": "..........tt.tt.", "T": "........TT..T..."}, 15: {"s": "....s...ssssssss"},
                0: {"c": "c..............."}, 8: {"c": "c..............."}},
    drum_gain=0.55, reverb=0.15,
)

# Village (Thistledown, between the forest and Dunegate Pass): cosy F major waltz, 16 bars.
TRACKS["village"] = Track(
    "village", bpm=138, beats=3, scale=T(C_MAJ, 5),
    chords="F | C | Dm | Bb | F | C | Bb C | F | Bb | F | Gm | C | F | Dm | Gm C | F",
    parts=[Part(
        "C5 . F5 . A5 . | G5 . . . E5 . | F5 . A5 . D6 . | C6 . . . Bb5 A5 |"
        "A5 . G5 . F5 . | E5 . G5 . C6 . | D6 . . C6 . Bb5 | A5 . . . . _ |"
        "D5 . F5 . Bb5 . | A5 . . . F5 . | G5 . Bb5 . D6 . | C6 . . . G5 . |"
        "A5 . C6 . F6 . | F6 . E6 . D6 . | Bb5 . A5 G5 . . | F5 . . . . _",
        Voice("pulse", 0.5, a=0.02, d=0.15, s=0.5, r=0.15, vib=0.012, cutoff=2600),
        gain=0.42, pan=-0.05, echo=0.2),
        Part(
        "_ _ _ _ _ _ |" * 8 +
        "D5 . F5 . Bb5 . | A5 . . . F5 . | G5 . Bb5 . D6 . | C6 . . . G5 . |"
        "A5 . C6 . F6 . | F6 . E6 . D6 . | Bb5 . A5 G5 . . | F5 . . . . _",
        Voice("tri", a=0.01, d=0.1, s=0.6, r=0.1), gain=0.3, harmony=True, harmony_only=True,
        harmony_gain=1.0, pan=0.0)],
    bass="waltz", bass_gain=0.8,
    drums={"k": ["k..........."], "x": ["....x...x...", "....x...x.x."]},
    drum_gain=0.45, reverb=0.25,
)

# Dunegate Pass and the desert: E phrygian dominant, hand drums, 16 bars.
TRACKS["desert"] = Track(
    "desert", bpm=100, beats=4, scale=T([0, 1, 4, 5, 7, 8, 10], 4),
    chords="E | E | F | E | Dm | Dm | F E | E | Am | Am | G | F | E | F | G F | E",
    parts=[Part(
        "E5 . F5 . G#5 . . . | A5 . G#5 . F5 . E5 . | F5 . . . A5 . C6 . | B5 . . . G#5 . . . |"
        "A5 . . . F5 . D5 . | E5 . F5 . D5 . . . | C5 . D5 . E5 . . . | E5 . . . . . _ _ |"
        "A5 . . . C6 . B5 . | A5 . G#5 . A5 . E5 . | D6 . . . C6 . B5 . | C6 . A5 . F5 . . . |"
        "G#5 . . . B5 . . . | A5 . G#5 . F5 . . . | G5 . F5 . E5 . D5 . | E5 . . . . . _ _",
        Voice("pulse", 0.25, a=0.01, d=0.12, s=0.6, r=0.12, vib=0.02, vib_rate=6.5, cutoff=4200, slide=0.04),
        gain=0.4, pan=0.0, echo=0.3)],
    bass="drone", bass_gain=0.65,
    arp="broken", arp_gain=0.08, arp_octave=4, arp_bars=tuple(range(8, 16)),
    pad=True, pad_gain=0.05,
    drums={"d": ["d.....d...d....."], "e": ["...e.e....e.e.ee", "...e.e....e..e.e"], "x": ["x.x.x.x.x.x.x.x."]},
    drum_gain=0.55, reverb=0.25,
)

# Title screen: heroic D major, 16 bars.
TRACKS["title"] = Track(
    "title", bpm=92, beats=4, scale=T(C_MAJ, 2),
    chords="D | A | Bm | G | D | G | Em | A | G | A | F#m | Bm | G | A | Bm G | A",
    parts=[Part(
        "D5 . . . A5 . . . | A5 . G5 F#5 E5 . . . | F#5 . . . B5 . . . | B5 . A5 G5 A5 . . . |"
        "D5 . . . A5 . D6 . | D6 . . C#6 B5 . G5 . | E5 . F#5 . G5 . B5 . | A5 . . . . . _ _ |"
        "B5 . . . G5 . B5 . | C#6 . . . A5 . C#6 . | D6 . . . C#6 . A5 . | F#5 . . . . . F#5 G5 |"
        "A5 . . . B5 . A5 G5 | F#5 . . . E5 . D5 E5 | F#5 . . . G5 . . . | A5 . . . . . _ _",
        lead(), gain=0.42, pan=-0.1, echo=0.3, harmony=True, harmony_gain=0.4)],
    bass="march", bass_gain=0.75,
    arp="up", arp_gain=0.12,
    drums={"k": ["k.......k......."], "s": ["....s.......s.s.", "....s.......ssss"], "h": ["..h...h...h...h."]},
    drum_fills={0: {"c": "c..............."}, 8: {"c": "c..............."}},
    drum_gain=0.45, reverb=0.3,
)


def main(names: list[str]) -> None:
    os.makedirs(OUT, exist_ok=True)
    for name in names or list(TRACKS):
        x = render(TRACKS[name])
        path = os.path.join(OUT, name + ".ogg")
        write_ogg(path, x * 0.5, 4, normalize_peak=False)
        gain = 10 ** ((TRACKS[name].lufs - loudness(path)) / 20) * 0.5
        write_ogg(path, x * min(gain, 0.98), 4, normalize_peak=False)
        print(f"{name:10s} {len(x) / SR:6.1f}s  {os.path.getsize(path) // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1:])
