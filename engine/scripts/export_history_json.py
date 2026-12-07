"""
Export the public Market Bias history for bias.kenvinzone.com/thong-ke.html.

Reads the MBP SQLite database (read-only) and writes data/history.json:
every daily / weekly Bias row since the site went live, pillar contributions,
the nearest-expiry options Gamma levels and the daily closes used to check
direction. Called by engine/run_cloud_update.py right after latest.json.

Rules (see CLAUDE.md):
  * Engine values are copied verbatim; nothing is re-classified here.
  * Missing data is null, never an invented number.
  * Public data only.

Usage:
    python engine/scripts/export_history_json.py [--db PATH] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import math
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA_VERSION = "1.0"
SINCE = "2026-10-26"  # first day bias.kenvinzone.com was published
VN_TZ = timezone(timedelta(hours=7))

ENGINE_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = ENGINE_ROOT.parent
DEFAULT_DB = ENGINE_ROOT / "data" / "market_bias.db"
DEFAULT_OUT = REPO_ROOT / "data" / "history.json"

ASSETS = {
    "GOLD": {"label": "Vàng (XAUUSD)", "short": "Vàng", "underlying": "GLD",
             "price": {"indicator": "gold_futures", "label": "Gold Futures", "unit": "USD/oz"}},
    "NASDAQ": {"label": "Nasdaq 100 (NQ)", "short": "NQ", "underlying": "QQQ",
               "price": {"indicator": "ndx_close", "label": "Chỉ số Nasdaq 100 (NDX)", "unit": "điểm"}},
}
DEFAULT_THRESHOLDS = {"strong_bullish_min": 15.0, "bullish_min": 7.0,
                      "bearish_max": -7.0, "strong_bearish_max": -15.0}


def num(v, nd=2):
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if math.isnan(f) or math.isinf(f):
        return None
    return round(f, nd)


def day(v):
    return str(v)[:10] if v else None


def thresholds(con) -> dict:
    try:
        row = con.execute("SELECT regime_thresholds FROM framework_versions "
                          "ORDER BY id DESC LIMIT 1").fetchone()
        th = json.loads(row[0]) if row and row[0] else None
    except Exception:
        th = None
    th = th or DEFAULT_THRESHOLDS
    return {"strongBullishMin": num(th["strong_bullish_min"], 1), "bullishMin": num(th["bullish_min"], 1),
            "bearishMax": num(th["bearish_max"], 1), "strongBearishMax": num(th["strong_bearish_max"], 1)}


def bias_rows(con, asset: str, timeframe: str) -> list[dict]:
    out = []
    for d, score, regime, change, cov, cats in con.execute(
            """SELECT date(date), total_score, regime, score_change, data_coverage, category_scores
               FROM bias_results WHERE asset = ? AND timeframe = ? AND date(date) >= ?
               ORDER BY date, id""", (asset, timeframe, SINCE)):
        try:
            c = json.loads(cats or "{}")
        except ValueError:
            c = {}
        row = {"date": d, "score": num(score), "regime": regime, "change": num(change),
               "coverage": num(cov, 3),
               "categories": {k: num(v.get("contribution")) for k, v in c.items() if isinstance(v, dict)}}
        if out and out[-1]["date"] == d:      # keep the last run of a day
            out[-1] = row
        else:
            out.append(row)
    return out


def gamma_rows(con, underlying: str) -> list[dict]:
    out = []
    for r in con.execute(
            """SELECT snapshot_date, expiration, spot_price, put_wall, call_wall, gamma_flip,
                      net_gex, max_pain, put_call_oi_ratio
               FROM option_daily_summaries o
               WHERE symbol = ? AND date(snapshot_date) >= ?
                 AND days_to_expiration = (SELECT MIN(days_to_expiration) FROM option_daily_summaries p
                                           WHERE p.symbol = o.symbol AND p.snapshot_date = o.snapshot_date)
               ORDER BY snapshot_date, id""", (underlying, SINCE)):
        row = {"date": day(r[0]), "expiration": day(r[1]), "spot": num(r[2]), "putWall": num(r[3]),
               "callWall": num(r[4]), "gammaFlip": num(r[5]), "netGex": num(r[6], 0),
               "maxPain": num(r[7]), "putCallOi": num(r[8], 3)}
        if out and out[-1]["date"] == row["date"]:
            out[-1] = row
        else:
            out.append(row)
    return out


def price_rows(con, indicator: str) -> list[dict]:
    # 10 extra calendar days before SINCE so the first Bias row has a reference close
    start = (datetime.fromisoformat(SINCE) - timedelta(days=10)).date().isoformat()
    out = {}
    for d, v in con.execute("SELECT date(date), value FROM raw_data WHERE indicator = ? AND date(date) >= ? "
                            "ORDER BY date, id", (indicator, start)):
        if num(v) is not None:
            out[d] = num(v)
    return [{"date": d, "close": v} for d, v in sorted(out.items())]


def build(db: Path) -> dict:
    con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        payload = {
            "schemaVersion": SCHEMA_VERSION,
            "generatedAt": datetime.now(VN_TZ).isoformat(timespec="seconds"),
            "since": SINCE,
            "regimeThresholds": thresholds(con),
            "disclaimer": "Dữ liệu định lượng phục vụ mục đích giáo dục, không phải khuyến nghị đầu tư.",
            "assets": {},
        }
        for key, meta in ASSETS.items():
            payload["assets"][key] = {
                "label": meta["label"], "short": meta["short"], "underlying": meta["underlying"],
                "price": meta["price"],
                "daily": bias_rows(con, key, "daily"),
                "weekly": bias_rows(con, key, "weekly"),
                "gamma": gamma_rows(con, meta["underlying"]),
                "prices": price_rows(con, meta["price"]["indicator"]),
            }
    finally:
        con.close()
    return payload


def write(payload: dict, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args()
    payload = build(a.db)
    write(payload, a.out)
    for k, v in payload["assets"].items():
        print(f"[history] {k}: daily={len(v['daily'])} weekly={len(v['weekly'])} "
              f"gamma={len(v['gamma'])} prices={len(v['prices'])}")
    print(f"[history] wrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
