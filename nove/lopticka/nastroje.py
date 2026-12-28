"""The instruments. Every tone is computed from its partials, no samples. tone(name, midi, length, force) -> mono signal."""
import math
import numpy as np

SR = 48000
_cache = {}

# name: (middle of the good range, longest tone in s)
RANGE = {"klavir": 72, "hracia": 85, "marimba": 69, "struna": 69, "zvonky": 84, "kalimba": 74}
LONG = {"klavir": 2.4, "hracia": 2.2, "marimba": 1.1, "struna": 2.0, "zvonky": 2.6, "kalimba": 1.4}


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def noise(seed, n, lo, hi):
    """band of noise, peak 1"""
    f = np.fft.rfft(np.random.default_rng(seed).standard_normal(n)); fr = np.fft.rfftfreq(n, 1 / SR)
    f *= np.clip((fr - lo * 0.7) / (lo * 0.3), 0, 1) * np.clip((hi * 1.3 - fr) / (hi * 0.3), 0, 1)
    x = np.fft.irfft(f, n)
    return x / (np.abs(x).max() + 1e-9)


def _add(tt, f, parts, top=13000):
    """sum of decaying partials (ratio, loudness, decay in s)"""
    w = np.zeros_like(tt)
    for i, (r, a, d) in enumerate(parts):
        if f * r < top:
            w += a * np.sin(2 * np.pi * f * r * tt + 0.7 * i) * np.exp(-tt / d)
    return w


def _klavir(tt, m, v):
    f = hz(m); d0 = 1.5 * (261.6 / f) ** 0.5; w = np.zeros_like(tt)
    for k in range(1, 13):
        fk = f * k * math.sqrt(1 + 0.0004 * k * k)
        if fk > 11000:
            break
        a = k ** -1.25 * math.exp(-fk / (900 + 2300 * v)); d = d0 / (1 + 0.38 * (k - 1))
        env = 0.62 * np.exp(-tt / (0.24 * d)) + 0.38 * np.exp(-tt / d)
        w += a * env * (np.sin(2 * np.pi * fk * tt) + 0.55 * np.sin(2 * np.pi * fk * 1.0007 * tt + 0.5))
    w /= max(np.abs(w[:4800]).max(), 1e-9)
    n = min(len(tt), 1400)
    w[:n] += 0.07 * noise(m, n, 180, 900) * np.exp(-tt[:n] / 0.007)          # felt hammer
    return w, 0.004


def _hracia(tt, m, v):
    f = hz(m)
    p = [(1, 1, 1.0), (1.0022, 0.45, 0.8), (2, 0.13, 0.45), (3.01, 0.05, 0.25), (6.27, 0.13, 0.09), (11.2, 0.04, 0.04)]
    w = _add(tt, f, p)
    n = min(len(tt), 700)
    w[:n] += 0.10 * noise(m, n, 3500, 9000) * np.exp(-tt[:n] / 0.0022)
    return w, 0.0012


def _marimba(tt, m, v):
    f = hz(m); d = 0.40 * (330 / f) ** 0.55
    w = _add(tt, f, [(1, 1, d), (1.0015, 0.3, d * 1.3), (3.98, 0.30 * (0.5 + v), 0.075), (9.7, 0.10 * (0.4 + v), 0.026)])
    n = min(len(tt), 1000)
    w[:n] += 0.22 * noise(m, n, 250, 1100) * np.exp(-tt[:n] / 0.0055)
    return w, 0.0022


def _struna(tt, m, v):
    f = hz(m); w = np.zeros_like(tt); d0 = 1.25 * (220 / f) ** 0.35
    for k in range(1, 26):
        fk = f * k * (1 + 0.00006 * k * k)
        if fk > 11500:
            break
        a = abs(math.sin(math.pi * k * 0.19)) / k ** 1.05 * math.exp(-k * (0.115 - 0.05 * v))
        w += a * np.sin(2 * np.pi * fk * tt + k) * np.exp(-tt * (1 + 0.12 * k + 0.014 * k * k) / d0)
    w /= max(np.abs(w[:4800]).max(), 1e-9)
    n = min(len(tt), 500)
    w[:n] += 0.06 * noise(m, n, 1500, 5000) * np.exp(-tt[:n] / 0.002)
    return w, 0.0014


def _zvonky(tt, m, v):
    f = hz(m)
    w = _add(tt, f, [(1, 1, 1.25), (1.0014, 0.4, 1.6), (2.0, 0.16, 0.8), (2.756, 0.13, 0.30), (5.404, 0.10, 0.12), (8.93, 0.045, 0.05)])
    n = min(len(tt), 500)
    w[:n] += 0.05 * noise(m, n, 4000, 9000) * np.exp(-tt[:n] / 0.0018)
    return w, 0.0016


def _kalimba(tt, m, v):
    f = hz(m)
    w = _add(tt, f, [(1, 1, 0.52), (1.003, 0.35, 0.40), (2.0, 0.09, 0.22), (5.43, 0.16, 0.045), (10.1, 0.04, 0.02)])
    n = min(len(tt), 1600)
    w[:n] += 0.16 * noise(m, n, 160, 480) * np.exp(-tt[:n] / 0.010) + 0.05 * noise(m + 200, n, 2500, 6000) * np.exp(-tt[:n] / 0.002)
    return w, 0.0016


MAKE = dict(klavir=_klavir, hracia=_hracia, marimba=_marimba, struna=_struna, zvonky=_zvonky, kalimba=_kalimba)


def tone(name, m, dur=None, v=0.7):
    """peak about 1, already balanced over the range (high notes are a little softer)"""
    dur = min(dur or LONG[name], LONG[name]); key = (name, m, round(dur, 2), round(v, 1))
    if key not in _cache:
        tt = np.arange(int(dur * SR)) / SR
        w, at = MAKE[name](tt, m, v)
        w = w / max(np.abs(w).max(), 1e-9) * (1 - np.exp(-tt / at)) * np.clip((dur - tt) / min(0.12, dur * 0.3), 0, 1)
        _cache[key] = w * min((hz(m) / 700) ** -0.32, 1.35)
    return _cache[key]


def shift(name, notes):
    """octaves up or down so that the tune lies in the good range of the instrument"""
    return 12 * round((RANGE[name] - float(np.median(notes))) / 12)
