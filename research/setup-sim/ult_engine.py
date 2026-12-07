"""Bản dịch sát CUltEngine (MQL5) sang Python để chẩn đoán tần suất Break/SUNNY và các cổng lọc.
MTF được tính bằng resample từ M1 (chỉ khung cao hơn chart), Session theo DST EU/US, server GMT+0."""
import math, sys
from collections import deque
import pandas as pd
from smc_side import SmcSide
import numpy as np

NA = None
def isna(v): return v is None
def gt(a, b): return a is not None and b is not None and a > b
def lt(a, b): return a is not None and b is not None and a < b
def clamp(x, lo, hi): return max(lo, min(hi, x))
def f01(x): return clamp(x, 0.0, 1.0)

class Ma:
    def __init__(s, p, rma=False): s.p = max(1, p); s.rma = rma; s.cnt = 0; s.sum = 0.0; s.val = None
    def step(s, x):
        if x is None: return s.val
        s.cnt += 1
        if s.cnt < s.p: s.sum += x; s.val = None
        elif s.cnt == s.p: s.sum += x; s.val = s.sum / s.p
        else:
            a = 1.0 / s.p if s.rma else 2.0 / (s.p + 1.0)
            s.val = x * a + s.val * (1 - a)
        return s.val

class Ring:
    def __init__(s, cap): s.d = deque(maxlen=cap)
    def push(s, v): s.d.append(v)
    def last(s, n):
        if len(s.d) < n: return None
        v = list(s.d)[-n:]
        if any(x is None for x in v): return None
        return v
    def sma(s, n):
        v = s.last(n); return None if v is None else sum(v) / n
    def hi(s, n):
        v = s.last(n); return None if v is None else max(v)
    def lo(s, n):
        v = s.last(n); return None if v is None else min(v)
    def stdev(s, n):
        v = s.last(n)
        if v is None: return None
        m = sum(v) / n; return math.sqrt(sum((x - m) ** 2 for x in v) / n)
    def median(s, n):
        v = s.last(n)
        if v is None: return None
        v = sorted(v); return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2

class Trail:
    def __init__(s, prd, factor, tie=0):
        s.prd = prd; s.f = factor; s.tie = tie; s.hs = []; s.ls = []; s.center = None
        s.TUp = None; s.TDown = None; s.tsl = None; s.Trnd = 1; s.prevTrnd = 1; s.flipUp = s.flipDn = False
    def step(s, h, l, c, pc, atr):
        cap = 2 * s.prd + 1
        s.hs.append(h); s.ls.append(l)
        if len(s.hs) > cap: s.hs.pop(0); s.ls.pop(0)
        lastpp = None
        if len(s.hs) >= cap:
            cb = len(s.hs) - 1 - s.prd; vh = s.hs[cb]; vl = s.ls[cb]; isPH = isPL = True
            tieL = s.tie == 0; tieR = s.tie == 1
            for j in range(1, s.prd + 1):
                lH, rH, lL, rL = s.hs[cb - j], s.hs[cb + j], s.ls[cb - j], s.ls[cb + j]
                if (lH > vh if tieL else lH >= vh) or (rH > vh if tieR else rH >= vh): isPH = False
                if (lL < vl if tieL else lL <= vl) or (rL < vl if tieR else rL <= vl): isPL = False
            lastpp = vh if isPH else (vl if isPL else None)
        if lastpp is not None: s.center = lastpp if s.center is None else (s.center * 2 + lastpp) / 3
        Up = None if (s.center is None or atr is None) else s.center - s.f * atr
        Dn = None if (s.center is None or atr is None) else s.center + s.f * atr
        tupP, tdnP = s.TUp, s.TDown
        tup = Up
        if tupP is not None and pc is not None and pc > tupP: tup = None if Up is None else max(Up, tupP)
        tdn = Dn
        if tdnP is not None and pc is not None and pc < tdnP: tdn = None if Dn is None else min(Dn, tdnP)
        s.TUp, s.TDown = tup, tdn
        s.prevTrnd = s.Trnd
        if tdnP is not None and c > tdnP: s.Trnd = 1
        elif tupP is not None and c < tupP: s.Trnd = -1
        s.tsl = s.TUp if s.Trnd == 1 else s.TDown
        s.flipUp = s.Trnd == 1 and s.prevTrnd == -1
        s.flipDn = s.Trnd == -1 and s.prevTrnd == 1

# ---------------- Session ----------------
def nth_sunday(y, m, n):
    d = pd.Timestamp(y, m, 1); dow = (d.dayofweek + 1) % 7  # MQL: Sunday=0
    return 1 + (7 - dow) % 7 + 7 * (n - 1)
def last_sunday(y, m):
    last = pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0); dow = (last.dayofweek + 1) % 7
    return last.day - dow
_dst = {}
def dst(y):
    if y not in _dst:
        _dst[y] = (pd.Timestamp(y, 3, nth_sunday(y, 3, 2), 7), pd.Timestamp(y, 11, nth_sunday(y, 11, 1), 6),
                   pd.Timestamp(y, 3, last_sunday(y, 3), 1), pd.Timestamp(y, 10, last_sunday(y, 10), 1))
    return _dst[y]
def ses_cat(t):
    us0, us1, eu0, eu1 = dst(t.year)
    us = us0 <= t < us1; eu = eu0 <= t < eu1
    mins = t.hour * 60 + t.minute
    tk = (mins + 540) % 1440; ln = (mins + (60 if eu else 0)) % 1440; ny = (mins - 300 + (60 if us else 0)) % 1440
    a = 540 <= tk < 900; L = 480 <= ln < 990; N = 480 <= ny < 1020
    if L and N: return 'LONNY'
    if N: return 'NY'
    if L: return 'LON'
    if a: return 'ASIA'
    return 'TRANS'
SES_PTS = {'LONNY': 10, 'NY': 5, 'LON': 5, 'ASIA': 0, 'TRANS': -10}

# ---------------- MTF ----------------
def mtf_series(m1, rule):
    r = m1.resample(rule, label='left', closed='left').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna()
    e144, e200, atr = Ma(144), Ma(200), Ma(14, True); tr = Trail(4, 4.0); hh = Ring(20); ll = Ring(20); pc = None
    out = []
    for t, row in r.iterrows():
        h, l, c = row.high, row.low, row.close
        a1, a2 = e144.step(c), e200.step(c)
        trv = h - l if pc is None else max(h - l, abs(h - pc), abs(l - pc))
        av = atr.step(trv); hh.push(h); ll.push(l); tr.step(h, l, c, pc, av)
        hi, lo = hh.hi(20), ll.lo(20); base = None if hi is None else (hi + lo) / 2
        cl = 0 if (base is None or tr.tsl is None) else (1 if base > tr.tsl else (-1 if base < tr.tsl else 0))
        mt = 0 if (a1 is None or a2 is None) else (1 if a1 > a2 else (-1 if a1 < a2 else 0))
        out.append((t, cl, mt)); pc = c
    s = pd.DataFrame(out, columns=['t', 'cloud', 'main']).set_index('t')
    return s

def run(m1, chart_rule='1min', use_mtf=True, kumo=True, verbose=False):
    if chart_rule != '1min':
        bars = m1.resample(chart_rule, label='left', closed='left').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    else:
        bars = m1
    chart_sec = pd.Timedelta(chart_rule).total_seconds()
    tfs = [('1min', 60), ('3min', 180), ('5min', 300), ('10min', 600), ('15min', 900), ('30min', 1800), ('1h', 3600), ('4h', 14400), ('1D', 86400)]
    mtf = []
    if use_mtf:
        for rule, sec in tfs:
            if sec <= chart_sec: continue
            ratio = sec / chart_sec; w = 1 if ratio <= 4 else (2 if ratio <= 24 else 3)
            s = mtf_series(m1, rule)
            # giá trị có hiệu lực tại thời điểm MỞ nến chart = nến khung cao đã đóng (t + sec <= open)
            s.index = s.index + pd.Timedelta(seconds=sec)
            mtf.append((w, s))
        tot = sum(2 * w for w, _ in mtf)
        bull = pd.Series(0.0, index=bars.index); bear = pd.Series(0.0, index=bars.index)
        for w, s in mtf:
            a = s.reindex(bars.index, method='ffill')
            bull += w * ((a.cloud == 1).astype(float) + (a.main == 1).astype(float))
            bear += w * ((a.cloud == -1).astype(float) + (a.main == -1).astype(float))
        bull /= tot; bear /= tot
    else:
        bull = pd.Series(0.5, index=bars.index); bear = pd.Series(0.5, index=bars.index)

    e3, e6, e34, e55, e89, e144, e200 = [Ma(p) for p in (3, 6, 34, 55, 89, 144, 200)]
    aM = Ma(9); atrM = Ma(14, True); rU = Ma(14, True); rD = Ma(14, True)
    C, H, L = Ring(60), Ring(60), Ring(60); stRaw, stKr, bbwR = Ring(8), Ring(8), Ring(110); volR = Ring(22)
    t1, t2 = Trail(4, 4.0), Trail(1, 3.0)
    pc = pe3 = pt1 = pe6 = pe55 = pe144 = pe200 = pt2 = pbbw = None
    tod = {}
    buyCycle = sellCycle = False; bc = sc = 0
    ev = []
    rec = []
    smB, smS = SmcSide(1), SmcSide(-1); bi = -1
    M1r, M3r, M4r = Ring(12), Ring(12), Ring(12); pStL=[False]*4; pStS=[False]*4
    for t, row in zip(bars.index, bars.itertuples(index=False)):
        o, h, l, c, v = row.open, row.high, row.low, row.close, float(row.tick_volume)
        tr = h - l if pc is None else max(h - l, abs(h - pc), abs(l - pc))
        atr = atrM.step(tr)
        prevHH, prevLL = H.hi(20), L.lo(20)
        volMed, volMean = volR.median(20), volR.sma(20)
        C.push(c); H.push(h); L.push(l)
        a3, a6, a34, a55, a89, a144, a200 = e3.step(c), e6.step(c), e34.step(c), e55.step(c), e89.step(c), e144.step(c), e200.step(c)
        rsi = None
        if pc is not None:
            ch = c - pc; ru = rU.step(max(ch, 0)); rd = rD.step(max(-ch, 0))
            if ru is not None and rd is not None: rsi = 100.0 if rd == 0 else (0.0 if ru == 0 else 100 - 100 / (1 + ru / rd))
        macd = (a34 - a55) if (a34 is not None and a55 is not None) else None
        am = aM.step(macd)
        hh14, ll14 = C.hi(14), C.lo(14)
        raw = 100 * (c - ll14) / (hh14 - ll14) if (hh14 is not None and hh14 > ll14) else None
        stRaw.push(raw); stK = stRaw.sma(4); stKr.push(stK); stD = stKr.sma(6)
        h20, l20 = H.hi(20), L.lo(20); base = None if h20 is None else (h20 + l20) / 2
        sd = C.stdev(20); bbw = None if sd is None else 4 * sd; bbwR.push(bbw); bbwAvg = bbwR.sma(100)
        t1.step(h, l, c, pc, atr); t2.step(h, l, c, pc, atr)
        tsl1, tsl2 = t1.tsl, t2.tsl
        if tsl1 is not None and tsl2 is not None:
            inCloud = min(tsl1, tsl2) <= c <= max(tsl1, tsl2)
        else: inCloud = False
        aligned = t1.Trnd == t2.Trnd
        storm = inCloud or not aligned
        block = kumo and storm
        # ---- babybump
        m3v = (a34 - a89) if (a34 is not None and a89 is not None) else None
        m4v = (a55 - a89) if (a55 is not None and a89 is not None) else None
        M1r.push(macd); M3r.push(m3v); M4r.push(m4v)
        sigs = [M1r.sma(5), M1r.sma(9), M3r.sma(5), M4r.sma(5)]
        h36, l36 = H.hi(36), L.lo(36); tenkan = None if h36 is None else (h36 + l36) / 2
        sF, sS_ = C.sma(26), C.sma(39)
        fL0 = t1.Trnd == 1 and gt(c, tsl1) and gt(c, tenkan) and gt(c, sF) and gt(sF, sS_)
        fS0 = t1.Trnd == -1 and lt(c, tsl1) and lt(c, tenkan) and lt(c, sF) and lt(sF, sS_)
        fL = fL0 and t2.Trnd == 1 and gt(c, tsl2); fS = fS0 and t2.Trnd == -1 and lt(c, tsl2)
        bbEv = []
        for k in range(4):
            stL = fL and gt(sigs[k], 0); stS = fS and lt(sigs[k], 0)
            if stL and not pStL[k] and not block: bbEv.append((k, 1))
            if stS and not pStS[k] and not block: bbEv.append((k, -1))
            pStL[k] = stL; pStS[k] = stS
        # ---- score
        mB, mS = bull.loc[t], bear.loc[t]
        atrOk = atr is not None and atr > 0
        fTL = (40 if gt(a144, a200) else 0) + (25 if t1.Trnd == 1 else 0) + (20 if gt(base, tsl1) else 0) + 15 * mB
        fTS = (40 if lt(a144, a200) else 0) + (25 if t1.Trnd == -1 else 0) + (20 if lt(base, tsl1) else 0) + 15 * mS
        rL = 0 if rsi is None else 100 * f01((rsi - 45) / 25); rS = 0 if rsi is None else 100 * f01((55 - rsi) / 25)
        fML = 35 * gt(macd, am) + 20 * gt(macd, 0) + 25 * rL / 100 + 20 * (gt(stK, stD) and lt(stD, 85))
        fMS = 35 * lt(macd, am) + 20 * lt(macd, 0) + 25 * rS / 100 + 20 * (lt(stK, stD) and gt(stD, 15))
        fSL = 30 * gt(c, base) + 25 * gt(c, tsl1) + 20 * gt(c, a34) + 25 * gt(c, prevHH)
        fSS = 30 * lt(c, base) + 25 * lt(c, tsl1) + 20 * lt(c, a34) + 25 * lt(c, prevLL)
        bbr = bbw / bbwAvg if (bbwAvg and bbw is not None) else 1.0
        tra = tr / atr if atrOk else 1.0
        fV = 0.55 * 100 * f01((bbr - 0.65) / 0.85) + 0.45 * 100 * f01((tra - 0.55) / 1.25)
        stL = (c - a34) / atr if (atrOk and a34 is not None) else 0.0; stS = -stL
        rkL = (c - tsl1) / atr if (atrOk and tsl1 is not None) else 0.0; rkS = (tsl1 - c) / atr if (atrOk and tsl1 is not None) else 0.0
        fEL = clamp(100 - max(stL - 1, 0) * 30 - max(rkL - 2, 0) * 20 - (30 if stL < -0.25 else 0), 0, 100)
        fES = clamp(100 - max(stS - 1, 0) * 30 - max(rkS - 2, 0) * 20 - (30 if stS < -0.25 else 0), 0, 100)
        key = t.hour * 60 + t.minute
        lst = tod.setdefault(key, [])
        todAvg = sum(lst) / len(lst) if len(lst) >= 3 else None
        if v > 0:
            lst.append(v)
            if len(lst) > 10: lst.pop(0)
        volAvg = volMed if (volMed and volMed > 0) else volMean
        volRef = todAvg if (todAvg and todAvg > 0) else volAvg
        hasVol = volRef is not None and volRef > 0
        rvol = v / volRef if hasVol else None
        volR.push(v)
        okER = hasVol and atrOk
        part = clamp(50 + (rvol - 1) * 50, 0, 100) if hasVol else 0
        rng = h - l; rA = rng / atr if atrOk else 0; cl = (c - l) / rng if rng > 0 else 0.5
        effL = effS = 0
        if okER:
            eN = 100 * f01((rvol - 0.8) / 1.2); rN = 100 * f01((rA - 0.45) / 1.35); pen = 25 if (rvol >= 1.3 and rA < 0.55) else 0
            effL = clamp(0.45 * eN + 0.35 * rN + 20 * cl - pen, 0, 100); effS = clamp(0.45 * eN + 0.35 * rN + 20 * (1 - cl) - pen, 0, 100)
        fden = (25 if hasVol else 0) + (15 if okER else 0); flowOn = fden > 0
        fFL = ((part * 25 if hasVol else 0) + (effL * 15 if okER else 0)) / fden if flowOn else 0
        fFS = ((part * 25 if hasVol else 0) + (effS * 15 if okER else 0)) / fden if flowOn else 0
        den = 15 + 10 + 25 + 15 + 10 + (25 if flowOn else 0)
        nL = fTL * 15 + fML * 10 + fSL * 25 + fV * 15 + fEL * 10 + (fFL * 25 if flowOn else 0)
        nS = fTS * 15 + fMS * 10 + fSS * 25 + fV * 15 + fES * 10 + (fFS * 25 if flowOn else 0)
        sp = SES_PTS[ses_cat(t)]
        lsc = clamp(clamp(nL / den, 0, 100) + sp, 0, 100); ssc = clamp(clamp(nS / den, 0, 100) + sp, 0, 100)
        # ---- cycle
        v4 = None not in (a144, a200, pe144, pe200)
        if v4 and a144 > a200 and pe144 <= pe200: buyCycle, sellCycle, bc, sc = True, False, 0, 0
        if v4 and a144 < a200 and pe144 >= pe200: buyCycle, sellCycle, bc, sc = False, True, 0, 0
        vX3 = None not in (a3, tsl1, pe3, pt1)
        enB = vX3 and a3 > tsl1 and pe3 <= pt1 and gt(a144, a200) and gt(c, tsl1)
        enS = vX3 and a3 < tsl1 and pe3 >= pt1 and lt(a144, a200) and lt(c, tsl1)
        bN = buyCycle and enB; sN = sellCycle and enS
        if bN: bc += 1
        if sN: sc += 1
        for d, now, cnt, score in ((1, bN, bc, lsc), (-1, sN, sc, ssc)):
            if now and cnt in (1, 2):
                ev.append(dict(t=t, kind='BRK%d' % cnt, dir=d, storm=storm, inCloud=inCloud, aligned=aligned, score=score,
                               ok=(not block) and score >= 50, c=c, tsl1=tsl1, tsl2=tsl2, tr1=t1.Trnd, tr2=t2.Trnd))
        bi += 1
        kB, slB = smB.step(bi, o, h, l, c, atr, a200, True, buyCycle, bN and bc in (1, 2))
        kS, slS = smS.step(bi, o, h, l, c, atr, a200, True, sellCycle, sN and sc in (1, 2))
        for d, k, slv, score in ((1, kB, slB, lsc), (-1, kS, slS, ssc)):
            if k >= 0:
                side_ok = gt(c, tsl1) if d == 1 else lt(c, tsl1)
                okv = (not block) and side_ok and score >= 50 and slv is not None and (c - slv) * d > 0
                ev.append(dict(t=t, kind=['SMC-RT', 'SMC-SW', 'SMC-IF'][k], dir=d, storm=storm, inCloud=inCloud, aligned=aligned, score=score,
                               ok=okv, slS=slv, c=c, tsl1=tsl1, tsl2=tsl2, tr1=t1.Trnd, tr2=t2.Trnd, slATR=abs(c - slv) / atr if (slv is not None and atr) else None))
        # ---- sunny
        gap = abs(a144 - a200) / atr if (atrOk and a144 is not None and a200 is not None) else 0
        bbsq = (bbwAvg and bbw is not None and bbw / bbwAvg >= 0.8) or gt(bbw, pbbw)
        reg = gap >= 0.15 and bbsq
        vX6 = None not in (a6, a55, pe6, pe55)
        isBull = gt(a144, a200)
        sB = isBull and vX6 and a6 > a55 and pe6 <= pe55 and gt(c, tsl1) and reg
        sS = (not isBull) and vX6 and a6 < a55 and pe6 >= pe55 and lt(c, tsl1) and reg
        for d, now, score in ((1, sB, lsc), (-1, sS, ssc)):
            if now:
                ev.append(dict(t=t, kind='SUN', dir=d, storm=storm, inCloud=inCloud, aligned=aligned, score=score,
                               ok=(not block) and score >= 50, c=c, tsl1=tsl1, tsl2=tsl2, tr1=t1.Trnd, tr2=t2.Trnd))
        okB = [e for e in ev if e['t'] == t and e['ok'] and e['dir'] == 1]
        okS = [e for e in ev if e['t'] == t and e['ok'] and e['dir'] == -1]
        brkB = any(e['kind'].startswith('BRK') for e in okB); brkS = any(e['kind'].startswith('BRK') for e in okS)
        sunB = (not brkB) and any(e['kind'] == 'SUN' for e in okB); sunS = (not brkS) and any(e['kind'] == 'SUN' for e in okS)
        setB, setS = brkB or sunB, brkS or sunS
        p2ok = pc is not None and pt2 is not None and tsl2 is not None
        t2L = t2.flipDn or (t2.Trnd == 1 and p2ok and c < tsl2 and pc >= pt2)
        t2S = t2.flipUp or (t2.Trnd == -1 and p2ok and c > tsl2 and pc <= pt2)
        smcs = [(e['kind'], e['dir'], e['slS']) for e in ev if e['t'] == t and e.get('kind', '').startswith('SMC') and e['ok']]
        aurs = [(e['kind'], e['dir']) for e in ev if e['t'] == t and e['ok'] and not e.get('kind','').startswith('SMC')]
        rec.append((t, h, l, c, tsl1, t1.flipUp, t1.flipDn, setB and not setS, setS and not setB, brkB, brkS, t2L, t2S, tsl2, t1.Trnd, t2.Trnd, atr, smcs, bbEv, aurs))
        pc, pe3, pt1, pe6, pe55, pe144, pe200, pt2, pbbw = c, a3, tsl1, a6, a55, a144, a200, tsl2, bbw
    return pd.DataFrame(ev), rec
