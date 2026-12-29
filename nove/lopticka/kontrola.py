"""Checks an episode file without trusting the planner: replays all flights and compares them with the walls and the score.
Shares no code with plan.py."""
import hashlib, json, math, re, unicodedata
import numpy as np
import noty
from palety import PALETTES
from nastroje import MAKE

TAU = 2 * math.pi
# mechanic: longest wait for the first break, between two breaks, on the last wall (s)
WAIT = {"rings": (4.4, 5.6, 6.6), "split": (4.4, 5.6, 6.6), "duet": (5.2, 5.8, 7.0), "shapes": (7.2, 8.6, 8.6), "bricks": (6.4, 6.8, 7.2),
        "grow": (11.2, 13.2, 13.2), "string": (99, 99, 99)}
USED = {("rings", "ode", "night"), ("split", "elise", "paper"), ("string", "mountain", "pine")}       # ring-001 to ring-003


def score(ep):
    return noty.Score(ep["melody"], fps=30, voices=2 if ep["mechanic"] == "duet" else 1, **ep.get("score", {}))


def at(fl, t, g, T):
    """position and speed at time t, straight from the numbers in the file"""
    i = max(sum(1 for f in fl if f[0] <= t + 1e-9) - 1, 0)
    t0, x, y, vx, vy = fl[i]; u = t - t0
    if t0 >= T - 1e-6:
        g = 2200.0 if g > 0 else 0.0
    return x + vx * u, y + vy * u + 0.5 * g * u * u, vx, vy + g * u


def turned(w, t):
    return w.get("a", 0.0) + w.get("w", 0.0) * (t - w["T"])


def wrap(a):
    return (a + math.pi) % TAU - math.pi


def room_ring(w, x, y, br, t):
    """free space between ball and ring with its gap (negative = inside the ring)"""
    r = math.hypot(x, y); half = w.get("half", 0.0)
    if "open" in w and t < w["open"]:
        half = 0.0
    d = wrap(math.atan2(y, x) - turned(w, t))
    if half <= 0 or abs(d) >= half:
        return abs(r - w["R"]) - w["hw"] - br
    e = [math.hypot(x - w["R"] * math.cos(turned(w, t) + s * half), y - w["R"] * math.sin(turned(w, t) + s * half)) for s in (-1, 1)]
    return min(e) - w["hw"] - br


def room_poly(w, x, y, br, t):
    return min(w["R"] - (x * math.cos(turned(w, t) + j * TAU / w["n"]) + y * math.sin(turned(w, t) + j * TAU / w["n"])) for j in range(w["n"])) - w["hw"] - br


def room_bricks(w, x, y, br, t, gone):
    """distance to the nearest brick that is still there"""
    r, th = math.hypot(x, y), math.atan2(y, x); best = 1e9; wd = TAU / w["n"]
    for j in range(w["n"]):
        if gone.get(j, 1e9) < t - 1e-9:
            continue
        d = abs(wrap(th - turned(w, t) - j * wd)); u = max(abs(r - w["R"]) - w["hw"], 0.0)
        v = max(d - wd / 2, 0.0) * min(r, w["R"]) + (3.2 if d > wd / 2 else 0.0)
        best = min(best, math.hypot(u, v))
    return best - br


def check(ep):
    """-> rows (name, value, good, wanted)"""
    rows = []; p = ep["plan"]; sc = score(ep); mech = ep["mechanic"]; T, C, g = p["T"], p["C"], p["g"]
    say = lambda n, v, ok, w: rows.append((n, v, bool(ok), w))
    say("length", C, 24 <= C <= 34 and abs(C * 30 - round(C * 30)) < 0.01 and abs(C - sc.C) < 0.001, "24 to 34 s, whole frames, same as the score")
    say("rest after the last break", round(C - T, 2), 1.5 <= C - T <= 3.05 and abs(T - sc.T) < 0.001, "1.5 to 3.05 s")
    notes = sc.notes; main = [i for i, n in enumerate(notes) if not n["orn"]]
    say("last note", notes[main[-1]]["m"] % 12, all(n["m"] % 12 == sc.tonic for n in notes if n["t"] >= T - 1e-6 and n["v"] == 0), f"home note {sc.tonic}")
    late, left, jumps, pen, touch, fast, gaps, angle = [], [], [], [], [], [], [], []
    seen, mute, wait_bad = set(), set(), []
    for s in p["sys"]:
        walls = s.get("walls") or s["rings"]; mute |= set(s["mute"]); hits = s["hits"]; gone = {}
        for h in hits:
            seen.add(h[5]); late.append(abs(h[0] - notes[h[5]]["t"]))
            if mech == "bricks" and h[0] < T - 1e-6:
                gone.setdefault((h[3], h[6]), h[0])
        Ts = [w["T"] for w in walls]; first = min(h[0] for h in hits) - 0.2
        d = [Ts[0] - first] + [b - a for a, b in zip(Ts, Ts[1:])]; lim = WAIT[mech]
        if len(Ts) > 1 and (min(d) < 0.5 or d[0] > lim[0] or max(d[1:-1] or [0]) > lim[1] or d[-1] > lim[2]):
            wait_bad.append([round(x, 2) for x in d])
        if abs(Ts[-1] - T) > 1e-6:
            wait_bad.append("last wall")
        for bi, b in enumerate(s["balls"]):
            fl = b["fl"]; mine = [h for h in hits if h[4] == bi]
            for f, n in zip(fl, fl[1:]):
                x, y, vx, vy = at([f], n[0], g, T); jumps.append(math.hypot(x - n[1], y - n[2])); fast.append(max(math.hypot(f[3], f[4]), math.hypot(vx, vy)))
            ts = [h[0] for h in mine]
            gaps += [q - o for o, q in zip(ts, ts[1:]) if q < T - 1e-6]
            rad = lambda t: b["r"]
            if mech == "grow":                          # its size: rad[i] at note i, swelling for tg seconds after the note before
                hs = np.array(ts); rr = b["rad"]

                def rad(t, hs=hs, rr=rr):
                    n = int(np.searchsorted(hs, t + 1e-9, side="right"))
                    if n == 0:
                        return rr[0]
                    if n >= len(rr):
                        return rr[-1]
                    return rr[n - 1] + (rr[n] - rr[n - 1]) * min((t - hs[n - 1]) / b["tg"], 1.0)
            # contact exactly at the note
            for h in mine:
                x, y, _, _ = at(fl, h[0] - 1e-7, g, T); w = walls[h[3]]; R = b["r"] if mech != "grow" else rad(h[0] - 1e-6)
                if h[0] >= T - 1e-6 and mech in ("rings", "split", "duet", "string", "bricks"):
                    if h[4] != bi or abs(math.hypot(x, y) - w["R"]) > 60:
                        touch.append((h[0], "end"))
                    continue
                if mech == "shapes":
                    f = turned(w, h[0]) + h[6] * TAU / w["n"]; e = w["R"] - w["hw"] - R - (x * math.cos(f) + y * math.sin(f))
                elif mech == "bricks":
                    e = w["R"] - w["hw"] - R - math.hypot(x, y)
                    if abs(wrap(math.atan2(y, x) - turned(w, h[0]) - h[6] * TAU / w["n"])) > TAU / w["n"] / 2 + 0.02:
                        touch.append((h[0], "wrong brick"))
                else:
                    e = w["R"] - w["hw"] - R - math.hypot(x, y)
                if abs(e) > 1.6:
                    touch.append((h[0], round(e, 1)))
            # never inside a wall
            t0 = fl[0][0]
            for t in np.arange(t0, T - 0.004, 1 / 240):
                x, y, _, _ = at(fl, t, g, T); R = rad(t)
                for k, w in enumerate(walls):
                    if t >= w["T"] - 1e-6:
                        continue
                    if mech == "shapes":
                        q = room_poly(w, x, y, R, t)
                    elif mech == "bricks":
                        q = room_bricks(w, x, y, R, t, {j: tt for (kk, j), tt in gone.items() if kk == k})
                    else:
                        q = room_ring(w, x, y, R, t)
                    if q < -2.2:
                        pen.append((round(float(t), 2), k, round(q, 1)))
            # does a bounce look like a bounce? angle between the real way on and the mirrored one
            if mech in ("rings", "split", "duet"):
                for f, n in zip(fl, fl[1:]):
                    if n[0] >= T - 1e-6:
                        break
                    x, y, vx, vy = at([f], n[0], g, T); r = math.hypot(x, y) or 1; nx, ny = x / r, y / r; dot = vx * nx + vy * ny
                    mx, my = vx - 2 * dot * nx, vy - 2 * dot * ny
                    angle.append(abs(wrap(math.atan2(n[4], n[3]) - math.atan2(my, mx))) * 180 / math.pi)
        if mech == "shapes":
            for a, b in zip(walls, walls[1:]):
                if b["R"] < a["R"] / math.cos(math.pi / a["n"]) + 2 * a["hw"]:
                    pen.append(("walls overlap", a["R"], b["R"]))
            for k, w in enumerate(walls):               # it may only break when every side is lit
                if len({h[6] for h in hits if h[3] == k}) != w["n"]:
                    wait_bad.append(f"shape {k} breaks too early")
    say("a hit for every note", f"{len(seen)} of {len(main)}, {len(mute)} without a ball", seen | mute == set(main) and len(mute) <= 0.09 * len(main), "all, at most 9 % without a ball")
    say("hits on time", f"{max(late) * 1000:.1f} ms", max(late) < 0.001, "< 1 ms")
    say("flights without a jump", f"{max(jumps):.2f} px", max(jumps) < 1.0, "< 1 px")
    say("ball touches the wall at the note", touch[:4], not touch, "none missing")
    say("ball never inside a wall", pen[:4], not pen, "none")
    say("breaks", wait_bad, not wait_bad, f"waits at most {WAIT[mech]} s")
    say("shortest time between two hits of a ball", round(min(gaps), 3), min(gaps) >= 0.165, ">= 0.165 s")
    say("fastest ball", round(max(fast)), max(fast) <= 2700, "<= 2700 px/s")
    if angle:
        say("bounces look natural", f"{np.mean(angle):.0f} deg off on average, worst {max(angle):.0f}", np.mean(angle) <= 34, "<= 34 on average")
    return rows


def fingerprint(ep):
    """the same number on every machine = the same balls at the same places in every frame"""
    p = ep["plan"]; q = []
    for s in p["sys"]:
        for b in s["balls"]:
            for i in range(int(round(p["C"] * 30))):
                if i / 30 >= b["fl"][0][0]:
                    q.append("%.1f %.1f" % at(b["fl"], i / 30, p["g"], p["T"])[:2])
        q += ["%.3f %d %d" % (h[0], h[3], h[5]) for h in s["hits"]]
    return hashlib.sha256(";".join(q).encode()).hexdigest()[:16]


def plain(s):
    """lower case without accents"""
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def check_all(folder):
    """every episode file: plan, texts, and the rules between neighbours. -> number of problems"""
    eps = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(folder.glob("*.json"))]; bad = 0

    def no(slug, why):
        nonlocal bad
        bad += 1; print(f"FAIL {slug}: {why}", flush=True)

    combos = {}; titles = {}; caps = {}; numbers = []
    for i, e in enumerate(eps):
        s = e["slug"]
        if not re.fullmatch(r"ring-\d{3}-[a-z0-9-]+", s):
            no(s, "slug")
        numbers.append(int(s[5:8]))
        for r in check(e):
            if not r[2]:
                no(s, f"{r[0]}: {r[1]} (want {r[3]})")
        key = (e["mechanic"], e["melody"], e["palette"])
        if key in USED or key in combos:
            no(s, f"same mechanic, melody and palette as {combos.get(key, 'one of the first three')}")
        combos[key] = s
        if e["palette"] not in PALETTES or e["instrument"] not in MAKE or e.get("instrument2", e["instrument"]) not in MAKE:
            no(s, "unknown palette or instrument")
        t = e["title"].strip(); c = e["caption"].strip(); tags = e["tags"].split()
        if not 3 <= len(t) <= 60 or "#" in t:
            no(s, f"title has {len(t)} characters")
        if t.lower() in titles or c.lower() in caps:
            no(s, "text used before")
        titles[t.lower()] = caps[c.lower()] = s
        tune = noty.T[e["melody"]]; said = plain(c.rsplit("Tune: ", 1)[-1])
        who = "old" if tune["by"].startswith("an old") else plain(tune["by"].replace(" II", "").split()[-1])
        if "Tune: " not in c or who not in said or not any(w in said for w in re.findall(r"[a-z]{3,}", plain(tune["title"]).replace("the ", ""))):
            no(s, f"the caption does not name the tune: {tune['title']}, {tune['by']}")
        if not 3 <= len(tags) <= 5 or not all(re.fullmatch(r"#[a-z0-9]+", x) for x in tags):
            no(s, f"hashtags {tags}")
        if i:
            q = eps[i - 1]
            for k in ("mechanic", "melody", "palette"):
                if q[k] == e[k]:
                    no(s, f"same {k} as the episode before")
    if len(set(numbers)) != len(numbers):
        no("numbers", "a number is used twice")
    print(f"{len(eps)} episodes checked, {bad} problems", flush=True)
    return bad
