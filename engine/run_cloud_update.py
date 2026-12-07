"""
Market Bias Platform — Autonomous Cloud Ingestion & Export Runner
Executed automatically by GitHub Actions at 06:30 and 07:15 AM GMT+7.
"""
from __future__ import annotations

import os
import sys
import json
import gzip
import shutil
from pathlib import Path
from datetime import date, datetime, timedelta
import sqlite3

# Setup root paths
ENGINE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = ENGINE_ROOT.parent

# ── MUST DECOMPRESS DB BEFORE ANY SQLALCHEMY OR CORE IMPORTS ────────────────
db_path = ENGINE_ROOT / "data" / "market_bias.db"
db_gz = ENGINE_ROOT / "data" / "market_bias.db.gz"

if (not db_path.exists() or db_path.stat().st_size < 1000) and db_gz.exists():
    print(f"[DB] Found compressed market_bias.db.gz ({db_gz.stat().st_size / (1024*1024):.2f} MB)")
    print("[DB] Decompressing market_bias.db before database initialization...")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(db_gz, "rb") as f_in, open(db_path, "wb") as f_out:
        shutil.copyfileobj(f_in, f_out)
    print(f"[DB] Decompression finished! Extracted size: {db_path.stat().st_size / (1024*1024):.2f} MB")

sys.path.insert(0, str(ENGINE_ROOT))

# Database & Ingestion imports
from core.database import init_db
from core.config import settings
from ingestion.pipeline import run_ingestion
from bias.engine import BiasEngine
from scripts.export_web_json import build, validate

def latest_bias_date(path: Path, timeframe: str) -> date | None:
    """Ngày của kết quả Bias mới nhất trong DB cho một khung (weekly / daily)."""
    try:
        con = sqlite3.connect(path.as_posix())
        row = con.execute("SELECT MAX(date) FROM bias_results WHERE timeframe = ?", (timeframe,)).fetchone()
        con.close()
        return date.fromisoformat(str(row[0])[:10]) if row and row[0] else None
    except Exception as exc:
        print(f"[DB] Could not read latest {timeframe} bias date: {exc}")
        return None


def checkpoint_sqlite(path: Path) -> None:
    """Gộp nhật ký WAL vào file DB chính trước khi nén.

    DB chạy ở chế độ WAL: các dòng mới ghi nằm trong market_bias.db-wal cho tới khi
    được checkpoint. Nếu nén market_bias.db mà bỏ qua bước này, file .gz đưa lên Git
    sẽ thiếu kết quả mới (ví dụ Weekly Bias của thứ Hai) và lần chạy sau đọc lại dữ liệu cũ.
    """
    try:
        from core.database import engine as sa_engine
        sa_engine.dispose()
    except Exception as exc:
        print(f"[DB] Engine dispose skipped: {exc}")
    con = sqlite3.connect(path.as_posix())
    try:
        busy, log_frames, done = con.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
        print(f"[DB] WAL checkpoint: busy={busy} log={log_frames} checkpointed={done}")
        if busy:
            raise RuntimeError("WAL checkpoint could not complete (database busy)")
    finally:
        con.close()


def main():
    print("=" * 60)
    print("  KENVINZONE MARKET BIAS — CLOUD AUTONOMOUS RUNNER")
    print("=" * 60)
    
    # Check FRED API KEY from environment
    fred_key = os.environ.get("FRED_API_KEY")
    if fred_key:
        print("[Auth] FRED_API_KEY detected from environment.")
    else:
        print("[Auth] Notice: FRED_API_KEY not found in environment, checking local config.")

    # 1. Initialize DB
    print("[DB] Initializing database...")
    init_db()

    today = date.today()
    weekday = today.weekday()  # 0 = Monday, 1 = Tuesday, ..., 4 = Friday
    weekday_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    print(f"[Calendar] Target Date: {today} ({weekday_names[weekday]})")

    is_weekly_day = weekday in (0, 4)  # Monday or Friday

    # Tự phục hồi: nếu điểm Weekly mới nhất cũ hơn thứ Hai gần nhất
    # (ví dụ lần chạy thứ Hai bị lỗi hoặc dữ liệu không được lưu), chạy Weekly ngay hôm nay.
    last_weekly = latest_bias_date(db_path, "weekly")
    last_monday = today - timedelta(days=weekday)
    if not is_weekly_day and (last_weekly is None or last_weekly < last_monday):
        print(f"[Calendar] Weekly Bias is stale (last {last_weekly}, expected >= {last_monday}): recomputing Weekly today.")
        is_weekly_day = True

    # 2. Ingestion
    print("\n--- 1. INGESTING FRESH MARKET DATA ---")
    print(f"[Ingest] Fetching Daily feeds (FRED, Yahoo, SPDR)...")
    try:
        run_ingestion(timeframe="daily", force=False)
        print("[Ingest] Daily ingestion finished.")
    except Exception as exc:
        print(f"[Ingest Warning] Daily ingestion encountered error: {exc}")

    if is_weekly_day:
        print(f"[Ingest] Today is {weekday_names[weekday]}: Fetching Weekly feeds (COT, Macro Liquidity)...")
        try:
            run_ingestion(timeframe="weekly", force=False)
            print("[Ingest] Weekly ingestion finished.")
        except Exception as exc:
            print(f"[Ingest Warning] Weekly ingestion encountered error: {exc}")
    else:
        print(f"[Ingest] Mid-week ({weekday_names[weekday]}): Keeping existing Weekly COT baseline.")

    # 3. Bias Engine Calculation
    print("\n--- 2. COMPUTING QUANTITATIVE BIAS SCORES ---")
    engine = BiasEngine()

    print("[Engine] Computing Daily Bias (Gold, SPX, Nasdaq)...")
    try:
        engine.run(calc_date=today, timeframe="daily")
        print("[Engine] Daily Bias computation successful.")
    except Exception as exc:
        print(f"[Engine Warning] Daily bias calculation error: {exc}")

    if is_weekly_day:
        print(f"[Engine] Computing Weekly Bias (Gold, SPX, Nasdaq)...")
        try:
            engine.run(calc_date=today, timeframe="weekly")
            print("[Engine] Weekly Bias computation successful.")
        except Exception as exc:
            print(f"[Engine Warning] Weekly bias calculation error: {exc}")
    else:
        print(f"[Engine] Weekly Bias remains anchored to Monday's strategic plan.")

    # 3. Options Gamma Snapshots (GLD, SPY, QQQ)
    print("\n--- 2b. REFRESHING OPTIONS GAMMA SNAPSHOTS ---")
    try:
        from options_data.service import refresh_options_snapshot
        for sym in ("GLD", "SPY", "QQQ"):
            print(f"[Options] Fetching options chain & computing Gamma levels for {sym}...")
            try:
                res = refresh_options_snapshot(sym, max_expirations=6)
                print(f"[Options] ✅ {sym}: {res.expiration_count} expirations, {res.contract_count} contracts ({res.provider})")
            except Exception as opt_err:
                print(f"[Options Warning] {sym} fetch error: {opt_err}")
    except Exception as exc:
        print(f"[Options Warning] Could not import options service: {exc}")

    # 4. Export Web JSON
    print("\n--- 3. EXPORTING PUBLIC TERMINAL JSON ---")
    out_path = REPO_ROOT / "data" / "latest.json"
    gamma_overrides = REPO_ROOT / "data" / "gamma-overrides.json"

    print(f"[Export] Reading DB: {db_path}")
    print(f"[Export] Target output: {out_path}")

    payload = build(db_path, gamma_overrides)
    issues = validate(payload)
    for issue in issues:
        print(f"  [Validation] {issue}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp_path.replace(out_path)
    print(f"\n✅ [SUCCESS] Wrote updated data to {out_path}!")
    
    # Print summary
    for k, a in payload["assets"].items():
        w, d = a["weekly"] or {}, a["daily"] or {}
        print(f"  • {k:7s} | Daily: {d.get('score')!s:>6} ({d.get('regime')!s:14s}) | Weekly: {w.get('score')!s:>6} ({w.get('regime')!s:14s})")
        
    # 4b. Export public history for /thong-ke.html (never blocks the main update)
    try:
        from scripts.export_history_json import build as build_history, write as write_history
        hist_path = REPO_ROOT / "data" / "history.json"
        hist = build_history(db_path)
        write_history(hist, hist_path)
        for k, v in hist["assets"].items():
            print(f"  • History {k:7s} | daily={len(v['daily'])} weekly={len(v['weekly'])} gamma={len(v['gamma'])}")
    except Exception as exc:
        print(f"[History Warning] Could not export history.json: {exc}")

    # Re-compress DB for Git storage
    if db_path.exists():
        print("\n[DB] Syncing database compression...")
        checkpoint_sqlite(db_path)
        with open(db_path, "rb") as f_in, gzip.open(db_gz, "wb", compresslevel=9) as f_out:
            shutil.copyfileobj(f_in, f_out)
        print("[DB] market_bias.db.gz updated.")

    print("=" * 60)
    print("  ALL TASKS COMPLETED SUCCESSFULLY")
    print("=" * 60)

if __name__ == "__main__":
    main()
