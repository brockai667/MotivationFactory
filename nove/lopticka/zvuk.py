"""The sound of an episode: every bounce plays its note of the score, the chords follow quietly, every broken wall rattles,
the last note comes with the full home chord. The buffer is circular, so the loop has no seam."""
import math, re, subprocess, wave
import numpy as np
from nastroje import SR, hz, noise, tone, shift, LONG


def run(*c):
    r = subprocess.run(c, capture_output=True)
    if r.returncode:
        raise RuntimeError("command failed: " + " ".join(map(str, c[:6])) + "\n" + r.stderr.decode("utf-8", "ignore")[-1500:])
    return r.stderr.decode("utf-8", "ignore")


class Mix:
    def __init__(self, dur):
        self.n = int(round(dur * SR)); self.a = np.zeros((self.n, 2)); self.wet = np.zeros((self.n, 2))

    def add(self, t, sig, pan=0.0, gain=1.0, send=0.25):
        i = int(round(t * SR)) % self.n
        l = math.cos((pan + 1) * math.pi / 4) * gain * 1.414
        r = math.sin((pan + 1) * math.pi / 4) * gain * 1.414
        st = np.stack([sig * l, sig * r], 1)
        idx = (np.arange(len(sig)) + i) % self.n
        self.a[idx] += st; self.wet[idx] += st * send

    def render(self, room=0.42):
        rng = np.random.default_rng(3)
        m = int(1.9 * SR); tt = np.arange(m) / SR
        out = self.a.copy()
        for c in range(2):                             # a smooth room, applied around the loop
            ir = rng.standard_normal(m) * np.exp(-tt / room) * np.clip(tt / 0.012, 0, 1)
            ir = np.convolve(ir, np.hanning(26) / np.hanning(26).sum(), mode="same")
            ir /= np.sqrt((ir ** 2).sum())
            pad = np.zeros(self.n); pad[:m] = ir
            out[:, c] += np.fft.irfft(np.fft.rfft(self.wet[:, c]) * np.fft.rfft(pad), self.n)
        return out


def below(root, kind, top, n=3):
    """the notes of the chord in close position under the note top"""
    out = [q for q in range(top - 1, top - 30, -1) if (q - root) % 12 in kind]
    return out[:n][::-1]


def mix(ep, sc):
    p = ep["plan"]; C, T = p["C"], p["T"]; M = Mix(C)
    inst = [ep["instrument"], ep.get("instrument2", ep["instrument"])]
    rng = np.random.default_rng(ep["seed"] + 5)
    voices = sorted({n["v"] for n in sc.notes})
    up = {v: shift(inst[v], [n["m"] for n in sc.notes if n["v"] == v and not n["soft"]]) for v in voices}
    where = {}                                         # note -> where its ball hits
    mute = set()
    for s in p["sys"]:
        mute |= set(s["mute"])
        for h in s["hits"]:
            where.setdefault(h[5], (s["c"][0] + h[1]) / 540)
    events = []
    # the tune
    for i, n in enumerate(sc.notes):
        v = n["v"]; m = n["m"] + up[v]; last = n["t"] >= T - 1e-6
        gap = min((q["t"] for q in sc.notes[i + 1:] if q["v"] == v and not q["orn"]), default=n["t"] + 3) - n["t"]
        ring = {"klavir": 0.55, "hracia": 1.1, "marimba": 0.6, "struna": 0.8, "zvonky": 1.1, "kalimba": 0.7}[inst[v]]
        dur = LONG[inst[v]] if last else min(max(n["d"], gap) + ring, LONG[inst[v]])
        g = 0.45 if n["soft"] else 0.60 if n["orn"] else 0.62 if i in mute else 1.0
        g *= 1.0 if v == 0 else 0.62
        beat = any(abs(n["t"] - b) < 0.01 for b in sc.bars)
        g *= (1.06 if beat else 0.95) * (1.0 + 0.10 * (n["t"] / T))          # a small swell towards the end
        pan = float(np.clip(where.get(i, 0.0), -1, 1)) * 0.45
        M.add(n["t"], tone(inst[v], m, dur, 0.85 if g > 0.9 else 0.5), pan, 0.235 * g, 0.27)
        events.append((n["t"], m, v, n["soft"] or n["orn"] or i in mute))
        if i in where and not last:                    # the touch itself: short and dry
            k = int(rng.integers(4)); lo = {"bricks": 700, "shapes": 1500}.get(ep["mechanic"], 1900)
            x = noise(900 + k, 1500, lo, lo * 2.4) * np.exp(-np.arange(1500) / SR / (0.011 if ep["mechanic"] == "bricks" else 0.005))
            M.add(n["t"], x, pan, 0.075 if ep["mechanic"] == "bricks" else 0.030, 0.25)
    # chords: a bass note and a soft pad at every change
    ch = []
    for t, r, k in sc.chords:
        if t >= T - 0.02:
            break
        if not ch or (r, k) != (ch[-1][1], ch[-1][2]):
            ch.append((max(t, 0.0), r, k))
    ends = [c[0] for c in ch[1:]] + [T]
    tt_all = np.arange(M.n) / SR
    for (t, r, k), e in zip(ch, ends):
        b = 36 + (r - 36) % 12
        b = b + 12 if b < 40 else b
        if e - t > 0.25:
            M.add(t, tone("klavir", b, min(e - t + 0.5, 2.4), 0.6), 0, 0.105, 0.12)
        dur = e - t + 0.7; tt = np.arange(int(dur * SR)) / SR
        env = np.clip(tt / 0.35, 0, 1) ** 1.5 * np.clip((dur - tt) / 0.7, 0, 1) ** 1.5
        for j, x in enumerate(k[:3]):
            m = 55 + (r + x - 55) % 12; w = np.zeros_like(tt)
            for q, a in ((1, 1.0), (2, 0.28), (3, 0.12), (4, 0.05)):
                w += a * (np.sin(2 * np.pi * hz(m) * q * 1.0016 * tt) + np.sin(2 * np.pi * hz(m) * q * 0.9984 * tt + 1))
            M.add(t, w * env, (j - 1) * 0.55, 0.0098 * ep.get("pad", 1.0), 0.5)
    # walls that break
    end_m = max((e for e in events if e[0] >= T - 1e-6 and e[2] == 0), default=events[-1], key=lambda e: e[1])[1]
    breaks = sorted({round(w["T"], 3) for s in p["sys"] for w in (s.get("walls") or s["rings"])})
    for t in breaks:
        final = t >= T - 0.002; z = 1.35 if final else 1.0
        x = noise(int(rng.integers(1e6)), int(0.12 * SR), 2000, 6000); tt = np.arange(len(x)) / SR
        M.add(t, x * np.exp(-tt / 0.032), 0, 0.060 * z, 0.4)
        n = int((1.1 if final else 0.75) * SR); sh = noise(int(rng.integers(1e6)), n, 3500, 9000); ticks = np.zeros(n)
        for _ in range(70 if final else 42):           # the pieces fall
            at = rng.exponential(0.20 if final else 0.14); i = int(at * SR)
            if i + 600 < n:
                ticks[i:i + 600] += np.exp(-np.arange(600) / 85.0) * rng.uniform(0.2, 1.0) * math.exp(-at / 0.32)
        M.add(t, sh * ticks, rng.uniform(-0.3, 0.3), 0.040 * z, 0.5)
        tt = np.arange(int(0.32 * SR)) / SR            # the weight of the hit
        M.add(t, np.sin(2 * np.pi * (52 * tt + 70 * 0.04 * (1 - np.exp(-tt / 0.04)))) * np.exp(-tt / (0.12 if final else 0.085)) * (1 - np.exp(-tt / 0.004)),
              0, 0.17 * z, 0.1)
        if final:
            continue
        r, k = sc.chord_at(t)                          # a quick chord upwards under the note
        top = min((e for e in events if abs(e[0] - t) < 0.03 and e[2] == 0), default=(0, end_m), key=lambda e: abs(e[0] - t))[1]
        for j, m in enumerate(below(r, k, top, 4)):
            M.add(t + 0.018 * j, tone(inst[0], m, 1.0, 0.5), (j - 1.5) * 0.25, 0.066, 0.35)
    # home: the full chord under the last note, then a soft run upwards while everything is built again
    r, k = sc.chord_at(T); r = sc.tonic
    low = 36 + (r - 36) % 12
    for j, m in enumerate([low + (12 if low < 40 else 0)] + below(r, k, end_m, 4)):
        M.add(T + 0.012 * j, tone("klavir" if j == 0 else inst[0], m, 2.6, 0.7), (j - 2) * 0.22, 0.13 if j == 0 else 0.10, 0.38)
    steps = [end_m - 24 + q for q in range(0, 26) if (end_m - 24 + q - r) % 12 in k[:3]]
    n = min(len(steps), 7)
    for j in range(n):
        M.add(T + 0.62 + j * min(0.13, (C - T - 0.8) / n), tone(inst[0], steps[j], 1.0, 0.4), (j / n - 0.5) * 0.6, 0.034, 0.5)
    air = np.stack([noise(71, M.n, 120, 900), noise(72, M.n, 120, 900)], 1)
    M.a += air * 0.005 * (0.8 + 0.2 * np.sin(2 * np.pi * tt_all / C * 3))[:, None]
    return M.render(), events


# ------------------------------------------------------------------ loudness
def write_wav(path, a):
    pcm = (np.clip(a, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


def limit(x, ceil=0.74):
    """look-ahead peak limiter: the gain dips smoothly around a peak, the wave itself is never bent"""
    need = np.minimum(1.0, ceil / (np.abs(x).max(axis=1) + 1e-12)); n = 480
    pad = np.pad(need, (n, n), mode="wrap")
    low = np.lib.stride_tricks.sliding_window_view(pad, 2 * n + 1).min(axis=1)
    win = np.hanning(n + 1); win /= win.sum()
    return x * np.convolve(np.pad(low, (n // 2, n // 2), mode="wrap"), win, mode="valid")[:, None]


def loudness(path):
    t = run("ffmpeg", "-nostdin", "-hide_banner", "-i", str(path), "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-").split("Summary:")[-1]
    return float(re.search(r"I:\s+(-?[\d.]+)", t)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", t)[1])


def master(a, path, target=-15.0):
    """one constant gain to the target loudness, then the smooth limiter -> how deep the limiter had to go (dB)"""
    a = a / max(np.abs(a).max(), 1e-9) * 0.7; gain = 0.0
    for _ in range(6):
        write_wav(path, limit(a * 10 ** (gain / 20)))
        I, _tp = loudness(path)
        if abs(I - target) < 0.25:
            break
        gain += target - I
    y = a * 10 ** (gain / 20); g = np.abs(limit(y)).max(axis=1) / np.maximum(np.abs(y).max(axis=1), 1e-9)
    big = np.abs(y).max(axis=1) > 0.3
    return I, 20 * math.log10(max(g[big].min(), 1e-9)), float((g[big] < 0.8).mean())


# ------------------------------------------------------------------ is the tune really there?
def decode(path):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.float32).astype(float)


def heard(path, events, C):
    """listens to the finished file: at every onset, which pitch got louder? -> share of the main notes found, list of the missed ones"""
    x = decode(path); x = np.concatenate([x[-SR:], x, x[:SR]]); N = 8192
    ev = [e for e in events if e[2] == 0]; ms = [e[1] for e in ev]
    cand = np.arange(min(ms) - 4, max(ms) + 5); fr = np.fft.rfftfreq(N * 2, 1 / SR); win = np.hanning(N)

    def spec(t):
        i = int((t + 1) * SR); s = x[i:i + N]
        return np.abs(np.fft.rfft(s * win, N * 2)) if len(s) == N else np.zeros(N + 1)

    def amp(S, f):
        i = int(round(f / fr[1])); return S[max(i - 3, 0):i + 4].max()

    ok, miss = 0, []
    main = [e for e in ev if not e[3]]
    for t, m, v, soft in main:
        same = {e[1] + q for e in events if abs(e[0] - t) < 0.04 and e[1] != m for q in (0, 12, 19, 24)}
        a, b = spec(t + 0.004), spec(t - N / SR - 0.004)
        sal = np.array([amp(a, hz(c)) - 0.75 * amp(b, hz(c)) + 0.25 * (amp(a, 2 * hz(c)) - 0.75 * amp(b, 2 * hz(c)))
                        if c == m or c not in same else -1.0 for c in cand])
        k = int(np.argmax(sal)); mine = sal[int(m - cand[0])]
        if mine >= 0.55 * sal[k] and mine > 0:
            ok += 1
        else:
            miss.append((round(t, 2), int(m), int(cand[k])))
    return ok / max(len(main), 1), miss
