"""Üretici modülünü içe aktarmayan hesap referansı ve kısıtlı Türkçe ayrıştırıcı."""
from decimal import Decimal, localcontext
import re

NUMERIC = ('close', 'rsi', 'macd', 'signal', 'histogram', 'sma20', 'sma50')
STATES = ('rsi_zone', 'rsi_direction', 'macd_position', 'histogram_direction',
          'ma_relation', 'price_position', 'alignment')
EVENTS = ('macd_cross', 'ma_cross')


def reference(prices, rsi_period=14):
    """EMA/RMA'yı yineleme yerine sonlu ağırlıklı toplamla hesaplayan referans.

    Üreticideki float yinelemesi paylaşılmaz. Decimal 40 basamak kullanılır.
    """
    with localcontext() as context:
        context.prec = 40
        p = [Decimal(str(v)) for v in prices]

        def weighted(series, alpha, seed, start):
            beta = 1-alpha
            powers = [beta**i for i in range(len(series)+1)]
            out = [None] * len(series)
            for t in range(start, len(series)):
                out[t] = seed * powers[t-start] + alpha * sum(
                    (series[j] * powers[t-j] for j in range(start+1, t+1)), Decimal(0))
            return out

        if not p:
            return []
        fast = weighted(p, Decimal(2)/13, p[0], 0)
        slow = weighted(p, Decimal(2)/27, p[0], 0)
        macd = [a-b for a, b in zip(fast, slow)]
        signal = weighted(macd, Decimal(2)/10, macd[0], 0)
        gains = [Decimal(0)] + [max(p[i]-p[i-1], Decimal(0)) for i in range(1, len(p))]
        losses = [Decimal(0)] + [max(p[i-1]-p[i], Decimal(0)) for i in range(1, len(p))]
        rsi = [None] * len(p)
        if len(p) > rsi_period:
            seed_g = sum(gains[1:rsi_period+1]) / rsi_period
            seed_l = sum(losses[1:rsi_period+1]) / rsi_period
            avg_g = weighted(gains, Decimal(1)/rsi_period, seed_g, rsi_period)
            avg_l = weighted(losses, Decimal(1)/rsi_period, seed_l, rsi_period)
            for t in range(rsi_period, len(p)):
                g, loss = avg_g[t], avg_l[t]
                rsi[t] = Decimal(50) if g == loss == 0 else (Decimal(100) if loss == 0 else 100-100/(1+g/loss))
        return [dict(close=p[t], rsi=rsi[t], macd=macd[t], signal=signal[t],
                     histogram=macd[t]-signal[t],
                     sma20=sum(p[t-19:t+1])/20 if t >= 19 else None,
                     sma50=sum(p[t-49:t+1])/50 if t >= 49 else None) for t in range(len(p))]


def reference_facts(row, previous):
    """Bağımsız eşik tablosu. 1e-10 eşitlik toleransı sözleşmenin parçasıdır."""
    def compare(a, b):
        gap = a-b
        return 'equal' if abs(gap) <= Decimal('0.0000000001') else ('up' if gap > 0 else 'down')

    def crossing(a, b):
        now = compare(b, Decimal(0))
        old = compare(a, Decimal(0))
        return now if now != 'equal' and now != old else 'none'

    m = compare(row['macd'], row['signal'])
    ma = compare(row['sma20'], row['sma50'])
    return dict(rsi_zone='oversold' if row['rsi'] < 30 else ('overbought' if row['rsi'] > 70 else 'neutral'),
                rsi_direction=compare(row['rsi'], previous['rsi']), macd_position=m,
                histogram_direction=compare(row['histogram'], previous['histogram']), ma_relation=ma,
                price_position=compare(row['close'], row['sma20']),
                alignment='neutral' if 'equal' in (m, ma) else ('aligned' if m == ma else 'mixed'),
                macd_cross=crossing(previous['macd']-previous['signal'], row['macd']-row['signal']),
                ma_cross=crossing(previous['sma20']-previous['sma50'], row['sma20']-row['sma50']))


def parse(text):
    """Yalnızca prototipin kontrollü Türkçesi için; genel NLU modeli değildir.

    Yinelenen/çelişen iddialar listede korunur, son değerle ezilmez.
    """
    out = {key: [] for key in NUMERIC + STATES + EVENTS}
    labels = [r'Kapanış', r'RSI\(14\)', 'MACD', 'Sinyal', 'Histogram', r'SMA\(20\)', r'SMA\(50\)']
    for key, label in zip(NUMERIC, labels):
        out[key] = [Decimal(v.replace(',', '.')) for v in re.findall(r'(?<!\w)' + label + r':\s*(-?\d+,\d{2})(?!\d)', text)]
    patterns = {
        'rsi_zone': (r'RSI (aşırı satım bölgesinde|aşırı alım bölgesinde|nötr bölgede)',
                     {'aşırı satım bölgesinde': 'oversold', 'aşırı alım bölgesinde': 'overbought', 'nötr bölgede': 'neutral'}),
        'rsi_direction': (r'RSI [^.]+?önceki güne göre (arttı|azaldı|değişmedi)', {'arttı': 'up', 'azaldı': 'down', 'değişmedi': 'equal'}),
        'histogram_direction': (r'histogram önceki güne göre (arttı|azaldı|değişmedi)', {'arttı': 'up', 'azaldı': 'down', 'değişmedi': 'equal'}),
        'macd_position': (r'MACD sinyal çizgisinin (üzerinde|altında|eşit düzeyde)', {'üzerinde': 'up', 'altında': 'down', 'eşit düzeyde': 'equal'}),
        'ma_relation': (r'SMA\(20\), SMA\(50\) ile karşılaştırıldığında (üzerinde|altında|eşit düzeyde)', {'üzerinde': 'up', 'altında': 'down', 'eşit düzeyde': 'equal'}),
        'price_position': (r'kapanış SMA\(20\) ile karşılaştırıldığında (üzerinde|altında|eşit düzeyde)', {'üzerinde': 'up', 'altında': 'down', 'eşit düzeyde': 'equal'}),
        'alignment': (r'MACD ve hareketli ortalama ilişkileri( farklı yönlerde| aynı yönde|nde en az bir eşitlik var)',
                      {' farklı yönlerde': 'mixed', ' aynı yönde': 'aligned', 'nde en az bir eşitlik var': 'neutral'}),
    }
    for key, (pattern, lookup) in patterns.items():
        out[key] = [lookup[v] for v in re.findall(pattern, text)]
    for key, prefix in [('macd_cross', 'MACD-sinyal'), ('ma_cross', r'SMA\(20\)-SMA\(50\)')]:
        out[key] = [{'yeni kesişim yok': 'none', 'yukarı yönlü kesişim oluştu': 'up', 'aşağı yönlü kesişim oluştu': 'down'}[v]
                    for v in re.findall(prefix + r' için (yeni kesişim yok|yukarı yönlü kesişim oluştu|aşağı yönlü kesişim oluştu)', text)]
    return out


def score(text, row, facts):
    parsed = parse(text)
    result = {}
    complete = True
    for prefix, fields in [('numeric', NUMERIC), ('state', STATES)]:
        emitted = correct = wrong = covered = 0
        for key in fields:
            expected = Decimal(str(row[key])) if prefix == 'numeric' else facts[key]
            checks = [abs(v-expected) <= Decimal('0.005000001') if prefix == 'numeric' else v == expected for v in parsed[key]]
            emitted += len(checks)
            correct += sum(checks)
            wrong += len(checks)-sum(checks)
            covered += int(any(checks))
            complete &= len(checks) == 1 and all(checks)
        result.update({f'{prefix}_emitted': emitted, f'{prefix}_correct': correct,
                       f'{prefix}_wrong': wrong, f'{prefix}_covered': covered,
                       f'{prefix}_required': len(fields)})
    tp = fp = fn = 0
    for key in EVENTS:
        expected = facts[key]
        # Olay düzeyinde sayım: aynı doğru olayın tekrarı TP'yi artırmaz.
        positives = {v for v in parsed[key] if v != 'none'}
        tp += sum(v == expected for v in positives)
        fp += sum(v != expected for v in positives)
        fn += int(expected != 'none' and expected not in positives)
        complete &= parsed[key] == [expected]
    result.update(event_tp=tp, event_fp=fp, event_fn=fn, complete=bool(complete))
    return result
