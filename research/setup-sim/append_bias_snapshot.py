"""Ghi điểm Bias vừa publish (data/latest.json) vào research/data/bias_snapshots.csv.
Chạy sau mỗi lần cập nhật Bias (workflow daily_bias.yml) để bộ mô phỏng biết chính xác
Bias nào đang hiển thị trên web tại từng thời điểm."""
import csv, json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
d = json.load(open(os.path.join(ROOT, 'data', 'latest.json'), encoding='utf-8'))
a = d['assets']
row = [d['generatedAt'], a['GOLD']['weekly']['score'], a['GOLD']['daily']['score'], a['NASDAQ']['weekly']['score'], a['NASDAQ']['daily']['score']]
path = os.path.join(ROOT, 'research', 'data', 'bias_snapshots.csv')
last = list(csv.reader(open(path, encoding='utf-8')))[-1]
from datetime import datetime
same_vals = [float(x) for x in last[1:]] == [float(x) for x in row[1:]]
close_in_time = abs((datetime.fromisoformat(row[0]) - datetime.fromisoformat(last[0])).total_seconds()) < 1800
if None not in row and last[0] != row[0] and not (same_vals and close_in_time):
    with open(path, 'a', newline='', encoding='utf-8') as f: csv.writer(f).writerow(row)
    print('appended', row)
else:
    print('unchanged')
