import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from run import load_prices


class DataTests(unittest.TestCase):
    def test_packaged_archive_hashes(self):
        manifest = json.loads((ROOT/'data/manifest.json').read_text())
        self.assertEqual(len(manifest['files']), 45)
        for source in manifest['files']:
            self.assertEqual(hashlib.sha256((ROOT/source['file']).read_bytes()).hexdigest(), source['sha256'])
            self.assertEqual(source['sha256'], source['official_checksum'])

    def test_normalized_prices_match_raw_archives(self):
        expected = {}
        for archive in sorted((ROOT/'data/raw').glob('*.zip')):
            symbol = archive.name.split('-')[0]
            with zipfile.ZipFile(archive) as z:
                for row in csv.reader(z.read(z.namelist()[0]).decode().splitlines()):
                    expected[(symbol, row[0])] = row[1:6]
        self.assertEqual(len(expected), 1371)
        groups = load_prices(ROOT/'data/prices.csv')
        import datetime as dt
        for symbol, rows in groups.items():
            self.assertEqual(len(rows), 457)
            for r in rows:
                date = dt.datetime.combine(dt.date.fromisoformat(r['date']), dt.time(), tzinfo=dt.timezone.utc)
                units = 1000000 if r['date'] >= '2025-01-01' else 1000
                key = (symbol, str(int(date.timestamp())*units))
                self.assertEqual([r[k] for k in ('open','high','low','close','volume')], expected[key])

    def test_duplicate_day_rejected(self):
        lines = (ROOT/'data/prices.csv').read_text().splitlines()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'duplicate.csv'
            path.write_text('\n'.join(lines + [lines[1]]))
            with self.assertRaises(ValueError):
                load_prices(path)


if __name__ == '__main__':
    unittest.main()
