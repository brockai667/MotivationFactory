"""Frames. Every shape is drawn from its exact distance field (smooth edges at any angle, no blur), the glow is a light
falloff around that distance. All movement comes from the plan in the episode file."""
import math
import numpy as np, numba as nb, cv2
from palety import PALETTES

W, H = 1080, 1920
CX, CY = 540, 860
FPS = 30
TAU = 2 * math.pi
G2 = 2200.0                 # gravity once the ball is free


def bgr(h):
    return np.array([int(h[i:i + 2], 16) for i in (5, 3, 1)], np.float32) / 255.0


@nb.njit(cache=True, fastmath=True)
def _light(e):
    """glow at distance e outside the shape: tight halo, soft body, faint far spill"""
    return 0.42 * math.exp(-e / 4.5) + 0.20 * math.exp(-e / 17.0) + 0.045 * math.exp(-e / 60.0)


@nb.njit(cache=True, fastmath=True)
def _put(core, ca, y, x, cov, cr, cg, cb):
    inv = 1.0 - cov
    core[y, x, 0] = core[y, x, 0] * inv + cr * cov
    core[y, x, 1] = core[y, x, 1] * inv + cg * cov
    core[y, x, 2] = core[y, x, 2] * inv + cb * cov
    ca[y, x] = ca[y, x] * inv + cov


@nb.njit(cache=True, fastmath=True)
def arc(core, ca, glow, RR, TH, cx, cy, R, mid, span, hw, col, alpha, gs, hot, fl, nfl, ink, widen, look):
    """ring with a gap, round ends. fl = (angle, light, push in px) of recent hits. look 0 line, 1 beads, 2 double line, 3 dashes"""
    reach = 150.0 if gs > 0 else hw + widen + 12
    half = span / 2
    full = half >= math.pi - 1e-4
    e1x = cx + R * math.cos(mid - half); e1y = cy + R * math.sin(mid - half)
    e2x = cx + R * math.cos(mid + half); e2y = cy + R * math.sin(mid + half)
    y0 = max(int(cy - R - reach), 0); y1 = min(int(cy + R + reach) + 1, H)
    x0 = max(int(cx - R - reach), 0); x1 = min(int(cx + R + reach) + 1, W)
    nper = 1.0
    if look == 1:
        nper = float(max(int(TAU * R / (hw * 2.75)), 6))
    elif look == 3:
        nper = float(max(int(TAU * R / (hw * 6.0)), 6))
    for y in range(y0, y1):
        for x in range(x0, x1):
            r = RR[y, x]
            dr = abs(r - R)
            if dr > reach:
                continue
            th = TH[y, x]
            lit = 0.0; push = 0.0
            for i in range(nfl):
                a = th - fl[i, 0]
                a -= TAU * math.floor((a + math.pi) / TAU)
                s = a * R / 75.0
                if abs(s) < 3:
                    q = math.exp(-s * s)
                    lit += fl[i, 1] * q; push += fl[i, 2] * q
            lit = min(lit, 1.0)
            dr = abs(r - R - push)
            d = th - mid
            d -= TAU * math.floor((d + math.pi) / TAU)
            w = hw + widen * lit
            if look == 1 or look == 3:
                st = TAU / nper
                c = math.floor(d / st + 0.5)
                if not full:                   # beyond the end of the ring the last bead still gives its light
                    q = math.floor((half - 0.5 * st) / st)
                    c = min(max(c, -q), q)
                m = abs(d - c * st) * R
                if m > reach:
                    continue
                if look == 1:
                    dist = math.sqrt(dr * dr + m * m)
                else:
                    e = max(m - hw * 1.7, 0.0)
                    dist = math.sqrt(dr * dr + e * e)
            elif full or abs(d) <= half:
                dist = dr
            else:
                px = x + 0.5; py = y + 0.5
                if d < 0:
                    dist = math.sqrt((px - e1x) ** 2 + (py - e1y) ** 2)
                else:
                    dist = math.sqrt((px - e2x) ** 2 + (py - e2y) ** 2)
                if dist > reach:
                    continue
            if look == 2:
                dist = abs(dist - w * 0.68); w = w * 0.36
            if gs > 0:
                g = _light(max(dist - w, 0.0)) * alpha * gs * (1.0 + 1.6 * lit)
                glow[y, x, 0] += col[0] * g; glow[y, x, 1] += col[1] * g; glow[y, x, 2] += col[2] * g
            cov = min(max(w - dist + 0.5, 0.0), 1.0) * alpha
            if cov <= 0:
                continue
            if widen > 0:                 # print: a hit presses the ink in, darker and wider
                m = 0.35 * lit
                _put(core, ca, y, x, cov, col[0] + (ink[0] - col[0]) * m, col[1] + (ink[1] - col[1]) * m, col[2] + (ink[2] - col[2]) * m)
            else:
                t = max(1.0 - dist / (w * 0.85), 0.0)
                wh = min(hot * t * t * (3 - 2 * t) + 0.75 * lit, 0.92)
                _put(core, ca, y, x, cov, col[0] + (1 - col[0]) * wh, col[1] + (1 - col[1]) * wh, col[2] + (1 - col[2]) * wh)


@nb.njit(cache=True, fastmath=True)
def capsule(core, ca, glow, ax, ay, bx, by, hw, col, alpha, gs, hot, reach):
    """straight stroke with round ends (also a dot when a == b)"""
    if gs <= 0:
        reach = 0.0
    pad = hw + reach + 2
    y0 = max(int(min(ay, by) - pad), 0); y1 = min(int(max(ay, by) + pad) + 1, H)
    x0 = max(int(min(ax, bx) - pad), 0); x1 = min(int(max(ax, bx) + pad) + 1, W)
    vx = bx - ax; vy = by - ay; L = vx * vx + vy * vy; ln = math.sqrt(L)
    for y in range(y0, y1):
        xa, xb = x0, x1
        if ln > 1 and abs(vy) > 0.02 * ln:        # only the part of the row that can be near the stroke
            xc = ax + (y + 0.5 - ay) * vx / vy; ww = pad * ln / abs(vy)
            xa = max(x0, int(xc - ww)); xb = min(x1, int(xc + ww) + 1)
        for x in range(xa, xb):
            px = x + 0.5 - ax; py = y + 0.5 - ay
            u = 0.0
            if L > 1e-6:
                u = min(max((px * vx + py * vy) / L, 0.0), 1.0)
            dist = math.sqrt((px - u * vx) ** 2 + (py - u * vy) ** 2)
            if gs > 0:
                e = max(dist - hw, 0.0)
                if e < reach:
                    f = 1.0 - e / reach
                    g = _light(e) * alpha * gs * f * f
                    glow[y, x, 0] += col[0] * g; glow[y, x, 1] += col[1] * g; glow[y, x, 2] += col[2] * g
            cov = min(max(hw - dist + 0.5, 0.0), 1.0) * alpha
            if cov > 0:
                t = max(1.0 - dist / (hw * 0.85 + 1e-3), 0.0)
                wh = hot * t * t * (3 - 2 * t)
                _put(core, ca, y, x, cov, col[0] + (1 - col[0]) * wh, col[1] + (1 - col[1]) * wh, col[2] + (1 - col[2]) * wh)


@nb.njit(cache=True, fastmath=True)
def disc(core, ca, glow, pts, r, col, alpha, gs, hot, reach):
    """the ball: average over the open shutter (pts), so it blurs along its way like in a camera"""
    n = len(pts)
    pad = r + (reach if gs > 0 else 0) + 2
    y0 = max(int(pts[:, 1].min() - pad), 0); y1 = min(int(pts[:, 1].max() + pad) + 1, H)
    x0 = max(int(pts[:, 0].min() - pad), 0); x1 = min(int(pts[:, 0].max() + pad) + 1, W)
    for y in range(y0, y1):
        for x in range(x0, x1):
            c = 0.0; mn = 1e9
            for i in range(n):
                d = math.sqrt((x + 0.5 - pts[i, 0]) ** 2 + (y + 0.5 - pts[i, 1]) ** 2)
                if d < mn:
                    mn = d
                c += min(max(r - d + 0.5, 0.0), 1.0)
            c = c / n * alpha
            if gs > 0:
                e = max(mn - r, 0.0)
                if e < reach:
                    f = 1.0 - e / reach
                    g = _light(e) * alpha * gs * f * f
                    glow[y, x, 0] += col[0] * g; glow[y, x, 1] += col[1] * g; glow[y, x, 2] += col[2] * g
            if c > 0:
                t = max(1.0 - mn / (r * 0.85), 0.0)
                wh = hot * t * t * (3 - 2 * t)
                _put(core, ca, y, x, c, col[0] + (1 - col[0]) * wh, col[1] + (1 - col[1]) * wh, col[2] + (1 - col[2]) * wh)


@nb.njit(cache=True, fastmath=True)
def layers(core, ca, glow, cx, cy, radii, cols, n, alpha, gs, lit):
    """the growing ball: one coloured layer for every note so far"""
    R = radii[n - 1]; reach = 90.0 if gs > 0 else 0.0
    pad = R + reach + 2
    y0 = max(int(cy - pad), 0); y1 = min(int(cy + pad) + 1, H)
    x0 = max(int(cx - pad), 0); x1 = min(int(cx + pad) + 1, W)
    out = cols[n - 1]
    for y in range(y0, y1):
        for x in range(x0, x1):
            d = math.sqrt((x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2)
            if gs > 0:
                e = max(d - R, 0.0)
                if e < reach:
                    f = 1.0 - e / reach
                    g = _light(e) * alpha * gs * f * f
                    glow[y, x, 0] += out[0] * g; glow[y, x, 1] += out[1] * g; glow[y, x, 2] += out[2] * g
            cov = min(max(R - d + 0.5, 0.0), 1.0) * alpha
            if cov <= 0:
                continue
            lo, hi = 0, n - 1                       # first layer whose outer edge is beyond d
            while lo < hi:
                m = (lo + hi) // 2
                if radii[m] < d:
                    lo = m + 1
                else:
                    hi = m
            c0, c1, c2 = cols[lo, 0], cols[lo, 1], cols[lo, 2]
            if lo < n - 1:                          # smooth edge towards the next layer
                f = min(max(d - radii[lo] + 1.0, 0.0), 1.0)
                c0 += (cols[lo + 1, 0] - c0) * f; c1 += (cols[lo + 1, 1] - c1) * f; c2 += (cols[lo + 1, 2] - c2) * f
            sh = 1.0 - 0.16 * (d / R) ** 3          # a little rounder towards the edge
            c0 *= sh; c1 *= sh; c2 *= sh
            w = lit * math.exp(-(R - d) / 16.0)
            _put(core, ca, y, x, cov, c0 + (1 - c0) * w, c1 + (1 - c1) * w, c2 + (1 - c2) * w)


@nb.njit(cache=True, fastmath=True)
def bricks(core, ca, glow, RR, TH, cx, cy, R, hw, n, ang, al, light, cols, gs, scale):
    """round wall of n bricks with round corners; al = how visible each brick is, light = flash of each brick"""
    reach = 60.0 if gs > 0 else 0.0
    w = TAU / n; rc = 7.0; R = R * scale
    pad = hw + reach + 2
    y0 = max(int(cy - R - pad), 0); y1 = min(int(cy + R + pad) + 1, H)
    x0 = max(int(cx - R - pad), 0); x1 = min(int(cx + R + pad) + 1, W)
    for y in range(y0, y1):
        for x in range(x0, x1):
            r = RR[y, x]; dr = abs(r - R)
            if dr > pad:
                continue
            f = (TH[y, x] - ang) / w
            j0 = math.floor(f + 0.5)
            best = 1e9; bj = -1
            for dj in (-1.0, 0.0, 1.0):
                j = int(j0 + dj) % n
                if al[j] <= 0:
                    continue
                u = max(dr - (hw - rc), 0.0); v = max(abs(f - j0 - dj) * w * r - (w * R / 2 - 3.2 - rc), 0.0)
                d = math.sqrt(u * u + v * v) - rc
                if d < best:
                    best = d; bj = j
            if bj < 0:
                continue
            a = al[bj]; q = light[bj]
            c = cols[bj]
            if gs > 0 and best < reach:
                e = max(best, 0.0); ff = 1.0 - e / reach
                g = _light(e) * a * gs * ff * ff * (0.75 + 1.8 * q)
                glow[y, x, 0] += c[0] * g; glow[y, x, 1] += c[1] * g; glow[y, x, 2] += c[2] * g
            cov = min(max(0.5 - best, 0.0), 1.0) * a
            if cov > 0:
                m = (r - R) / hw * -0.10 + 0.8 * q       # the inner edge catches a little more light
                k0 = c[0] + (1 - c[0]) * max(m, 0.0) + c[0] * min(m, 0.0)
                k1 = c[1] + (1 - c[1]) * max(m, 0.0) + c[1] * min(m, 0.0)
                k2 = c[2] + (1 - c[2]) * max(m, 0.0) + c[2] * min(m, 0.0)
                _put(core, ca, y, x, cov, k0, k1, k2)


@nb.njit(cache=True, fastmath=True)
def poly_fill(base, cx, cy, R, n, a, col, alpha):
    """flat filled polygon with distance R from its centre to its sides"""
    co = np.empty(n); si = np.empty(n)
    for j in range(n):
        co[j] = math.cos(a + j * TAU / n); si[j] = math.sin(a + j * TAU / n)
    pad = R / math.cos(math.pi / n) + 2
    for y in range(max(int(cy - pad), 0), min(int(cy + pad) + 1, H)):
        for x in range(max(int(cx - pad), 0), min(int(cx + pad) + 1, W)):
            px = x + 0.5 - cx; py = y + 0.5 - cy; m = -1e9
            for j in range(n):
                d = px * co[j] + py * si[j]
                if d > m:
                    m = d
            c = min(max(R - m + 0.5, 0.0), 1.0) * alpha
            if c > 0:
                for q in range(3):
                    base[y, x, q] += (col[q] - base[y, x, q]) * c


@nb.njit(cache=True, fastmath=True)
def block(core, ca, glow, cx, cy, a, hl, hw, col, alpha, gs):
    """loose brick: turned rectangle with round corners"""
    rc = min(7.0, hw * 0.6); reach = 40.0 if gs > 0 else 0.0
    pad = math.sqrt(hl * hl + hw * hw) + reach + 2; ca_, sa = math.cos(a), math.sin(a)
    for y in range(max(int(cy - pad), 0), min(int(cy + pad) + 1, H)):
        for x in range(max(int(cx - pad), 0), min(int(cx + pad) + 1, W)):
            px = x + 0.5 - cx; py = y + 0.5 - cy
            u = max(abs(px * ca_ + py * sa) - (hl - rc), 0.0); v = max(abs(-px * sa + py * ca_) - (hw - rc), 0.0)
            d = math.sqrt(u * u + v * v) - rc
            if gs > 0 and d < reach:
                e = max(d, 0.0); f = 1.0 - e / reach
                g = _light(e) * alpha * gs * f * f
                glow[y, x, 0] += col[0] * g; glow[y, x, 1] += col[1] * g; glow[y, x, 2] += col[2] * g
            cov = min(max(0.5 - d, 0.0), 1.0) * alpha
            if cov > 0:
                _put(core, ca, y, x, cov, col[0], col[1], col[2])


@nb.njit(cache=True, fastmath=True)
def trail_cov(cov, pts, rad, al):
    """tapered ribbon through pts; overlapping parts do not add up (max)"""
    for i in range(len(pts) - 1):
        ax = pts[i, 0]; ay = pts[i, 1]; bx = pts[i + 1, 0]; by = pts[i + 1, 1]
        pad = max(rad[i], rad[i + 1]) + 2
        y0 = max(int(min(ay, by) - pad), 0); y1 = min(int(max(ay, by) + pad) + 1, H)
        x0 = max(int(min(ax, bx) - pad), 0); x1 = min(int(max(ax, bx) + pad) + 1, W)
        vx = bx - ax; vy = by - ay; L = vx * vx + vy * vy
        for y in range(y0, y1):
            for x in range(x0, x1):
                px = x + 0.5 - ax; py = y + 0.5 - ay
                u = 0.0
                if L > 1e-6:
                    u = min(max((px * vx + py * vy) / L, 0.0), 1.0)
                dist = math.sqrt((px - u * vx) ** 2 + (py - u * vy) ** 2)
                r = rad[i] + (rad[i + 1] - rad[i]) * u
                c = min(max((r - dist) / (r * 0.35 + 1) + 0.2, 0.0), 1.0) * (al[i] + (al[i + 1] - al[i]) * u)
                if c > cov[y, x]:
                    cov[y, x] = c


@nb.njit(cache=True, fastmath=True)
def compose(out, bg, core, ca, glow, cov, tcol, tglow):
    for y in range(H):
        for x in range(W):
            t = cov[y, x]
            a = ca[y, x]
            for c in range(3):
                v = bg[y, x, c]
                g = glow[y, x, c] + tcol[c] * t * tglow
                if g > 0:
                    v = 1.0 - (1.0 - v) * math.exp(-g)
                v = v * (1 - t * 0.6) + tcol[c] * t * 0.6
                v = v * (1 - a) + core[y, x, c]
                out[y, x, c] = np.uint8(min(max(v * 255.0 + 0.5, 0.0), 255.0))


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


LOOKS = {"line": 0, "beads": 1, "double": 2, "dashes": 3}


class Scene:
    """Everything that is drawn at video time t. ep = the episode file; notes = the score (for the pitch colours)."""

    def __init__(self, ep, notes):
        p = ep["plan"]; self.mech = ep["mechanic"]; o = ep.get("opts", {})
        P = PALETTES[ep["palette"]]
        self.C, self.T, self.lead, self.g = p["C"], p["T"], p["lead"], p["g"]
        self.glow = P["glow"]; self.cols = [bgr(c) for c in P["rings"]]; self.ball = bgr(P["ball"]); self.trail = bgr(P["trail"])
        self.fill = bgr(P["fill"]) if P["fill"] else None
        self.look = LOOKS[o.get("look", "dashes" if self.mech == "grow" else "line")]
        self.sys = p["sys"]; self.cuts = p.get("cuts", [0.0])
        self.notes = notes
        # background: a soft lift behind the shapes (or top to bottom), fixed grain against banding
        lift = bgr(P["lift"]); base = bgr(P["bg"])
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.maps = []
        for s in self.sys:
            dx, dy = xx + 0.5 - (CX + s["c"][0]), yy + 0.5 - (CY + s["c"][1])
            self.maps.append((np.sqrt(dx * dx + dy * dy).astype(np.float32), np.arctan2(dy, dx).astype(np.float32)))
        if P["vert"]:
            k = np.clip((yy - 200) / 1500, 0, 1)[..., None] ** 1.15
        else:
            k = np.exp(-(((xx - CX) ** 2 + ((yy - CY) * 0.85) ** 2) / (620.0 ** 2)))[..., None]
        noise = np.random.default_rng(5).random((H, W, 1)).astype(np.float32) - 0.5
        self.bg = (base + (lift - base) * k + noise * (1.2 / 255)).astype(np.float32)
        self.core = np.zeros((H, W, 3), np.float32); self.ca = np.zeros((H, W), np.float32)
        self.gl = np.zeros((H, W, 3), np.float32); self.cov = np.zeros((H, W), np.float32)
        self.out = np.zeros((H, W, 3), np.uint8); self.base = self.bg.copy()
        for s in self.sys:
            s["walls"] = s.get("walls") or s.get("rings")
            for b in s["balls"]:
                b["a"] = np.array(b["fl"], float)
            s["ht"] = np.array([h[0] for h in s["hits"]])
        self.rng = np.random.default_rng(ep["seed"] + 11)
        self.bits = []                                 # everything that flies about after a break
        self._pieces()
        if self.mech == "grow":
            self._layers()

    # ---- colours
    def col(self, k, si=0):
        n = len(self.cols)
        if self.mech == "duet":                        # two families of colours
            return self.cols[(k + si * 3) % n] if self.look != 9 else self.cols[k % n]
        return self.cols[k % n]

    def note_col(self, i):
        """colour of a pitch: the same note always has the same colour"""
        steps = [0, 0, 1, 1, 2, 3, 3, 4, 4, 5, 5, 6]
        return self.cols[steps[self.notes[i]["m"] % 12] % len(self.cols)]

    # ---- pieces and sparks, decided once
    def bit(self, t0, x, y, vx, vy, ang, spin, hl, hw, col, life, kind=0, fall=700.0):
        self.bits.append((t0, t0 + life, x, y, vx, vy, ang, spin, hl, hw, col, life, kind, fall))

    def spray(self, t0, cx, cy, x, y, a, col, n, vmax=800, spread=0.5, side=0.22):
        r = math.hypot(x - cx, y - cy); th = math.atan2(y - cy, x - cx); R = self.rng
        for i in range(n):
            q = a + R.normal(0, spread); v = R.uniform(150, vmax); aa = th + R.normal(0, side)
            self.bit(t0, cx + r * math.cos(aa), cy + r * math.sin(aa), math.cos(q) * v, math.sin(q) * v - 100, 0, 0, 0, R.uniform(1.8, 4.6), col,
                     R.uniform(0.25, 0.75), 1)

    def _pieces(self):
        rng = self.rng
        for si, s in enumerate(self.sys):
            cx, cy = CX + s["c"][0], CY + s["c"][1]; z = 1.0 if len(self.sys) == 1 else 0.75
            for k, w in enumerate(s["walls"]):
                R, tb, hw = w["R"], w["T"], w["hw"]; col = self.col(k, si)
                hit = min(s["hits"], key=lambda h: (abs(h[0] - tb), h[4]))
                ea = math.atan2(hit[2], hit[1])
                if self.mech in ("rings", "split", "duet", "string", "grow"):
                    half = w.get("half", 0.0); ga = w.get("a", 0.0); om = w.get("w", 0.0)
                    n = max(int(TAU * R / (110 * z)), 10) if self.look not in (1,) else max(int(TAU * R / (hw * 2.75)), 6)
                    span = TAU - 2 * half
                    for i in range(n):
                        am = ga + half + span * (i + 0.5) / n
                        near = math.exp(-(math.atan2(math.sin(am - ea), math.cos(am - ea)) / 0.8) ** 2)
                        v = (rng.uniform(90, 250) + 260 * near) * z; tang = om * R * 0.8 + rng.uniform(-70, 70)
                        self.bit(tb, cx + R * math.cos(am), cy + R * math.sin(am), math.cos(am) * v - math.sin(am) * tang,
                                 math.sin(am) * v + math.cos(am) * tang - rng.uniform(40, 220), am + math.pi / 2, rng.uniform(-6, 6),
                                 0 if self.look == 1 else R * span / n / 2 * 0.8, hw, col, 0.72 * rng.uniform(0.8, 1.2))
                    self.spray(tb, cx, cy, cx + R * math.cos(ea), cy + R * math.sin(ea), ea, col, int(46 * z))
                elif self.mech == "shapes":
                    n = w["n"]; L = R * math.tan(math.pi / n)
                    for j in range(n):
                        f = w["a"] + j * TAU / n; m = 4
                        for i in range(m):
                            o = L * ((i + 0.5) / m * 2 - 1); x = R * math.cos(f) - o * math.sin(f); y = R * math.sin(f) + o * math.cos(f)
                            near = math.exp(-(math.atan2(math.sin(f - ea), math.cos(f - ea)) / 0.8) ** 2)
                            v = rng.uniform(120, 300) + 260 * near; a = math.atan2(y, x)
                            self.bit(tb, cx + x, cy + y, math.cos(a) * v, math.sin(a) * v - rng.uniform(60, 260), f + math.pi / 2, rng.uniform(-6, 6),
                                     L / m * 0.8, hw, col, rng.uniform(0.6, 0.95))
                    self.spray(tb, cx, cy, cx + hit[1], cy + hit[2], ea, col, 50)
                elif self.mech == "bricks":
                    n = w["n"]; hl = math.pi * R / n - 3.5; gone = {}
                    for h in s["hits"]:
                        if h[3] == k and h[0] < tb - 1e-6:
                            gone[h[6]] = h[0]
                    for j in range(n):
                        t0 = gone.get(j, tb + (0 if j == hit[6] else rng.uniform(0, 0.10)))
                        a = w["a"] + w["w"] * (t0 - tb) + j * TAU / n; early = j in gone
                        v = rng.uniform(240, 420) if early else rng.uniform(60, 200)
                        self.bit(t0, cx + R * math.cos(a), cy + R * math.sin(a), math.cos(a) * v, math.sin(a) * v - rng.uniform(60, 240), a + math.pi / 2,
                                 rng.uniform(-5, 5), hl, hw, col, rng.uniform(0.7, 1.0), 2, 1100.0)
                        if early:
                            self.spray(t0, cx, cy, cx + R * math.cos(a), cy + R * math.sin(a), a, col, 9, 520, 0.6, 0.06)
                    self.spray(tb, cx, cy, cx + R * math.cos(ea), cy + R * math.sin(ea), ea, col, 40)

    def _layers(self):
        """radius and colour of every layer of the growing ball, and the big pop"""
        s = self.sys[0]; b = s["balls"][0]
        rad = list(b["rad"]) + [b["rad"][-1]]
        self.lr = np.array(rad, np.float64)            # lr[i] = outer edge before hit i; hit i adds the layer lr[i]..lr[i+1]
        self.lc = np.array([self.ball] + [self.note_col(h[5]) for h in s["hits"]], np.float32)
        x, y = b["fl"][-1][1], b["fl"][-1][2]; rng = self.rng
        n = len(rad) - 1
        for i in range(1, n, 1):
            r = rad[i]; c = self.lc[i]
            m = max(int(r / 42), 2); a0 = rng.uniform(0, TAU)
            for q in range(m):
                a = a0 + q * TAU / m; v = r * rng.uniform(1.0, 2.1) + 120
                self.bit(self.T, CX + x + r * math.cos(a), CY + y + r * math.sin(a), math.cos(a) * v, math.sin(a) * v - rng.uniform(100, 420), a + math.pi / 2,
                         rng.uniform(-7, 7), min(r * 0.30, 34) * rng.uniform(0.5, 1), rng.uniform(5, 9), c, rng.uniform(0.7, 1.15), 0, 1000.0)

    # ---- the ball
    def pos(self, b, t):
        a = b["a"]
        if t < a[0, 0]:
            return None
        i = int(np.searchsorted(a[:, 0], t, side="right")) - 1
        u = t - a[i, 0]
        g = self.g if a[i, 0] < self.T - 1e-6 else (G2 if self.g > 0 else 0.0)
        return a[i, 1] + a[i, 3] * u, a[i, 2] + a[i, 4] * u + 0.5 * g * u * u

    def draw_ball(self, s, b, t, alpha, pulse):
        cx, cy = CX + s["c"][0], CY + s["c"][1]; r = b["r"]
        if self.pos(b, t) is None or alpha <= 0.01:
            return
        pts, rad, al = [], [], []
        N, dur = 46, 0.21
        for i in range(N):
            k = i / (N - 1); q = self.pos(b, t - dur * k)
            if q is None:
                break
            pts.append((cx + q[0], cy + q[1])); rad.append(r * (0.92 - 0.66 * k)); al.append(alpha * 0.62 * (1 - k) ** 1.5)
        if len(pts) > 1:
            trail_cov(self.cov, np.array(pts), np.array(rad), np.array(al))
        sh = [self.pos(b, t - (i / 7) * 0.5 / FPS) for i in range(8)]
        sh = np.array([(cx + q[0], cy + q[1]) for q in sh if q is not None])
        if self.glow:
            disc(self.core, self.ca, self.gl, sh, r, self.ball, alpha, self.glow * (0.95 + 1.1 * pulse), 1.0, 110.0)
        else:
            disc(self.core, self.ca, self.gl, sh, r, self.ball, alpha, 0.0, 0.0, 0.0)

    def draw_grown(self, s, t, alpha, pulse):
        b = s["balls"][0]; q = self.pos(b, t)
        if q is None or alpha <= 0.01:
            return
        n = int(np.searchsorted(s["ht"], t, side="right"))        # notes heard so far
        x, y = CX + q[0], CY + q[1]
        rr = self.lr[:n + 1].copy()
        if n:
            f = min((t - s["ht"][n - 1]) / b["tg"], 1.0); rr[n] = rr[n - 1] + (rr[n] - rr[n - 1]) * f
        if rr[n] < 60 and n:
            pts, rad, al = [], [], []
            for i in range(30):
                k = i / 29; p = self.pos(b, t - 0.16 * k)
                if p is None:
                    break
                pts.append((CX + p[0], CY + p[1])); rad.append(rr[n] * (0.9 - 0.6 * k)); al.append(alpha * 0.5 * (1 - k) ** 1.5)
            if len(pts) > 1:
                trail_cov(self.cov, np.array(pts), np.array(rad), np.array(al))
        layers(self.core, self.ca, self.gl, x, y, rr, self.lc, n + 1, alpha, self.glow * (0.8 + pulse), 0.75 * pulse if self.glow else 0.45 * pulse)

    # ---- one frame
    def flashes(self, s, k, t):
        fl = np.zeros((12, 3)); n = 0
        i = int(np.searchsorted(s["ht"], t, side="right")) - 1
        while i >= 0 and n < 12 and t - s["ht"][i] < 0.45:
            h = s["hits"][i]
            if h[3] == k and h[0] < s["walls"][k]["T"] - 1e-6:
                age = t - h[0]
                fl[n, 0] = math.atan2(h[2], h[1])
                fl[n, 1] = 0.85 * math.exp(-age / 0.11) if self.glow else 1 - smooth(age / 0.17)
                fl[n, 2] = 8.0 * math.exp(-age / 0.085) * math.cos(TAU * 6.5 * age)
                n += 1
            i -= 1
        return fl, n

    def frame(self, t):
        core, ca, gl = self.core, self.ca, self.gl
        core[:] = 0; ca[:] = 0; gl[:] = 0; self.cov[:] = 0
        T, C = self.T, self.C
        if self.mech == "string":
            self.threads(t)
        for si, s in enumerate(self.sys):
            sw = 1.0
            for w in s["walls"]:
                u = (t - w["T"]) / 0.18
                if 0 <= u < 1:
                    sw = 1 + 0.03 * math.sin(math.pi * u ** 0.7) * (1 - 0.4 * u)
            for k, w in enumerate(s["walls"]):
                if w["T"] <= t < T + 0.55:
                    continue
                grow, tr, sc = 1.0, t, sw
                if t >= T + 0.55:
                    grow = 1 - (1 - min(max((t - (T + 0.6 + 0.05 * k * 7 / max(len(s["walls"]), 7))) / 0.5, 0), 1)) ** 3
                    if grow <= 0:
                        continue
                    tr, sc = t - C, 1.0
                getattr(self, "wall_" + {"shapes": "poly", "bricks": "brick"}.get(self.mech, "ring"))(s, si, k, w, tr, grow, sc)
        # pieces and sparks
        for (t0, t1, x, y, vx, vy, ang, spin, hl, hw, col, life, kind, fall) in self.bits:
            if not t0 <= t < t1:
                continue
            age = t - t0; u = age / life
            if kind == 1:
                d = (1 - math.exp(-3.0 * age)) / 3.0; e = math.exp(-3.0 * age)
                px, py = x + vx * d, y + vy * d + 450 * age * age
                c = (col + (1 - col) * (0.55 * (1 - u) if self.glow else 0.0)).astype(np.float32)
                capsule(core, ca, gl, px - vx * e * 0.022, py - (vy * e + 900 * age) * 0.022, px, py, hw * (1 - 0.5 * u), c, 1 - u * u, self.glow * 0.9,
                        0.3 if self.glow else 0.0, 26.0)
                continue
            fr = math.exp(-age / 0.07)
            c = (col + (self.ball - col) * (0.8 * fr if self.glow else 0.0)).astype(np.float32)
            px, py, a = x + vx * age, y + vy * age + fall * age * age, ang + spin * age
            if kind == 2:
                block(core, ca, gl, px, py, a, hl * (1 - 0.25 * u), hw * (1 - 0.25 * u), c, (1 - u) ** 1.2, self.glow * (0.6 + fr))
                continue
            L = hl * (1 - 0.35 * u); dx, dy = math.cos(a) * L, math.sin(a) * L
            capsule(core, ca, gl, px - dx, py - dy, px + dx, py + dy, hw * (1 - 0.45 * u), c, (1 - u) ** 1.4, self.glow * (1 + fr), 0.5 if self.glow else 0.0, 60.0)
        # balls: this round, and at the very end the start of the next one
        many = len(self.sys) + max(len(s["balls"]) for s in self.sys) > 2
        gone = 1 - smooth((t - T - 0.15) / 0.35) if many else 1 - smooth((t - T - 0.40) / 0.45)
        for s in self.sys:
            i = int(np.searchsorted(s["ht"], t, side="right")) - 1
            for bi, b in enumerate(s["balls"]):
                if t >= C - self.lead - 0.4 or t < T + 1:
                    for tt, al in ((t, gone if t < T + 0.9 else 0.0), (t - C, 1.0)):
                        first = b["a"][0, 0]; new = not any(abs(h[0] - first) < 1e-3 for h in s["hits"])
                        come = min(first, -0.05)           # a ball that has to wait for its voice is there from the start
                        if al <= 0 or tt < come - 0.36:
                            continue
                        if tt < first:                     # the light gathers before the ball sets off
                            if new:
                                g = min((tt - come + 0.35) / 0.35, 1.0); a = smooth(g)
                                x, y = CX + s["c"][0] + b["a"][0, 1], CY + s["c"][1] + b["a"][0, 2]
                                capsule(core, ca, gl, x, y, x, y, b["r"] * (0.25 + 0.75 * a), self.ball, a, self.glow * (0.9 + 0.8 * (1 - g)),
                                        0.8 if self.glow else 0.0, 110.0)
                            continue
                        last = max((h[0] for h in s["hits"] if h[4] == bi and h[0] <= tt), default=-9)
                        pulse = math.exp(-(tt - last) / 0.09)
                        if self.mech == "grow":
                            if tt < T:
                                self.draw_grown(s, tt, al, pulse)
                        else:
                            self.draw_ball(s, b, tt, al, pulse)
        # the last chord: one wide ring of light runs outwards
        u = (t - T) / 0.55
        if 0 <= u < 1:
            for s in self.sys:
                r = 1.0 if len(self.sys) == 1 else 0.6
                R = (s["walls"][-1]["R"] + 620 * (1 - (1 - u) ** 2) * r)
                z = np.zeros((1, 3)); m = self.maps[self.sys.index(s)]
                arc(core, ca, gl, m[0], m[1], CX + s["c"][0], CY + s["c"][1], R, 0.0, TAU, 5.0 * (1 - u) + 0.6, self.col(len(s["walls"]) - 1, self.sys.index(s)),
                    0.7 * (1 - u) ** 1.5, self.glow * 0.8, 0.3 if self.glow else 0.0, z, 0, self.ball, 0.0, 0)
        tcol = self.trail if self.glow else (self.trail * 0.75 + 0.25 * self.bg[CY, CX])
        compose(self.out, self.fills(t) if self.mech == "shapes" else self.bg, core, ca, gl, self.cov, tcol.astype(np.float32), 0.25 * self.glow)
        if self.glow == 0:                            # a soft printed shadow instead of glow
            m = cv2.resize(np.maximum(ca, self.cov * 0.5), (270, 480), interpolation=cv2.INTER_AREA)
            m = cv2.GaussianBlur(m, (0, 0), 2.2)
            m = cv2.resize(cv2.warpAffine(m, np.float32([[1, 0, 1.5], [0, 1, 3.0]]), (270, 480)), (W, H))
            k = 1 - 0.22 * m * (1 - np.clip(ca, 0, 1))
            return (self.out * k[..., None] + 0.5).astype(np.uint8)
        return self.out

    def wall_ring(self, s, si, k, w, tr, grow, sc):
        fl, n = self.flashes(s, k, tr)
        half = w.get("half", 0.0)
        if "open" in w:                                # closed until shortly before the end
            half *= smooth((tr - w["open"]) / 0.35) if tr < self.T else 0.0
        mid = w.get("a", 0.0) + w.get("w", 0.0) * (tr - w["T"]) + math.pi
        al = smooth(grow * 2.5) if grow < 1 else 1.0
        m = self.maps[si]
        arc(self.core, self.ca, self.gl, m[0], m[1], CX + s["c"][0], CY + s["c"][1], w["R"] * sc, mid, (TAU - 2 * half) * max(grow, 0.001), w["hw"],
            self.col(k, si), al, self.glow, 0.55 if self.glow else 0.0, fl, n, self.ball, 0.0 if self.glow else w["hw"] * 0.33, self.look)

    def fills(self, t):
        """the inside of every shape that is still there"""
        np.copyto(self.base, self.bg); T, C = self.T, self.C
        mid = self.bg[CY, CX]
        for si, s in enumerate(self.sys):
            K = len(s["walls"]); cx, cy = CX + s["c"][0], CY + s["c"][1]
            for k in range(K - 1, -1, -1):
                w = s["walls"][k]; tr, z, al = t, 1.0, 1.0
                if t >= T + 0.55:
                    g = min(max((t - (T + 0.6 + 0.05 * k * 7 / max(K, 7))) / 0.5, 0), 1); g = 1 - (1 - g) ** 3
                    tr, z, al = t - C, 0.86 + 0.14 * g, smooth(g * 1.6)
                elif t >= w["T"]:
                    u = (t - w["T"]) / 0.20; z, al = 1 + 0.10 * u, 1 - smooth(u)
                if al <= 0:
                    continue
                f = (k + 1) / K
                q = (0.06 + 0.62 * f) if self.glow == 0 else (0.07 + 0.27 * f)
                c = (mid + ((self.col(k, si) if self.fill is None else self.fill) - mid) * q).astype(np.float32)
                poly_fill(self.base, cx, cy, w["R"] * z, w["n"], w["a"] + w["w"] * (tr - w["T"]), c, al)
        return self.base

    def wall_poly(self, s, si, k, w, tr, grow, sc):
        n, R = w["n"], w["R"] * sc * (0.86 + 0.14 * grow); a0 = w["a"] + w["w"] * (tr - w["T"]); step = TAU / n
        L0 = R * math.tan(math.pi / n); col = self.col(k, si); cx, cy = CX + s["c"][0], CY + s["c"][1]
        base = self.bg[CY, CX]
        for j in range(n):
            ts = [h[0] for h in s["hits"] if h[3] == k and h[6] == j and h[0] <= tr]
            on = smooth((tr - ts[0]) / 0.07) if ts else 0.0
            fr = math.exp(-(tr - ts[-1]) / 0.11) if ts else 0.0
            push = 9.0 * math.exp(-(tr - ts[-1]) / 0.085) * math.cos(TAU * 6.5 * (tr - ts[-1])) if ts else 0.0
            f = a0 + j * step; nx, ny = math.cos(f), math.sin(f); r = R + push; L = L0 - w["hw"] * (0.35 + 1.4 * on)
            off = base + (col - base) * 0.66 if self.glow else base * 0.15 + 0.85      # not lit yet: dim, on paper white
            c = (off + (col - off) * on).astype(np.float32)
            c = (c + (1 - c) * 0.7 * fr).astype(np.float32) if self.glow else (c + (self.ball - c) * 0.35 * fr).astype(np.float32)
            capsule(self.core, self.ca, self.gl, cx + r * nx - L * ny, cy + r * ny + L * nx, cx + r * nx + L * ny, cy + r * ny - L * nx,
                    w["hw"] * (0.52 + 0.55 * on + 0.35 * fr), c, smooth(grow * 1.6), self.glow * on * (1 + 1.5 * fr), 0.5 * on if self.glow else 0.0, 90.0)

    def wall_brick(self, s, si, k, w, tr, grow, sc):
        n = w["n"]; al = np.ones(n); li = np.zeros(n); col = self.col(k, si)
        cols = np.array([col + ((1 - col) * 0.13 if j % 2 else -col * 0.05) for j in range(n)], np.float32)
        for h in s["hits"]:
            if h[3] == k and h[0] <= tr:
                al[h[6]] = 0.0
        if grow < 1:                                   # built again brick by brick
            al = np.clip(grow * 1.6 * n - np.arange(n), 0, 1)
        a = w["a"] + w["w"] * (tr - w["T"]); m = self.maps[si]
        bricks(self.core, self.ca, self.gl, m[0], m[1], CX + s["c"][0], CY + s["c"][1], w["R"], w["hw"], n, a, al, li, cols, self.glow, sc)

    def threads(self, t):
        """a thin thread between one hit and the next of the same ball; the finished star stays for the start of the next round"""
        s = self.sys[0]; T, C = self.T, self.C
        ph = lambda x: sum(x >= c - 1e-6 for c in self.cuts) - 1
        k_edge = (s["walls"][0]["R"] - s["walls"][0]["hw"]) / (s["walls"][0]["R"] - s["walls"][0]["hw"] - s["balls"][0]["r"])
        if not hasattr(self, "th"):
            self.th = []
            for b in range(len(s["balls"])):
                hs = [h for h in s["hits"] if h[4] == b]
                for h1, h2 in zip(hs, hs[1:]):
                    z = k_edge if h2[0] < T - 1e-6 else 1.0
                    self.th.append((h1[0], h2[0], h1[1] * k_edge, h1[2] * k_edge, h2[1] * z, h2[2] * z, self.cols[(ph(h1[0]) + 3 * b * (len(self.cuts) < 4)) % len(self.cols)]))
            self.th.sort(key=lambda q: q[1])
        old = 1 - smooth((t - 0.35) / 2.1)               # the star of the last round fades while the new one starts
        wave = (t - T) / max(C - T - 0.75, 1.1)          # after the last note a light runs through all threads once
        spin = lambda x: 0.075 * x * x / (x + 0.5) if x > 0 else 0.0          # and the finished star slowly turns away
        n = len(self.th)
        for i, (t1, t2, x1, y1, x2, y2, c) in enumerate(self.th):
            for tq, al in ((t, 1.0), (t + C, old)):
                if tq < t2 or al <= 0.01 or (tq > C and al < 0.01):
                    continue
                if tq >= C and tq is t:
                    continue
                age = tq - t2; u = min(age / 0.08, 1.0); a = spin(tq - T); ca, sa = math.cos(a), math.sin(a)
                fresh = math.exp(-age / 0.25)
                if 0 <= wave < 1.3:
                    fresh = max(fresh, 0.9 * math.exp(-((wave * 1.15 - i / n) / 0.07) ** 2))
                xu, yu = x1 + (x2 - x1) * u, y1 + (y2 - y1) * u
                capsule(self.core, self.ca, self.gl, CX + x1 * ca - y1 * sa, CY + x1 * sa + y1 * ca, CX + xu * ca - yu * sa, CY + xu * sa + yu * ca, 1.9 + 0.8 * fresh, c, 0.88 * al,
                        self.glow * al * (0.20 + 0.7 * fresh), 0.0, 20.0)


def sheet(scene, times, w=270, cols=6):
    """contact sheet of a few moments"""
    ims = []
    for t in times:
        im = cv2.resize(scene.frame(t), (w, w * 16 // 9), interpolation=cv2.INTER_AREA)
        cv2.putText(im, f"{t:.2f}", (8, 20), 0, .45, (128, 128, 128), 1, cv2.LINE_AA); ims.append(im)
    while len(ims) % cols:
        ims.append(np.full_like(ims[0], 128))
    return np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)])
