"""Beam search used by plan.py (only on the PC, never in the cloud): choose the next landing point of the ball so that it
arrives exactly when the next note sounds, and so that the bounce still looks like a bounce (close to the mirror
direction, no sudden change of speed, no sliding along the wall, no hitting the same spot again and again).

Event kinds: 0 = bounce, 1 = through the gap of ring k and bounce on ring k+1, 2 = through the last gap and away,
3 = the wall breaks under the hit and the ball goes on outwards.
"""
import math
import numpy as np, numba as nb

TAU = 2 * math.pi


@nb.njit(cache=True)
def wrap(a):
    return a - TAU * math.floor((a + math.pi) / TAU)


@nb.njit(cache=True)
def _select(cost, nS, nC, bins, B, cap):
    """best B transitions, at most cap of them with (almost) the same landing point"""
    order = np.argsort(cost[:nS * nC])
    used = np.zeros(bins.max() + 1, np.int64)
    out = np.empty(B, np.int64)
    m = 0
    for q in order:
        if cost[q] >= 1e8 or m >= B:
            break
        b = bins[q % nC]
        if used[b] >= cap:
            continue
        used[b] += 1
        out[m] = q
        m += 1
    return out[:m]


@nb.njit(cache=True)
def _bounce_cost(px, py, ivx, ivy, vx, vy, through, smir):
    """how far the leaving speed is from what a real bounce at this spot would give"""
    r = math.hypot(px, py) + 1e-9
    nx, ny = px / r, py / r
    if through:
        mx, my = ivx, ivy
    else:
        d = ivx * nx + ivy * ny
        mx, my = ivx - 2 * d * nx, ivy - 2 * d * ny
    s0 = math.hypot(vx, vy); s1 = math.hypot(ivx, ivy) + 1e-9
    a = wrap(math.atan2(vy, vx) - math.atan2(my, mx))
    lr = math.log(max(s0, 1.0) / s1)
    return (a / smir) ** 2 + (lr / 0.32) ** 2


@nb.njit(cache=True)
def _shape_cost(px, py, qx, qy, ox, oy, sp0, sp1, fn0, fn1, vnat, vmax, near):
    c = 0.0
    m = 0.5 * (sp0 + sp1)
    c += (math.log(max(m, 1.0) / vnat) / 0.75) ** 2
    if m > vmax:
        c += ((m - vmax) / 140.0) ** 2
    if fn0 < 0.42:
        c += ((0.42 - fn0) / 0.13) ** 2
    if fn1 < 0.42:
        c += ((0.42 - fn1) / 0.13) ** 2
    d = math.hypot(qx - px, qy - py)
    if d < near:
        c += 2.2 * ((near - d) / near) ** 2
    d = math.hypot(qx - ox, qy - oy)
    if d < near:
        c += 1.3 * ((near - d) / near) ** 2
    return c


@nb.njit(cache=True)
def circles(et, ek, er, rbe, brkT, R, hw, gA, gW, gH, tOpen, P0, V0, hasV0, t0, g, vn, vmax, smir, nearv, tgrow, B, A, seed):
    """rings with one gap each. et/ek/er/rbe: time, kind, ring inside which the ball flies, ball radius at the event."""
    np.random.seed(seed)
    n = len(et); K = len(R)
    S = np.zeros((1, 9)); S[0, 0] = P0[0]; S[0, 1] = P0[1]; S[0, 2] = V0[0]; S[0, 3] = V0[1]
    S[0, 4] = 1e6; S[0, 5] = 1e6
    par = np.full((n, B), -1, np.int64); QX = np.zeros((n, B)); QY = np.zeros((n, B))
    cost = np.empty(B * (A + 12)); keep = np.empty((B * (A + 12), 4))
    tp = t0; kprev = -1; rprev = rbe[0]
    for i in range(n):
        d = et[i] - tp; k = er[i]; kind = ek[i]; rb = rbe[i]; vnat = vn[i]
        # candidates
        if kind == 1 or kind == 2:
            nC = 11
            ang = np.empty(nC); bins = np.empty(nC, np.int64)
            for c in range(nC):
                ang[c] = gA[k] + gH[k] * 0.42 * (c / (nC - 1) * 2 - 1); bins[c] = c
            rho = R[k + 1] - hw - rb if kind == 1 else R[k]
            cap = B
        else:
            nC = A
            ang = np.empty(nC); bins = np.empty(nC, np.int64)
            off = np.random.random()
            for c in range(nC):
                ang[c] = TAU * (c + off) / A; bins[c] = c // 3
            rho = R[k] - hw - rb
            cap = max(4, B // 14)
        nS = len(S)
        M = 12
        for s in range(nS):
            px, py, ivx, ivy, ox, oy, c0 = S[s, 0], S[s, 1], S[s, 2], S[s, 3], S[s, 4], S[s, 5], S[s, 6]
            pr = math.hypot(px, py)
            for c in range(nC):
                q = s * nC + c
                cost[q] = 1e9
                a = ang[c]
                pen = 0.0
                if kind == 0 and gH[k] > 0 and et[i] >= tOpen[k]:      # not into the gap, but close to it is exciting
                    da = abs(wrap(a - (gA[k] + gW[k] * (et[i] - brkT[k]))))
                    lim = gH[k] + 13.0 / R[k]
                    if da < lim:
                        continue
                    if (da - lim) * R[k] < 46.0:
                        pen -= 0.35
                qx = rho * math.cos(a); qy = rho * math.sin(a)
                vx = (qx - px) / d; vy = (qy - py) / d - 0.5 * g * d
                wx = vx; wy = vy + g * d
                sp0 = math.hypot(vx, vy); sp1 = math.hypot(wx, wy)
                fn1 = (wx * qx + wy * qy) / (rho * sp1 + 1e-9)
                if fn1 < 0.16:
                    continue
                fn0 = 1.0
                if pr > 30 and i > 0:
                    fn0 = -(vx * px + vy * py) / (pr * sp0 + 1e-9)
                    if kprev == 3:
                        if fn0 > 0.2:            # after a smash the ball goes outwards or along
                            continue
                        fn0 = 1.0
                    elif fn0 < 0.16:
                        continue
                # the whole flight has to stay inside
                ok = True
                m2 = M + (11 if kind in (1, 2) else 0)
                for m in range(1, m2):
                    if m < M:
                        u = d * m / M
                    else:
                        u = d - 0.009 * (m - M)
                        if u <= 0:
                            continue
                    x = px + vx * u; y = py + vy * u + 0.5 * g * u * u
                    r = math.hypot(x, y)
                    t = tp + u
                    kk = k if kind in (1, 2) else 0
                    if kind not in (1, 2):
                        while kk < K - 1 and brkT[kk] < t:
                            kk += 1
                        if kk > k:
                            kk = k
                    rr = rb if tgrow <= 0 else rprev + (rb - rprev) * min(u / tgrow, 1.0)
                    if r <= R[kk] - hw - rr + 0.6:
                        continue
                    if kind in (1, 2):
                        ga = gA[k] + gW[k] * (t - brkT[k])
                        for sg in (-1.0, 1.0):
                            ex = R[k] * math.cos(ga + sg * gH[k]); ey = R[k] * math.sin(ga + sg * gH[k])
                            if math.hypot(x - ex, y - ey) < rr + hw + 2.0:
                                ok = False
                        if abs(wrap(math.atan2(y, x) - ga)) > gH[k]:
                            ok = False
                        if ok:
                            continue
                    ok = False
                    break
                if ok and kind not in (1, 2):          # a wall that another ball breaks during this flight: not beyond it a moment too early
                    for kk in range(k):
                        u = brkT[kk] - tp - 0.002
                        if 0 < u < d and math.hypot(px + vx * u, py + vy * u + 0.5 * g * u * u) > R[kk] - hw - rb + 0.6:
                            ok = False
                if not ok:
                    continue
                cc = c0 + pen + 0.25 * np.random.random()
                if i > 0 or hasV0:
                    if i == 0:
                        cc += 0.35 * _bounce_cost(px, py, ivx, ivy, vx, vy, True, 0.9)
                    else:
                        cc += _bounce_cost(px, py, ivx, ivy, vx, vy, kprev == 3, smir)
                cc += _shape_cost(px, py, qx, qy, ox, oy, sp0, sp1, fn0, fn1, vnat, vmax, nearv[i])
                if kind == 2:
                    cc += ((1 - fn1) / 0.35) ** 2
                cost[q] = cc
                keep[q, 0] = qx; keep[q, 1] = qy; keep[q, 2] = wx; keep[q, 3] = wy
        sel = _select(cost, nS, nC, bins, B, cap)
        if len(sel) == 0:
            return 1e9, np.zeros((0, 2)), i
        N = np.zeros((len(sel), 9))
        for m in range(len(sel)):
            q = sel[m]; s = q // nC
            par[i, m] = s; QX[i, m] = keep[q, 0]; QY[i, m] = keep[q, 1]
            N[m, 0] = keep[q, 0]; N[m, 1] = keep[q, 1]; N[m, 2] = keep[q, 2]; N[m, 3] = keep[q, 3]
            N[m, 4] = S[s, 0]; N[m, 5] = S[s, 1]; N[m, 6] = cost[q]
        S = N; tp = et[i]; kprev = kind; rprev = rb
    out = np.zeros((n, 2)); m = 0
    best = S[0, 6]
    for i in range(n - 1, -1, -1):
        out[i, 0] = QX[i, m]; out[i, 1] = QY[i, m]
        m = par[i, m]
    return best, out, n


@nb.njit(cache=True)
def _brick_free(x, y, R, hw, nb_, ang, mask, rb):
    """does a ball of radius rb at (x, y) keep clear of every brick that is still there?"""
    r = math.hypot(x, y); f = math.atan2(y, x)
    w = TAU / nb_
    j0 = int(math.floor(((f - ang) % TAU) / w + 0.5))
    dr = max(abs(r - R) - hw, 0.0)
    for dj in (-1, 0, 1):
        j = (j0 + dj) % nb_
        if (mask >> np.uint64(j)) & np.uint64(1):
            continue
        da = abs(wrap(f - (ang + j * w))) - (w / 2 - 2.0 / R)
        dl = max(da, 0.0) * r
        if math.hypot(dr, dl) < rb - 1.0:
            return False
    return True


@nb.njit(cache=True)
def bricks(et, ek, er, brkT, R, NB, hw, bA, bW, rb, P0, t0, g, vnat, vmax, smir, near, exitA, B, seed):
    """round walls of bricks. Every bounce takes one brick out; the ball leaves through a hole that it made."""
    np.random.seed(seed)
    n = len(et); K = len(R)
    S = np.zeros((1, 9)); S[0, 0] = P0[0]; S[0, 1] = P0[1]; S[0, 4] = 1e6; S[0, 5] = 1e6
    mask = np.zeros(1, np.uint64)
    par = np.full((n, B), -1, np.int64); QX = np.zeros((n, B)); QY = np.zeros((n, B)); QJ = np.full((n, B), -1, np.int64)
    mc = 3 * int(NB.max())
    cost = np.empty(B * mc); keep = np.empty((B * mc, 4)); kj = np.empty(B * mc, np.int64)
    tp = t0; one = np.uint64(1)
    for i in range(n):
        d = et[i] - tp; k = er[i]; kind = ek[i]
        nbk = int(NB[k]); w = TAU / nbk
        nC = 3 * nbk
        bins = np.empty(nC, np.int64)
        for c in range(nC):
            bins[c] = c // 3
        base = bA[k] + bW[k] * (et[i] - brkT[k])
        rho = R[k] - hw - rb if kind == 0 else (R[k + 1] - hw - rb if kind == 1 else R[k])
        cap = B if kind else max(4, B // 10)
        nS = len(S); M = 12
        for s in range(nS):
            px, py, ivx, ivy, ox, oy, c0 = S[s, 0], S[s, 1], S[s, 2], S[s, 3], S[s, 4], S[s, 5], S[s, 6]
            pr = math.hypot(px, py); mk = mask[s]
            for c in range(nC):
                q = s * nC + c
                cost[q] = 1e9
                j = c // 3
                gone = (mk >> np.uint64(j)) & one
                if (kind == 0 and gone) or (kind != 0 and not gone):
                    continue
                a = base + j * w + (c % 3 - 1) * (0.24 if kind == 0 else 0.10) * w
                jn = j
                if kind == 1:                     # which brick of the next wall is hit
                    w2 = TAU / NB[k + 1]
                    f = ((a - bA[k + 1] - bW[k + 1] * (et[i] - brkT[k + 1])) % TAU) / w2
                    jn = int(math.floor(f + 0.5)) % int(NB[k + 1])
                    if abs(f - math.floor(f + 0.5)) > 0.36:
                        continue
                if kind == 2 and abs(wrap(a - exitA)) > 1.0:
                    continue
                qx = rho * math.cos(a); qy = rho * math.sin(a)
                vx = (qx - px) / d; vy = (qy - py) / d - 0.5 * g * d
                wx = vx; wy = vy + g * d
                sp0 = math.hypot(vx, vy); sp1 = math.hypot(wx, wy)
                fn1 = (wx * qx + wy * qy) / (rho * sp1 + 1e-9)
                if fn1 < 0.2:
                    continue
                fn0 = 1.0
                if pr > 30 and i > 0:
                    fn0 = -(vx * px + vy * py) / (pr * sp0 + 1e-9)
                    if fn0 < 0.16:
                        continue
                ok = True
                m2 = M + (12 if kind else 0)
                for m in range(1, m2):
                    u = d * m / M if m < M else d - 0.007 * (m - M)
                    if u <= 0:
                        continue
                    x = px + vx * u; y = py + vy * u + 0.5 * g * u * u
                    if math.hypot(x, y) <= R[k] - hw - rb + 0.6:
                        continue
                    if kind and _brick_free(x, y, R[k], hw, nbk, bA[k] + bW[k] * (tp + u - brkT[k]), mk, rb):
                        continue
                    ok = False
                    break
                if not ok:
                    continue
                cc = c0 + 0.25 * np.random.random()
                if i > 0:
                    cc += _bounce_cost(px, py, ivx, ivy, vx, vy, False, smir)
                cc += _shape_cost(px, py, qx, qy, ox, oy, sp0, sp1, fn0, fn1, vnat, vmax, near * (R[k] / R[K - 1]) ** 0.7)
                if kind == 0:                     # a second brick next to a hole makes a better way out
                    if (mk >> np.uint64((j + 1) % nbk)) & one or (mk >> np.uint64((j - 1) % nbk)) & one:
                        cc -= 0.25
                cost[q] = cc; kj[q] = jn
                keep[q, 0] = qx; keep[q, 1] = qy; keep[q, 2] = wx; keep[q, 3] = wy
        sel = _select(cost, nS, nC, bins, B, cap)
        if len(sel) == 0:
            return 1e9, np.zeros((0, 2)), np.zeros(0, np.int64), i
        N = np.zeros((len(sel), 9)); nm = np.zeros(len(sel), np.uint64)
        for m in range(len(sel)):
            q = sel[m]; s = q // nC
            par[i, m] = s; QX[i, m] = keep[q, 0]; QY[i, m] = keep[q, 1]; QJ[i, m] = kj[q]
            N[m, 0] = keep[q, 0]; N[m, 1] = keep[q, 1]; N[m, 2] = keep[q, 2]; N[m, 3] = keep[q, 3]
            N[m, 4] = S[s, 0]; N[m, 5] = S[s, 1]; N[m, 6] = cost[q]
            nm[m] = (mask[s] if kind != 1 else np.uint64(0)) | (one << np.uint64(kj[q]))
        S = N; mask = nm; tp = et[i]
    out = np.zeros((n, 2)); oj = np.zeros(n, np.int64); m = 0
    best = S[0, 6]
    for i in range(n - 1, -1, -1):
        out[i, 0] = QX[i, m]; out[i, 1] = QY[i, m]; oj[i] = QJ[i, m]
        m = par[i, m]
    return best, out, oj, n


@nb.njit(cache=True)
def shapes(et, ek, er, left, brkT, ap, NS, hw, pA, pW, rb, P0, t0, g, vnat, vmax, smir, near, B, seed):
    """turning polygons, one inside the other. A hit lights a side; the polygon breaks when its last dark side is hit.
    left[i] = how many plain bounces still come before the next break."""
    np.random.seed(seed)
    n = len(et); K = len(ap); O = 9
    S = np.zeros((1, 9)); S[0, 0] = P0[0]; S[0, 1] = P0[1]; S[0, 4] = 1e6; S[0, 5] = 1e6
    mask = np.zeros(1, np.int64); side = np.full(1, -1, np.int64)
    par = np.full((n, B), -1, np.int64); QX = np.zeros((n, B)); QY = np.zeros((n, B)); QJ = np.full((n, B), -1, np.int64)
    mc = O * int(NS.max())
    cost = np.empty(B * mc); keep = np.empty((B * mc, 4))
    tp = t0; kprev = -1; ktch = rb + hw
    for i in range(n):
        d = et[i] - tp; k = er[i]; kind = ek[i]
        ns = int(NS[k]); step = TAU / ns
        nC = O * ns
        bins = np.empty(nC, np.int64)
        for c in range(nC):
            bins[c] = c // 3
        base = pA[k] + pW[k] * (et[i] - brkT[k])
        apo = ap[k] - ktch
        smax = apo * math.tan(math.pi / ns) * 0.88
        full = (1 << ns) - 1
        cap = max(4, B // 8)
        nS = len(S); M = 12
        for s in range(nS):
            px, py, ivx, ivy, ox, oy, c0 = S[s, 0], S[s, 1], S[s, 2], S[s, 3], S[s, 4], S[s, 5], S[s, 6]
            mk = mask[s]
            if kprev == 3:
                mk = 0
            js = side[s]
            for c in range(nC):
                q = s * nC + c
                cost[q] = 1e9
                j = c // O
                new = not ((mk >> j) & 1)
                mk2 = mk | (1 << j)
                dark = 0
                for b in range(ns):
                    if not ((mk2 >> b) & 1):
                        dark += 1
                if kind == 3:
                    if dark != 0 or not new:
                        continue
                else:
                    if dark == 0 or dark - 1 > left[i]:
                        continue
                f = base + j * step
                nx, ny = math.cos(f), math.sin(f)
                o = smax * ((c % O + 0.5 + 0.5 * (np.random.random() - 0.5)) / O * 2 - 1)
                qx = apo * nx - o * ny; qy = apo * ny + o * nx
                vx = (qx - px) / d; vy = (qy - py) / d - 0.5 * g * d
                wx = vx; wy = vy + g * d
                sp0 = math.hypot(vx, vy); sp1 = math.hypot(wx, wy)
                fn1 = (wx * nx + wy * ny) / (sp1 + 1e-9)
                if fn1 < 0.18:
                    continue
                fn0 = 1.0
                cc = c0 + 0.25 * np.random.random()
                if i > 0:
                    kq = k if kprev != 3 else k - 1            # the wall that was hit last
                    fp = pA[kq] + pW[kq] * (tp - brkT[kq]) + js * TAU / NS[kq]
                    mx, my = math.cos(fp), math.sin(fp)
                    out = (vx * mx + vy * my) / (sp0 + 1e-9)
                    if kprev == 3:
                        if out < 0.25:
                            continue
                        cc += _bounce_cost(mx, my, ivx, ivy, vx, vy, True, smir)
                    else:
                        fn0 = -out
                        if fn0 < 0.16:
                            continue
                        cc += _bounce_cost(mx, my, ivx, ivy, vx, vy, False, smir)
                ok = True
                for m in range(1, M + 1):
                    u = d * (m / M) if m < M else d * 0.97
                    x = px + vx * u; y = py + vy * u + 0.5 * g * u * u
                    ba = pA[k] + pW[k] * (tp + u - brkT[k])
                    for b in range(ns):
                        if x * math.cos(ba + b * step) + y * math.sin(ba + b * step) > apo + 0.6:
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                cc += _shape_cost(px, py, qx, qy, ox, oy, sp0, sp1, fn0, fn1, vnat, vmax, near * (ap[k] / ap[K - 1]) ** 0.7)
                if not new:
                    cc += 0.15
                cost[q] = cc
                keep[q, 0] = qx; keep[q, 1] = qy; keep[q, 2] = wx; keep[q, 3] = wy
        sel = _select(cost, nS, nC, bins, B, cap)
        if len(sel) == 0:
            return 1e9, np.zeros((0, 2)), np.zeros(0, np.int64), i
        N = np.zeros((len(sel), 9)); nm = np.zeros(len(sel), np.int64); nj = np.zeros(len(sel), np.int64)
        for m in range(len(sel)):
            q = sel[m]; s = q // nC; j = (q % nC) // O
            par[i, m] = s; QX[i, m] = keep[q, 0]; QY[i, m] = keep[q, 1]; QJ[i, m] = j
            N[m, 0] = keep[q, 0]; N[m, 1] = keep[q, 1]; N[m, 2] = keep[q, 2]; N[m, 3] = keep[q, 3]
            N[m, 4] = S[s, 0]; N[m, 5] = S[s, 1]; N[m, 6] = cost[q]
            nm[m] = (0 if kprev == 3 else mask[s]) | (1 << j); nj[m] = j
        S = N; mask = nm; side = nj; tp = et[i]; kprev = kind
    out = np.zeros((n, 2)); oj = np.zeros(n, np.int64); m = 0
    best = S[0, 6]
    for i in range(n - 1, -1, -1):
        out[i, 0] = QX[i, m]; out[i, 1] = QY[i, m]; oj[i] = QJ[i, m]
        m = par[i, m]
    return best, out, oj, n
