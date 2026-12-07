import pandas as pd, numpy as np
def stoch(df, K, D, S):
    ll = df.low.rolling(K).min(); hh = df.high.rolling(K).max()
    num = (df.close - ll).rolling(S).sum(); den = (hh - ll).rolling(S).sum()
    main = 100 * num / den.replace(0, np.nan)
    return main, main.rolling(D).mean()
def rsi(c, n):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)
def thomas(df):
    s1K, s1D = stoch(df, 14, 4, 6); s2K, s2D = stoch(df, 14, 4, 8); s3K, s3D = stoch(df, 28, 6, 6); sxK, sxD = stoch(df, 28, 8, 8)
    r14 = rsi(df.close, 14); r14e = r14.ewm(span=9, adjust=False).mean()
    r = {n: rsi(df.close, n) for n in (22, 28, 35, 44)}
    p = lambda x: x.shift(1)
    cu1 = (p(s1K) >= p(s1D)) & (s1K < s1D); cu2 = (p(s2K) >= p(s2D)) & (s2K < s2D)
    tpb = (cu1 & cu2 & (r14 < r14e) & (s1D > 95) & (s2D > 95) & (r14 > 70)) | ((p(s3K) <= 98) & (s3K > 98) & (s3D > 95))
    tms1 = (p(sxK) >= p(sxD)) & (sxK < sxD); tms1x = (p(s3K) >= p(s3D)) & (s3K < s3D)
    anyR = (r[22] > 70) | (r[28] > 70) | (r[35] > 70) | (r[44] > 70)
    exB = tpb | (tms1 & anyR & (sxD > 94)) | (tms1x & anyR & (s3D > 94))
    co1 = (p(s1K) <= p(s1D)) & (s1K > s1D); co2 = (p(s2K) <= p(s2D)) & (s2K > s2D)
    tps = (co1 & co2 & (r14 > r14e) & (s1D < 5) & (s2D < 5) & (r14 < 30)) | ((p(s3K) >= 2) & (s3K < 2) & (s3D < 5))
    dk1 = (p(sxK) <= p(sxD)) & (sxK > sxD); dk1x = (p(s3K) <= p(s3D)) & (s3K > s3D)
    anyS = (r[22] < 30) | (r[28] < 30) | (r[35] < 30) | (r[44] < 30)
    exS = tps | (dk1 & anyS & (sxD < 6)) | (dk1x & anyS & (s3D < 6))
    return exB.fillna(False), exS.fillna(False)
