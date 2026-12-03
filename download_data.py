"""Binance aylık spot mum arşivlerini indir ve SHA-256 ile doğrula.

Yalnızca veri yenilemek için internet gerekir; deney ve demo çevrimdışıdır.
"""
import concurrent.futures
import csv
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
SYMBOLS = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT')
MONTHS = ['2024-10', '2024-11', '2024-12'] + [f'2025-{m:02d}' for m in range(1, 13)]


def fetch(job):
    symbol, month = job
    name = f'{symbol}-1d-{month}.zip'
    url = f'https://data.binance.vision/data/spot/monthly/klines/{symbol}/1d/{name}'
    raw = urllib.request.urlopen(url, timeout=45).read()
    check = urllib.request.urlopen(url + '.CHECKSUM', timeout=45).read().decode().split()[0]
    digest = hashlib.sha256(raw).hexdigest()
    if digest != check:
        raise ValueError(f'Checksum hatası: {url}')
    archive = ROOT / 'data' / 'raw' / name
    archive.parent.mkdir(parents=True, exist_ok=True)
    archive.write_bytes(raw)
    rows = []
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for r in csv.reader(io.StringIO(z.read(name[:-4] + '.csv').decode())):
            timestamp = int(r[0])
            date = dt.datetime.fromtimestamp(timestamp / (1e6 if timestamp > 10**14 else 1e3), dt.timezone.utc).date()
            rows.append([symbol, date.isoformat(), *r[1:6]])
    return rows, {'symbol': symbol, 'month': month, 'url': url, 'sha256': digest,
                  'official_checksum': check, 'rows': len(rows), 'file': f'data/raw/{name}'}


def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        batches = list(pool.map(fetch, [(s, m) for s in SYMBOLS for m in MONTHS]))
    rows = sorted([r for batch, _ in batches for r in batch], key=lambda r: (r[0], r[1]))
    for s in SYMBOLS:
        dates = [r[1] for r in rows if r[0] == s]
        expected = [(dt.date(2024, 10, 1) + dt.timedelta(days=i)).isoformat() for i in range(457)]
        if dates != expected:
            raise ValueError(f'Eksik/tekrarlı gün: {s}')
    with (ROOT / 'data' / 'prices.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['symbol', 'date', 'open', 'high', 'low', 'close', 'volume'])
        w.writerows(rows)
    manifest = {'source': 'Binance Public Data, SPOT, 1d, UTC',
                'downloaded_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
                'warmup': ['2024-10-01', '2024-12-31'], 'evaluation': ['2025-01-01', '2025-12-31'],
                'files': [meta for _, meta in batches]}
    (ROOT / 'data' / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'{len(rows)} günlük kayıt, {len(batches)} doğrulanmış arşiv.')


if __name__ == '__main__':
    main()
