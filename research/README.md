# research/ — Thống kê Setup AURORA × Bias (trang thong-ke.html)

Dữ liệu cho thẻ **"Setup AURORA × Bias"** và **"Bỏ lệnh BabyBump ngược Bias"** trên
`bias.kenvinzone.com/thong-ke.html` (file `data/setup-stats.json`).

| Thành phần | Vai trò |
|---|---|
| `setup-sim/ult_engine.py`, `smc_side.py`, `thomas.py` | Bản dịch Python sát logic EA ULTIMATE (T-SL1/T-SL2, Kumo, BabyBump 1–4, 1st/2nd Break, SUNNY, SMC, Thomas) |
| `setup-sim/run_weekly.py` | Gộp nến M1 mới → mô phỏng (E4 + thoát T1-MAIN) → ghi `data/setup-stats.json` + bản lưu `archive/` |
| `setup-sim/append_bias_snapshot.py` | Workflow hằng ngày ghi điểm Bias vừa publish vào `data/bias_snapshots.csv` |
| `data/m1_XAU.csv.gz`, `data/m1_NQ.csv.gz` | Nến M1 Exness (XAUUSDc, USTECc), giờ server GMT+0, cộng dồn từ 01/11/2026 |

**Quy trình mỗi sáng thứ 7:** service MT5 `KZ_BarExporter` tự xuất nến M1 vào
`MQL5\Files\KZ_EXPORT\` trên máy chạy MT5 → tác vụ định kỳ của Claude đọc 2 file đó, chạy

```
python research/setup-sim/run_weekly.py --xau XAUUSDc_M1.csv --nq USTECc_M1.csv
```

rồi commit `data/setup-stats.json`, `research/data/*`, `research/archive/*`.

**Nguyên tắc:** mỗi tuần chỉ cộng thêm dữ liệu, không chỉnh tham số theo kết quả 1 tuần.
Khi đổi logic EA, cập nhật `ENGINE_VERSION` trong `run_weekly.py` và mô phỏng theo logic mới.
Đây là mô phỏng, không phải kết quả tài khoản.
