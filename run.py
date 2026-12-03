"""Çevrimdışı deney ve demo: python3 run.py"""
import argparse
from collections import Counter, defaultdict
import csv
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import sys
import core
import evaluation
import answer_check
import grounding
from soru_deneyi import run_experiment

ROOT = Path(__file__).resolve().parent
METHODS = ('template', 'no_context', 'events')


def load_prices(path):
    groups = defaultdict(list)
    with Path(path).open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            dt.date.fromisoformat(row['date'])
            values = [float(row[k]) for k in ('open', 'high', 'low', 'close', 'volume')]
            if not all(math.isfinite(v) for v in values):
                raise ValueError('Sonlu olmayan fiyat/hacim.')
            o, high, low, close, vol = values
            if low <= 0 or vol < 0 or not low <= min(o, close) <= max(o, close) <= high:
                raise ValueError('Geçersiz OHLC/hacim.')
            groups[row['symbol']].append(row)
    if not groups:
        raise ValueError('Boş veri kümesi.')
    for symbol, rows in groups.items():
        rows.sort(key=lambda r: r['date'])
        if len(rows) < 51:
            raise ValueError(f'Yetersiz geçmiş: {symbol}')
        for a, b in zip(rows, rows[1:]):
            if (dt.date.fromisoformat(b['date']) - dt.date.fromisoformat(a['date'])).days != 1:
                raise ValueError(f'Eksik veya tekrarlı gün: {symbol}')
    return groups


def ratio(a, b):
    return a/b if b else None


def summarize(scores):
    total = Counter()
    for s in scores:
        total.update(s)
    out = dict(total)
    for prefix in ('numeric', 'state'):
        out[prefix+'_precision'] = ratio(total[prefix+'_correct'], total[prefix+'_emitted'])
        out[prefix+'_recall'] = ratio(total[prefix+'_covered'], total[prefix+'_required'])
    out['event_precision'] = ratio(total['event_tp'], total['event_tp']+total['event_fp'])
    out['event_recall'] = ratio(total['event_tp'], total['event_tp']+total['event_fn'])
    out['complete_rate'] = ratio(total['complete'], len(scores))
    out['records'] = len(scores)
    return out


def mutations(text, fact):
    match = re.search(r'RSI\(14\): (-?\d+,\d{2})', text)
    changed = core.tr_number(float(match[1].replace(',', '.')) + 1)
    yield 'numeric_change', text[:match.start(1)] + changed + text[match.end(1):]
    relation = 'üzerinde' if fact['macd_position'] == 'up' else ('altında' if fact['macd_position'] == 'down' else 'eşit düzeyde')
    reversed_relation = 'altında' if relation == 'üzerinde' else 'üzerinde'
    yield 'relation_reversal', text.replace('MACD sinyal çizgisinin '+relation, 'MACD sinyal çizgisinin '+reversed_relation)
    yield 'numeric_omission', re.sub(r'RSI\(14\): -?\d+,\d{2}; ', '', text)
    for key, subject in [('macd_cross', 'MACD-sinyal'), ('ma_cross', 'SMA(20)-SMA(50)')]:
        if fact[key] != 'none':
            old = 'yukarı' if fact[key] == 'up' else 'aşağı'
            new = 'aşağı' if old == 'yukarı' else 'yukarı'
            yield 'event_reversal', text.replace(subject+' için '+old, subject+' için '+new)


def run(data, output, demo):
    groups = load_prices(data)
    output.mkdir(parents=True, exist_ok=True)
    records, corrupted = [], []
    history = {}
    answer_results = []
    scores = {m: [] for m in METHODS}
    by_symbol = {}
    max_error = {k: 0.0 for k in evaluation.NUMERIC}
    rule_disagreements = 0
    for symbol, prices in sorted(groups.items()):
        calculated = core.indicators([float(r['close']) for r in prices])
        ref = evaluation.reference([r['close'] for r in prices])
        history[symbol] = [dict(date=source['date'], **values) for source, values in zip(prices, calculated)]
        counts = Counter()
        for i, (source, row) in enumerate(zip(prices, calculated)):
            if not '2025-01-01' <= source['date'] <= '2025-12-31':
                continue
            if i == 0 or any(v is None for v in calculated[i-1].values()):
                raise ValueError('Değerlendirme öncesinde yeterli ısınma verisi yok.')
            truth = evaluation.reference_facts(ref[i], ref[i-1])
            rule_disagreements += int(truth != core.facts(row, calculated[i-1]))
            for k in evaluation.NUMERIC:
                max_error[k] = max(max_error[k], abs(float(ref[i][k])-row[k]))
            texts = {m: core.generate(row, calculated[i-1], m) for m in METHODS}
            for method, text in texts.items():
                scores[method].append(evaluation.score(text, ref[i], truth))
            answers = grounding.answers(row, calculated[i-1])
            answer_results.append({key: answer_check.verify(key, text, ref[i], ref[i-1], truth)
                                   for key, text in answers.items()})
            item = dict(symbol=symbol, date=source['date'], values=row, facts=truth, texts=texts,
                        previous_date=prices[i-1]['date'], previous=calculated[i-1], answers=answers)
            records.append(item)
            counts.update(records=1, macd_cross=int(truth['macd_cross'] != 'none'),
                          ma_cross=int(truth['ma_cross'] != 'none'), mixed=int(truth['alignment'] == 'mixed'))
            for kind, text in mutations(texts['events'], truth):
                score = evaluation.score(text, ref[i], truth)
                corrupted.append(dict(symbol=symbol, date=source['date'], kind=kind, text=text, detected=not score['complete']))
        by_symbol[symbol] = dict(counts)
    if not records:
        raise ValueError('2025 değerlendirme döneminde kayıt bulunamadı.')
    if rule_disagreements or max(max_error.values()) > 1e-7:
        raise ValueError('Bağımsız hesap referansı ile uyuşmazlık.')
    perturbations = {}
    for kind in sorted({r['kind'] for r in corrupted}):
        batch = [r for r in corrupted if r['kind'] == kind]
        perturbations[kind] = dict(total=len(batch), detected=sum(r['detected'] for r in batch))
    metrics = dict(dataset=dict(total_rows=sum(map(len, groups.values())), evaluation_rows=len(records),
                               warmup_rows=sum(map(len, groups.values()))-len(records),
                               period=['2025-01-01', '2025-12-31'], by_symbol=by_symbol,
                               prices_sha256=hashlib.sha256(data.read_bytes()).hexdigest()),
                   methods={m: summarize(v) for m, v in scores.items()},
                   reference=dict(max_absolute_error=max_error, fact_disagreements=rule_disagreements, tolerance=1e-7),
                   perturbations=perturbations, clean_rejected=sum(not s['complete'] for s in scores['events']),
                   environment=dict(python=sys.version.split()[0], platform=platform.platform()),
                   limitations=['Günlük rapor ve yanıt cümleleri kontrollü Türkçe ile üretilir. Soru niyeti için eğitilmiş sınıflandırıcı kullanılır.',
                                'Ayrıştırıcı yalnızca kontrollü üretim dilini kapsar.',
                                'İnsan okunabilirlik değerlendirmesi veya yatırım getirisi deneyi yapılmadı.'])
    (output/'metrics.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
    for name, batch in [('records', records), ('perturbations', corrupted)]:
        with (output/f'{name}.jsonl').open('w', encoding='utf-8') as f:
            for row in batch:
                f.write(json.dumps(row, ensure_ascii=False)+'\n')
    with (output/'indicators.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['symbol', 'date', *evaluation.NUMERIC, *evaluation.STATES, *evaluation.EVENTS])
        w.writeheader()
        w.writerows(dict(symbol=r['symbol'], date=r['date'], **r['values'], **r['facts']) for r in records)
    model, query_report = run_experiment(ROOT/'data/sorular.tsv', output, records, answer_results)
    app = dict(records=records, metrics=metrics, queryModel=model, qaMetrics=query_report,
               labelNames=grounding.LABELS, evidenceFields=grounding.EVIDENCE_FIELDS, history=history)
    payload = json.dumps(app, ensure_ascii=False, allow_nan=False, separators=(',', ':')).replace('<', '\\u003c')
    template = (ROOT/'demo_template.html').read_text(encoding='utf-8')
    for marker, filename in [('__CSS__', 'ui.css'), ('__INFERENCE__', 'inference.js'), ('__UI__', 'ui.js')]:
        if template.count(marker) != 1:
            raise ValueError('Demo şablonunda beklenen alan bulunamadı: '+marker)
        template = template.replace(marker, (ROOT/filename).read_text(encoding='utf-8'))
    if template.count('__PAYLOAD__') != 1:
        raise ValueError('Demo veri alanı eksik.')
    demo.parent.mkdir(parents=True, exist_ok=True)
    demo.write_text(template.replace('__PAYLOAD__', payload), encoding='utf-8')
    print(json.dumps(dict(evaluation_rows=len(records), reference_max_error=max(max_error.values()),
                          methods={m: dict(complete=v['complete_rate'], state_recall=v['state_recall'], event_recall=v['event_recall']) for m, v in metrics['methods'].items()},
                          perturbations=perturbations, soru_modeli=query_report['deployed'],
                          test_makro_f1=query_report['methods'][query_report['deployed']]['macro_f1']),
                     ensure_ascii=False, indent=2))
    return metrics


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT/'data/prices.csv')
    parser.add_argument('--output', type=Path, default=ROOT/'results')
    parser.add_argument('--demo', type=Path, default=ROOT/'demo.html')
    args = parser.parse_args()
    run(args.data, args.output, args.demo)
