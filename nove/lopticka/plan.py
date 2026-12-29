"""Plans the flights so that every bounce lands exactly on its note. Runs on the PC only and writes the finished plan into
nove/epizody/<slug>.json; the cloud just replays it, so the episode is the same on every machine.

python plan.py <slug> [<slug> ...]      plan these episodes of zoznam.py again
python plan.py all                      plan every episode that has no file yet
"""
import json, math, sys, time
from pathlib import Path
import numpy as np
import hladaj, noty

EP = Path(__file__).resolve().parent.parent / "epizody"
FPS = 30
D2R = math.pi / 180
TAU = 2 * math.pi


def r4(x): return round(float(x), 4)
def r2(x): return round(float(x), 2)


# ------------------------------------------------------------------ which notes break a wall
def choose_breaks(h, sc, K, w=None, need=None, first=(0.7, 4.2), wait=(1.5, 5.3), last=6.4, most=None):
    """indices of the notes on which walls 0..K-2 break (wall K-1 breaks on the last note): even steps, phrase starts first"""
    n = len(h); T = h[-1]; t00 = h[0] - 0.2          # a voice that enters later starts its own clock
    w = np.array(w or [0.7] + [1.0] * (K - 1), float)
    seg = w / w.sum() * (T - t00)
    marks, bars = np.array(sc.marks or [-9]), np.array(sc.bars)
    pos = np.array([0 if abs(marks - t).min() < 0.02 else (0.5 if abs(bars - t).min() < 0.02 else 2.0) for t in h])
    pos += np.array([0.0] + [1.2 if b - a < 0.17 else 0.0 for a, b in zip(h, h[1:])])
    need = need or [2] * K; most = most or [9999] * K
    INF = 1e9
    best = {(-1, -1): (0.0, None)}
    layers = [{-1: (0.0, None)}]
    for k in range(K - 1):
        cur = {}
        for i in range(n - 1):
            for p, (c, _) in layers[-1].items():
                tp = h[p] if p >= 0 else t00
                d = h[i] - tp
                if i - p < need[k] or i - p > most[k] or i <= p:
                    continue
                lo, hi = first if k == 0 else wait
                if not lo <= d <= hi:
                    continue
                cc = c + ((d - seg[k]) / 0.8) ** 2 + pos[i]
                if cc < cur.get(i, (INF,))[0]:
                    cur[i] = (cc, p)
        layers.append(cur)
    end = min(((c + ((T - h[i] - seg[K - 1]) / 0.8) ** 2, i) for i, (c, _) in layers[-1].items()
               if need[K - 1] <= n - 1 - i <= most[K - 1] and T - h[i] <= last), default=None)
    if end is None:
        raise ValueError("no way to place the breaks")
    out = [end[1]]
    for k in range(K - 1, 1, -1):
        out.append(layers[k][out[-1]][1])
    return out[::-1]


def flights(t0, P0, ts, pos, g):
    """[t, x, y, vx, vy] of every flight, speeds computed from the rounded numbers"""
    out = []
    t, (x, y) = r4(t0), (r2(P0[0]), r2(P0[1]))
    for tt, q in zip(ts, pos):
        tt = r4(tt); d = tt - t; qx, qy = r2(q[0]), r2(q[1])
        out.append([t, x, y, r2((qx - x) / d), r2((qy - y) / d - 0.5 * g * d)])
        t, x, y = tt, qx, qy
    return out


def after(fl, T, Q, g, keep=1.0):
    """the way on after the last wall is gone"""
    t, x, y, vx, vy = fl[-1]
    return [r4(T), r2(Q[0]), r2(Q[1]), r2(vx * keep), r2((vy + g * (T - t)) * keep)]


def natural(ts, t0, rooms, vmax):
    """the speed that fits the size of the room and the time to the next note"""
    d = np.diff(np.concatenate([[t0], ts]))
    return np.clip(1.25 * np.asarray(rooms) / d, 120, vmax)


# ------------------------------------------------------------------ rings with a gap (one or more balls, one or two systems)
def ring_layout(o):
    K = o.get("rings", 7)
    r0, r1 = o.get("r0", 170), o.get("r1", 482)
    R = np.linspace(r0, r1, K)
    hw = o.get("hw", 9.0); br = o.get("br", 24.0)
    gH = np.array([o.get("gap", 26) * D2R * (170 / r) ** 0.45 for r in R]) * (br + hw + 4) / 37
    return K, R, hw, br, gH


def solve_rings(balls, brkT, R, hw, br, gH, g, seed, tries=24, polish=36, v=1000, vmax=1750, exit_=(25, 155), smir=18, wrange=(0.4, 1.0)):
    """balls: dict(t0, P0 or parent (ball, event), et, ek, er). Tries gap angles and turning speeds, keeps the best."""
    K = len(R); rng = np.random.default_rng(seed)

    def draw():
        a = rng.uniform(0, TAU, K); a[K - 1] = rng.uniform(exit_[0], exit_[1]) * D2R
        s = rng.choice([-1, 1]); w = rng.uniform(wrange[0], wrange[1], K) * s * (-1) ** np.arange(K)
        return a, w

    def run(a, w, B, A, sd):
        tot, res = 0.0, []
        for bi, b in enumerate(balls):
            P0 = np.array(b["P0"] if "P0" in b else res[b["parent"][0]][b["parent"][1]], float)
            rooms = R[b["er"]] - hw - br
            vn = natural(b["et"], b["t0"], rooms, v * 1.05 ** b["er"])
            near = 150 * (rooms / 440) ** 0.8
            c, pos, reach = hladaj.circles(b["et"], b["ek"], b["er"], np.full(len(b["et"]), br), brkT, R, hw, a, w, gH,
                                           np.full(K, -9.0), P0, np.zeros(2), False, b["t0"], g, vn, vmax, smir * D2R, near, 0.0,
                                           B, A, sd * 31 + bi)
            if c >= 1e8:
                return 1e9 - reach, None
            tot += c; res.append(pos)
        return tot, res

    best = (1e10, None, None, None)
    for i in range(tries):
        a, w = draw(); c, res = run(a, w, 60, 54, seed + i)
        if c < best[0]:
            best = (c, a, w, res)
    for i in range(polish):
        a, w = best[1].copy(), best[2].copy(); k = rng.integers(K)
        if rng.random() < 0.6:
            a[k] = a[k] + rng.normal(0, 0.6) if k < K - 1 else np.clip(a[k] + rng.normal(0, 0.4), exit_[0] * D2R, exit_[1] * D2R)
        else:
            w[k] = np.sign(w[k]) * rng.uniform(*wrange)
        c, res = run(a, w, 80, 60, seed + 100 + i)
        if c < best[0]:
            best = (c, a, w, res)
    for i in range(5):
        c, res = run(best[1], best[2], 420, 96, seed + 500 + i)
        if c < best[0]:
            best = (c, best[1], best[2], res)
    if best[3] is None:
        raise ValueError("no flight found")
    n = sum(len(b["et"]) for b in balls)
    return best[0] / n, best[1], best[2], best[3]


def assign(h, K, br, start, maxb, rest=0.2):
    """who plays which note: the ball that has waited longest. -> balls with events, notes without a ball"""
    bi = {i: k for k, i in enumerate(br)}
    balls = [dict(last=-1.0, ev=[], born=None) for _ in range(start)]
    k = 0; mute = []; n = len(h)
    for i, t in enumerate(h):
        b = min(range(len(balls)), key=lambda q: balls[q]["last"])
        lastone = i == n - 1
        if not lastone and t - balls[b]["last"] < rest - 1e-6:
            if i in bi:
                raise ValueError("no free ball for a break")
            mute.append(i); continue
        if i in bi:
            balls[b]["ev"].append((i, 1, k)); balls[b]["last"] = t; k += 1
            if len(balls) < maxb:
                balls.append(dict(last=t, ev=[], born=(b, len(balls[b]["ev"]) - 1, i)))
        elif lastone:
            for q, x in enumerate(balls):
                x["ev"].append((i, 2 if q == b else 4, K - 1))
        else:
            balls[b]["ev"].append((i, 0, k)); balls[b]["last"] = t
    # everybody touches the last wall together: drop a hit that comes too short before it
    for x in balls:
        if len(x["ev"]) > 1 and h[-1] - h[x["ev"][-2][0]] < 0.2 and x["ev"][-2][1] == 0:
            mute.append(x["ev"].pop(-2)[0])
    return balls, sorted(mute)


def ring_system(h, idx, sc, o, seed, start=1, maxb=1, g=900.0, lead=0.3):
    """plan of one system of rings for the notes h (idx = their number in the score)"""
    K, R, hw, br, gH = ring_layout(o)
    brk = choose_breaks(h, sc, K, o.get("w"), last=o.get("last", 6.4))
    brkT = np.array([h[i] for i in brk] + [h[-1]])
    bl, mute = assign(h, K, brk, start, maxb)
    balls = []
    for q, b in enumerate(bl):
        ev = b["ev"]
        d = dict(et=np.array([h[e[0]] for e in ev]), ek=np.array([0 if e[1] == 4 else e[1] for e in ev]), er=np.array([e[2] for e in ev]),
                 t0=h[0] - 0.2 - lead if b["born"] is None else h[b["born"][2]])
        if b["born"] is None:
            d["P0"] = (0.0, 0.0)
        else:
            d["parent"] = (b["born"][0], b["born"][1])
        balls.append(d)
    c, a, w, res = solve_rings(balls, brkT, R, hw, br, gH, g, seed, v=o.get("v", 1000), vmax=o.get("vmax", 1750),
                               tries=o.get("tries", 24), polish=o.get("polish", 36),
                               wrange=o.get("turn") or {"beads": (0.09, 0.25), "dashes": (0.20, 0.50)}.get(o.get("look"), (0.4, 1.0)))     # beads that turn fast would flicker
    T = h[-1]; out = []; hits = []
    for q, (b, d, pos) in enumerate(zip(bl, balls, res)):
        P0 = d["P0"] if "P0" in d else res[d["parent"][0]][d["parent"][1]]
        fl = flights(d["t0"], P0, d["et"], pos, g)
        fl.append(after(fl, T, pos[-1], g))
        out.append(dict(r=br, fl=fl))
        for (i, kd, k), p in zip(b["ev"], pos):
            hits.append([r4(h[i]), r2(p[0]), r2(p[1]), int(k + (kd == 1)), q, int(idx[i])])
    hits.sort(key=lambda x: (x[0], x[4]))
    rings = [dict(R=r2(R[k]), hw=hw, half=r4(gH[k]), a=r4(a[k] % TAU), w=r4(w[k]), T=r4(brkT[k])) for k in range(K)]
    return dict(rings=rings, balls=out, hits=hits, cost=round(c, 2), mute=[int(idx[i]) for i in mute])


def hits_of(sc, v=0):
    ix = [i for i, n in enumerate(sc.notes) if n["v"] == v and not n["orn"]]
    return [round(sc.notes[i]["t"], 4) for i in ix], ix


def plan_rings(sc, o, seed):
    h, ix = hits_of(sc)
    s = ring_system(h, ix, sc, o, seed, lead=o.get("lead", 0.3), g=o.get("g", 900))
    return dict(g=o.get("g", 900), sys=[dict(c=[0, 0], **s)])


def plan_split(sc, o, seed):
    h, ix = hits_of(sc)
    s = ring_system(h, ix, sc, o, seed, start=o.get("start", 1), maxb=o.get("balls", 4), lead=o.get("lead", 0.3), g=o.get("g", 900))
    return dict(g=o.get("g", 900), sys=[dict(c=[0, 0], **s)])


def plan_duet(sc, o, seed):
    """two voices, two ring systems, one last chord"""
    out = []
    for v, cy in enumerate(o.get("cy", (-340, 340))):
        h, ix = hits_of(sc, v)
        q = dict(rings=6, r0=104, r1=300, hw=6.5, br=16.0, gap=28, v=760, vmax=1500); q.update(o); q.update(o.get(f"o{v}", {}))
        out.append(dict(c=[0, cy], **ring_system(h, ix, sc, q, seed + 1000 * v, start=q.get("start", 1), maxb=q.get("balls", 1), lead=o.get("lead", 0.3), g=o.get("g", 800))))
    return dict(g=o.get("g", 800), sys=out)


# ------------------------------------------------------------------ a thread from hit to hit: nested stars
def plan_string(sc, o, seed):
    """all hits lie on q points of the ring; every phrase takes longer steps than the one before, so the threads make
    stars inside stars. No gravity."""
    h, ix = hits_of(sc)
    R = o.get("R", 470.0); hw = 9.0; br = o.get("br", 18.0); rho = R - hw - br
    nb = o.get("balls", 1); T = h[-1]; lead = o.get("lead", 0.25); gh = o.get("gap", 15) * D2R
    rng = np.random.default_rng(seed)
    cuts = [0.0]
    for m in sc.marks:
        if m - cuts[-1] >= o.get("phrase", 3.6) and T - m >= 2.6:
            cuts.append(m)
    P = len(cuts); ph = lambda t: sum(t >= c - 1e-6 for c in cuts) - 1
    lo, hi = o.get("steps", (72, 158))
    lists = [[(t, i) for q, (t, i) in enumerate(zip(h[:-1], ix[:-1])) if q % nb == b] for b in range(nb)]
    runner = (len(h) - 1) % nb                      # this one plays the last note and leaves
    lists[runner].append((h[-1], ix[-1]))
    segs = [[(b[0] - a[0], ph(a[0])) for a, b in zip(L, L[1:])] for L in lists]
    med = [float(np.median([d for sg in segs for d, j in sg if j == jj] or [0.4])) for jj in range(P)]
    best = None
    for trial in range(o.get("tries", 1500)):
        Q = int(o.get("q") or rng.integers(16, 31)); step = TAU / Q
        al = np.sort(rng.uniform(lo, hi, P)) * D2R
        if o.get("order") == "in":
            al = al[::-1]
        v = [2 * rho * math.sin(a / 2) / m for a, m in zip(al, med)]
        g0 = rng.integers(Q); grid, cost, used = [], 0.0, {}
        for b, sg in enumerate(segs):
            k = int(g0) + b * Q // nb; gr = [k]; last = None
            for d, j in sg:
                c = min(v[j] * d / (2 * rho), 0.9999)
                n = max(1, min(int(round(2 * math.asin(c) / step)), (Q - 1) // 2)) if j >= 0 else 1
                a = n * step
                sp = 2 * rho * math.sin(a / 2) / d
                cost += (max(0, sp - 2450) / 200) ** 2 + (max(0, 620 - sp) / 200) ** 2
                if last is not None:
                    cost += 0.10 * (abs(a - last) / 2 / math.radians(15)) ** 2
                last = a
                key = (b, k % Q, (k + n) % Q)
                used[key] = used.get(key, 0) + 1
                k += n; gr.append(k)
            grid.append(gr)
        # every thread new, and every phrase with its own even star
        cost += 0.55 * sum(x - 1 for x in used.values())
        for j in range(P):
            cnt = np.zeros(Q)
            for gr, sg in zip(grid, segs):
                for k, (d, jj) in zip(gr, sg):
                    if jj == j:
                        cnt[k % Q] += 1
            cost += 0.5 * cnt.std() * math.sqrt(Q)
        if best is not None and cost >= best[0]:
            continue
        off = rng.uniform(0, TAU)
        pos = []
        for b, (gr, L_) in enumerate(zip(grid, lists)):
            pos.append([(off + (k + (0.5 * b if nb > 1 else 0)) * step, t) for k, (t, i) in zip(gr, L_)])
        thT = pos[runner][-1][0]
        turn = math.pi / 2 + rng.uniform(-0.75, 0.75) - thT          # the way out is at the bottom
        pos = [[(th + turn, t) for th, t in p] for p in pos]; thT += turn
        t_open = T - o.get("open", 2.0)
        gw = None
        for w in rng.uniform(0.3, 1.5, 16) * rng.choice([-1, 1], 16):
            m = min((abs((th - thT - w * (t - T) + math.pi) % TAU - math.pi) for p in pos for th, t in p if t_open - 0.15 < t < T - 1e-6), default=3)
            if m > gh + 0.085 and (gw is None or m > gw[1]):
                gw = (w, m)
        if gw is None:
            continue
        best = (cost, pos, gw[0], thT)
    if best is None:
        raise ValueError("no star found")
    cost, pos, w, thT = best
    balls, hits = [], []
    for b, (p, L) in enumerate(zip(pos, lists)):
        q = [(rho * math.cos(th), rho * math.sin(th)) for th, _ in p]
        ts = [t for _, t in p]
        if b == runner:
            q[-1] = (R * math.cos(thT), R * math.sin(thT))
        fl = flights(-lead, (0, 0), ts, q, 0.0)
        if b == runner:
            fl.append(after(fl, T, q[-1], 0.0, keep=0.75))
        else:                                        # the other one is on its way when the ring goes
            x0, y0 = q[-1]; th = p[-1][0]; vv = math.hypot(fl[-1][3], fl[-1][4]); al = 2 * math.asin(min(vv * 0.35 / (2 * rho), 0.98))
            dirx, diry = math.cos(th + al) * rho - x0, math.sin(th + al) * rho - y0; n = math.hypot(dirx, diry)
            fl.append([r4(ts[-1]), r2(x0), r2(y0), r2(dirx / n * vv), r2(diry / n * vv)])
            xT = x0 + dirx / n * vv * (T - ts[-1]); yT = y0 + diry / n * vv * (T - ts[-1])
            fl.append([r4(T), r2(xT), r2(yT), r2(dirx / n * vv * 0.75), r2(diry / n * vv * 0.75)])
        balls.append(dict(r=br, fl=fl))
        for (x, y), (t, i) in zip(q, L):
            hits.append([r4(t), r2(x), r2(y), 0, b, int(i)])
    hits.sort(key=lambda x: (x[0], x[4]))
    ring = dict(R=R, hw=hw, half=r4(gh), a=r4(thT % TAU), w=r4(w), T=r4(T), open=r4(T - o.get("open", 2.0)))
    return dict(g=0, sys=[dict(c=[0, 0], rings=[ring], balls=balls, hits=hits, cost=round(float(cost), 2), mute=[])],
                cuts=[r4(c) for c in cuts])


# ------------------------------------------------------------------ polygons, walls of bricks, the growing ball
SHAPES = {"mix": ([3, 4, 5, 6], [100, 222, 336, 438]), "squares": ([4, 4, 4, 4], [88, 146, 228, 344]),
          "hex": ([6, 6, 6, 6, 6], [150, 216, 286, 356, 428]), "down": ([3, 5, 4, 6], [96, 212, 282, 424]),
          "steps": ([4, 5, 6, 7, 8], [118, 192, 264, 334, 410]), "penta": ([5, 5, 5, 5], [128, 184, 254, 340])}


def plan_shapes(sc, o, seed):
    h, ix = hits_of(sc)
    ns, ap = SHAPES[o.get("set", "mix")]
    ns, ap = np.array(ns), np.array(ap, float); K = len(ns)
    hw = o.get("hw", 8.0); br = o.get("br", 19.0); g = o.get("g", 800.0); lead = o.get("lead", 0.3)
    brk = choose_breaks(h, sc, K, w=[float(n) ** 0.75 for n in ns], need=[int(n) for n in ns], first=(0.9, 7), wait=(1.8, 8.4), last=8.2)
    brkT = np.array([h[i] for i in brk] + [h[-1]]); bi = set(brk) | {len(h) - 1}
    n = len(h); ek = np.array([3 if i in bi else 0 for i in range(n)]); er = np.zeros(n, int); left = np.zeros(n, int); k = 0
    for i in range(n):
        er[i] = k
        nxt = min(b for b in bi if b >= i)
        left[i] = nxt - i - 1
        if i in bi:
            k += 1
    et = np.array(h); rng = np.random.default_rng(seed); best = None
    rooms = ap[er] - hw - br
    vn = o.get("v", 900)

    def run(a, w, B, sd):
        return hladaj.shapes(et, ek, er, left, brkT, ap, ns, hw, a, w, br, np.zeros(2), -lead, g, vn, 1700.0, 20 * D2R, 130.0, B, sd)

    s = 1
    for i in range(o.get("tries", 26)):
        a = rng.uniform(0, TAU, K); s = rng.choice([-1, 1])
        w = rng.uniform(0.16, 0.5, K) * s * (-1) ** np.arange(K) * o.get("spin", 1.0)
        c, pos, sd_, reach = run(a, w, 110, seed + i)
        if c < 1e8 and (best is None or c < best[0]):
            best = (c, a, w, pos, sd_)
    if best is None:
        raise ValueError("no flight found")
    for i in range(o.get("polish", 26)):
        a, w = best[1].copy(), best[2].copy(); k = rng.integers(K)
        a[k] += rng.normal(0, 0.5)
        if rng.random() < 0.4:
            w[k] = np.sign(w[k]) * rng.uniform(0.16, 0.5) * o.get("spin", 1.0)
        c, pos, sd_, reach = run(a, w, 130 if i < 20 else 600, seed + 90 + i)
        if c < best[0]:
            best = (c, a, w, pos, sd_)
    c, a, w, pos, side = best
    fl = flights(-lead, (0, 0), et, pos, g); T = h[-1]
    fl.append(after(fl, T, pos[-1], g, keep=0.9))
    hits = [[r4(t), r2(p[0]), r2(p[1]), int(er[i]), 0, int(ix[i]), int(side[i])] for i, (t, p) in enumerate(zip(et, pos))]
    walls = [dict(R=r2(ap[k]), n=int(ns[k]), hw=hw, a=r4(a[k] % TAU), w=r4(w[k]), T=r4(brkT[k])) for k in range(K)]
    return dict(g=g, sys=[dict(c=[0, 0], walls=walls, balls=[dict(r=br, fl=fl)], hits=hits, cost=round(c / n, 2), mute=[])])


def plan_bricks(sc, o, seed):
    h, ix = hits_of(sc)
    R = np.array(o.get("R", [176, 254, 332, 410, 484]), float); K = len(R)
    size = min(115.0, TAU * R.sum() / (len(h) / 0.58))              # more notes = smaller bricks, about 58 % are knocked out one by one
    nb = np.round(TAU * R / size).astype(int)
    hw = o.get("hw", 18.0); br = o.get("br", 19.0); g = o.get("g", 800.0); lead = o.get("lead", 0.3)
    brk = choose_breaks(h, sc, K, need=[3] * K, w=o.get("w", [float(x) + 6 for x in nb]), first=(1.0, 6), wait=(1.6, 6.6), last=7.0,
                        most=[int(0.75 * x) for x in nb])
    brkT = np.array([h[i] for i in brk] + [h[-1]]); bi = {i: k for k, i in enumerate(brk)}
    n = len(h); ek = np.zeros(n, int); er = np.zeros(n, int); k = 0
    for i in range(n):
        er[i] = k
        if i in bi:
            ek[i] = 1; k += 1
    ek[-1] = 2
    et = np.array(h); rng = np.random.default_rng(seed); best = None

    def run(a, w, ex, B, sd):
        return hladaj.bricks(et, ek, er, brkT, R, nb, hw, a, w, br, np.zeros(2), -lead, g, o.get("v", 1000.0), 1750.0, 19 * D2R, 140.0, ex, B, sd)

    for i in range(o.get("tries", 26)):
        a = rng.uniform(0, TAU, K); s = rng.choice([-1, 1]); w = rng.uniform(0.12, 0.3, K) * s * (-1) ** np.arange(K)
        ex = rng.uniform(0.9, 2.2)
        c, pos, jj, reach = run(a, w, ex, 110, seed + i)
        if c < 1e8 and (best is None or c < best[0]):
            best = (c, a, w, pos, jj, ex)
    if best is None:
        raise ValueError("no flight found")
    for i in range(o.get("polish", 26)):
        a, w, ex = best[1].copy(), best[2].copy(), best[5]; k = rng.integers(K)
        a[k] += rng.normal(0, 0.15)
        if rng.random() < 0.4:
            w[k] = np.sign(w[k]) * rng.uniform(0.12, 0.3)
        c, pos, jj, reach = run(a, w, ex, 130 if i < 20 else 600, seed + 90 + i)
        if c < best[0]:
            best = (c, a, w, pos, jj, ex)
    c, a, w, pos, jj, ex = best
    fl = flights(-lead, (0, 0), et, pos, g); T = h[-1]
    fl.append(after(fl, T, pos[-1], g))
    hits = [[r4(t), r2(p[0]), r2(p[1]), int(er[i] + (ek[i] == 1)), 0, int(ix[i]), int(jj[i])] for i, (t, p) in enumerate(zip(et, pos))]
    walls = [dict(R=r2(R[k]), n=int(nb[k]), hw=hw, a=r4(a[k] % TAU), w=r4(w[k]), T=r4(brkT[k])) for k in range(K)]
    return dict(g=g, sys=[dict(c=[0, 0], walls=walls, balls=[dict(r=br, fl=fl)], hits=hits, cost=round(c / n, 2), mute=[])])


def plan_grow(sc, o, seed):
    """the ball gets bigger with every bounce until the ring cannot hold it"""
    h, ix = hits_of(sc)
    R = np.array(o.get("R", [160, 312, 480]), float); K = len(R); hw = o.get("hw", 11.0); g = o.get("g", 420.0); lead = o.get("lead", 0.3)
    room = o.get("room", [22, 30, 40])               # what is left between ball and ring just before the ring bursts
    r0 = o.get("br", 27.0)
    brk = choose_breaks(h, sc, K, w=o.get("w", [0.8, 1.0, 1.1]), need=[6] * K, first=(3, 11), wait=(4, 13), last=12.5)
    brkT = np.array([h[i] for i in brk] + [h[-1]]); bi = {i: k for k, i in enumerate(brk)}
    n = len(h); ek = np.zeros(n, int); er = np.zeros(n, int); rb = np.zeros(n); k = 0
    ends = brk + [n - 1]; a0 = 0; ra = r0
    for k, e in enumerate(ends):
        re = R[k] - hw - room[k]
        m = e - a0 + 1
        for q, i in enumerate(range(a0, e + 1)):
            er[i] = k
            f = q / max(m - 1, 1)
            rb[i] = ra + (re - ra) * f
        ek[e] = 3; a0 = e + 1
        ra = re + (R[min(k + 1, K - 1)] - hw - room[min(k + 1, K - 1)] - re) / max(ends[min(k + 1, K - 1)] - e, 1)
    rooms = R[er] - hw - rb
    d = np.diff(np.concatenate([[-lead], h]))
    vn = np.clip(1.3 * rooms / d, 40, 1000)
    tg = 0.11
    best = None; rng = np.random.default_rng(seed)
    for i in range(o.get("tries", 16)):
        c, pos, reach = hladaj.circles(np.array(h), ek, er, rb, brkT, R, hw, np.zeros(K), np.zeros(K), np.zeros(K), np.full(K, 99.0), np.zeros(2),
                                       np.zeros(2), False, -lead, g, vn, 1700.0, 20 * D2R, 0.62 * rooms, tg, 160 if i < 12 else 500, 72, seed + i)
        if c < 1e8 and (best is None or c < best[0]):
            best = (c, pos)
    if best is None:
        raise ValueError(f"no flight found, got to note {reach} of {n}")
    c, pos = best
    fl = flights(-lead, (0, 0), h, pos, g)
    fl.append([r4(h[-1]), r2(pos[-1][0]), r2(pos[-1][1]), 0.0, 0.0])
    hits = [[r4(t), r2(p[0] / max(math.hypot(*p), 1) * (R[er[i]] - hw)), r2(p[1] / max(math.hypot(*p), 1) * (R[er[i]] - hw)), int(er[i]), 0, int(ix[i])]
            for i, (t, p) in enumerate(zip(h, pos))]
    s = rng.choice([-1, 1])
    walls = [dict(R=r2(R[k]), hw=hw, a=r4(rng.uniform(0, TAU)), w=r4(s * (-1) ** k * rng.uniform(0.28, 0.42)), T=r4(brkT[k])) for k in range(K)]
    # the ball is rad[i] big when it meets note i; it swells right after the note before
    return dict(g=g, sys=[dict(c=[0, 0], walls=walls, balls=[dict(r=r0, rad=[r2(x) for x in rb], tg=tg, fl=fl)], hits=hits, cost=round(c / n, 2), mute=[])])


PLAN = dict(rings=plan_rings, split=plan_split, string=plan_string, shapes=plan_shapes, bricks=plan_bricks, grow=plan_grow, duet=plan_duet)


def score_for(ep):
    """the score with the settings of this episode (used by the planner, the sound and the check)"""
    s = dict(ep.get("score", {}))
    return noty.Score(ep["melody"], fps=FPS, voices=2 if ep["mechanic"] == "duet" else 1, **s)


def make(ep):
    sc = score_for(ep)
    p = PLAN[ep["mechanic"]](sc, ep.get("opts", {}), ep["seed"])
    return dict(C=r4(sc.C), T=r4(sc.T), lead=ep.get("opts", {}).get("lead", 0.25 if ep["mechanic"] == "string" else 0.3), **p)


def dump(ep, path):
    """readable JSON: one line per flight list"""
    s = json.dumps(ep, ensure_ascii=False, indent=1)
    import re
    s = re.sub(r"\[\s+(-?[\d.]+(?:,\s+-?[\d.]+)*)\s+\]", lambda m: "[" + re.sub(r"\s+", "", m[1]) + "]", s)
    path.write_text(s + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    import zoznam
    todo = zoznam.EPISODES if sys.argv[1:] == ["all"] else [e for e in zoznam.EPISODES if e["slug"] in sys.argv[1:]]
    EP.mkdir(exist_ok=True)
    for e in todo:
        f = EP / (e["slug"] + ".json")
        if sys.argv[1:] == ["all"] and f.exists():
            continue
        t = time.time()
        try:
            e = dict(e, plan=make(e))
        except ValueError as x:
            print("FAIL", e["slug"], x); continue
        dump(e, f)
        print(f"{e['slug']:44s} {e['mechanic']:7s} cost {[s['cost'] for s in e['plan']['sys']]}  {time.time() - t:5.1f} s", flush=True)
