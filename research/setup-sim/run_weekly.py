"""Cập nhật data/setup-stats.json cho bias.kenvinzone.com/thong-ke.html (chạy mỗi sáng thứ 7).

  python research/setup-sim/run_weekly.py [--xau XAUUSDc_M1.csv] [--nq USTECc_M1.csv]

Các file --xau/--nq là nến M1 xuất từ MT5 (định dạng tab của "Export Bars" hoặc service
KZ_BarExporter). Chúng được gộp vào research/data/m1_*.csv.gz (bỏ trùng theo thời gian), sau đó
mô phỏng lại logic EA ULTIMATE (E4 + thoát T1-MAIN) trên toàn bộ dữ liệu từ START.
Bias lấy từ research/data/bias_snapshots.csv = đúng bản đã publish tại thời điểm vào lệnh.
"""
import argparse, bisect, datetime as dt, json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(ROOT, 'research', 'data')
sys.path.insert(0, HERE)
from ult_engine import run as engine_run  # noqa: E402
from thomas import thomas  # noqa: E402

START = '2026-11-03'          # bỏ 2 ngày đầu để engine khởi động (EMA200, chu kỳ Break)
TH = 7                        # ngưỡng |Bias| để coi là có hướng
ENGINE_VERSION = 'ULTIMATE V1.0 · E4 (kích hoạt T-SL2 từ +0.5R) + thoát T1-MAIN · build 04/12/2026'
ASSETS = {'XAU': dict(key='GOLD', point=0.001, bias=('gold_day', 'gold_week')),
          'NQ': dict(key='NASDAQ', point=0.01, bias=('nq_day', 'nq_week'))}
CFG = {'BB': (True, 1.0, None), 'SMC': (False, 0.6, 2.0), 'BRK': (True, 0.6, None), 'SUN': (False, 0.6, 2.0)}
NAMES = {'BB': 'BabyBump 1–4', 'BRK': '1st / 2nd Break', 'SUN': 'SUNNY', 'SMC': 'SMC (Retest · Sweep · IFVG)'}


def read_mt5(path):
    d = pd.read_csv(path, sep=None, engine='python')
    d.columns = [c.strip('<>').strip().lower() for c in d.columns]
    if 'time_utc' not in d.columns:
        d['time_utc'] = pd.to_datetime(d['date'].astype(str) + ' ' + d['time'].astype(str), format='%Y.%m.%d %H:%M:%S')
    d = d.rename(columns={'tickvol': 'tick_volume'})
    return d[['time_utc', 'open', 'high', 'low', 'close', 'tick_volume', 'spread']]


def merge(name, new_path):
    gz = os.path.join(DATA, f'm1_{name}.csv.gz')
    old = pd.read_csv(gz, parse_dates=['time_utc']) if os.path.exists(gz) else None
    if new_path:
        new = read_mt5(new_path)
        new['time_utc'] = pd.to_datetime(new['time_utc'])
        both = pd.concat([old, new]) if old is not None else new
        both = both.drop_duplicates('time_utc', keep='last').sort_values('time_utc')
        added = len(both) - (len(old) if old is not None else 0)
        both.to_csv(gz, index=False, compression='gzip')
        print(f'[{name}] +{added} nến mới, tổng {len(both)}, đến {both.time_utc.max()}')
        return both
    return old


def bias_lookup(cols):
    s = pd.read_csv(os.path.join(DATA, 'bias_snapshots.csv'))
    s['ts'] = pd.to_datetime(s['publish_vn'], utc=True).dt.tz_convert(None)
    s = s.dropna(subset=['ts']).sort_values('ts')
    T, D, W = list(s.ts), list(s[cols[0]].astype(float)), list(s[cols[1]].astype(float))

    def f(t, rule):
        i = bisect.bisect_right(T, pd.Timestamp(t) + pd.Timedelta(rule)) - 1
        return (D[i], W[i]) if i >= 0 else (None, None)
    return f


def simulate(rec, TH_, MT, group, spread, bias_at, allow=None):
    rT1, pct, tp2 = CFG[group]; st = pd.Timestamp(START)
    open_, res = {}, []
    for row in rec:
        (t, h, l, c, tsl1, fUp, fDn, sB, sS, bB, bS, t2L, t2S, tsl2, tr1, tr2, atr, smcs, bbEv, aurs) = row
        thB, thS = TH_.get(t, (False, False))
        for key in list(open_):
            p = open_[key]; d = p['d']
            if (d == 1 and l <= p['sl']) or (d == -1 and h >= p['sl']):
                p['pnl'] += p['vol'] * (p['sl'] - p['e']) * d; res.append(p); del open_[key]; continue
            if (d == 1 and h >= p['tp']) or (d == -1 and l <= p['tp']):
                p['pnl'] += p['vol'] * (p['tp'] - p['e']) * d; res.append(p); del open_[key]; continue
            p['mfe'] = max(p['mfe'], ((h if d == 1 else l) - p['e']) * d / p['r'])
            if not p['t1'] and p['mfe'] >= 1.0:
                p['pnl'] += pct * p['r']; p['vol'] = 1 - pct; p['t1'] = True
                p['sl'] = max(p['sl'], p['e']) if d == 1 else min(p['sl'], p['e'])
            armed = p['arm'] or p['t1']
            flip = fDn if d == 1 else fUp
            if ((thB if d == 1 else thS) and (c - p['e']) * d / p['r'] >= 0.5) or \
               (armed and ((t2L if d == 1 else t2S) or tr2 != d)) or (flip and MT.get(t, 0) == -d):
                p['pnl'] += p['vol'] * (c - p['e']) * d; res.append(p); del open_[key]; continue
            if tr2 == d and tsl2 is not None and (c - p['e']) * d > 0 and p['mfe'] >= 0.5:
                p['arm'] = True; cand = tsl2
                if p['t1']: cand = max(cand, p['e']) if d == 1 else min(cand, p['e'])
                if (cand - p['sl']) * d > 0 and (c - cand) * d > 0: p['sl'] = cand
        if t < st: continue
        if group == 'BB': sigs = [(('B', k), d) for k, d in bbEv]
        elif group == 'SMC': sigs = [((k,), d) for k, d, _ in smcs]
        elif group == 'BRK': sigs = [((k,), d) for k, d in aurs if k.startswith('BRK')]
        else: sigs = [((k,), d) for k, d in aurs if k == 'SUN']
        for key0, d in sigs:
            key = (key0, d)
            if key in open_ or atr is None or tsl1 is None or (c - tsl1) * d <= 0: continue
            b = bias_at(t)
            if allow is not None and not allow(b, d): continue
            d1 = abs(c - tsl1); r2 = abs(c - tsl2) if (tsl2 is not None and (c - tsl2) * d > 0) else d1
            r = d1 if rT1 else min(max(r2, 0.3 * atr), d1)
            tp = c + d * (tp2 * r if tp2 else (r if pct >= 1 else 6 * d1))
            open_[key] = dict(t0=t, d=d, e=c, sl=tsl1, r=r, tp=tp, vol=1.0, t1=False, arm=False, mfe=0.0, pnl=-spread, b=b[0])
    return res


def agg(lst):
    if not lst: return {'n': 0}
    R = np.array([p['pnl'] / p['r'] for p in lst])
    return {'n': int(len(R)), 'avgR': round(float(R.mean()), 3), 'win': round(float((R > 0).mean()), 3), 'sumR': round(float(R.sum()), 1)}


def summ(res):
    if not res: return {'n': 0, 'sumR': 0.0, 'maxDD': 0.0}
    R = np.array([p['pnl'] / p['r'] for p in res]); eq = np.cumsum(R)
    dd = float((np.maximum.accumulate(np.maximum(eq, 0)) - eq).max())
    return {'n': int(len(R)), 'sumR': round(float(R.sum()), 1), 'maxDD': round(dd, 1)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--xau'); ap.add_argument('--nq'); a = ap.parse_args()
    m1 = {'XAU': merge('XAU', a.xau), 'NQ': merge('NQ', a.nq)}
    end = min(m1['XAU'].time_utc.max(), m1['NQ'].time_utc.max())
    out = {'schemaVersion': '1.0', 'generatedAt': dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).isoformat(timespec='minutes'),
           'period': {'from': START, 'to': str(pd.Timestamp(end).date())}, 'biasThreshold': TH, 'engine': ENGINE_VERSION,
           'method': 'Mô phỏng (không phải lệnh thật): chạy lại logic EA ULTIMATE trên nến M1 Exness (XAUUSDc, USTECc), vào lệnh ở giá đóng nến tín hiệu, '
                     'đã trừ spread trung vị ({spr}). Nến chạm cả SL và TP tính SL trước. Bias lấy đúng bản đã publish trên bias.kenvinzone.com tại thời điểm '
                     'vào lệnh (không dùng dữ liệu tương lai). Đơn vị R = bội số rủi ro ban đầu của lệnh. Cập nhật mỗi sáng thứ 7.',
           'cells': [], 'filterBB': []}
    sprs = []
    for name, A in ASSETS.items():
        df = m1[name].copy(); df['time_utc'] = pd.to_datetime(df['time_utc']); df = df.set_index('time_utc')
        spread = round(float(df['spread'].median()) * A['point'], 2); sprs.append(f"{'Vàng' if name == 'XAU' else 'NQ'} {spread}")
        bl = bias_lookup(A['bias'])
        for rule, tf in (('1min', 'M1'), ('5min', 'M5')):
            ev, rec = engine_run(df, rule)
            bars = df if rule == '1min' else df.resample(rule, label='left', closed='left').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna()
            exB, exS = thomas(bars); TH_ = {t: (b, s) for t, b, s in zip(bars.index, exB.values, exS.values)}
            e144 = bars.close.ewm(span=144, adjust=False).mean(); e200 = bars.close.ewm(span=200, adjust=False).mean()
            MT = {t: (1 if x > y else -1) for t, x, y in zip(bars.index, e144.values, e200.values)}
            bias_at = lambda t, rule=rule, bl=bl: bl(t, rule)  # noqa: E731
            for g in ('BB', 'BRK', 'SUN', 'SMC'):
                res = simulate(rec, TH_, MT, g, spread, bias_at)
                grp = {'with': [], 'against': [], 'neutral': []}
                for p in res:
                    b = p['b']
                    if b is None or abs(b) < TH: grp['neutral'].append(p)
                    elif (b > 0) == (p['d'] > 0): grp['with'].append(p)
                    else: grp['against'].append(p)
                out['cells'].append({'asset': A['key'], 'tf': tf, 'setup': g, 'setupLabel': NAMES[g], 'all': agg(res), **{k: agg(v) for k, v in grp.items()}})
                if g == 'BB':
                    filt = simulate(rec, TH_, MT, 'BB', spread, bias_at,
                                    allow=lambda b, d: b[0] is not None and not (abs(b[0]) >= TH and (b[0] > 0) != (d > 0)))
                    out['filterBB'].append({'asset': A['key'], 'tf': tf, 'base': summ(res), 'filtered': summ(filt)})
            print(f'[{name} {tf}] xong')
    out['method'] = out['method'].format(spr=', '.join(sprs))
    path = os.path.join(ROOT, 'data', 'setup-stats.json')
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    arch = os.path.join(ROOT, 'research', 'archive'); os.makedirs(arch, exist_ok=True)
    json.dump(out, open(os.path.join(arch, f"setup-stats-{out['period']['to']}.json"), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('BB cùng / ngược chiều Bias (R TB/lệnh):')
    for c in out['cells']:
        if c['setup'] == 'BB':
            print(f"  {c['asset']} {c['tf']}: {c['with'].get('avgR')} (n={c['with']['n']}) / {c['against'].get('avgR')} (n={c['against']['n']})")
    for f in out['filterBB']:
        print(f"  Lọc BB {f['asset']} {f['tf']}: {f['base']} → {f['filtered']}")


if __name__ == '__main__':
    main()
