"""Teknik göstergeler ve Türkçe veriden metne üretim."""
import math

FIELDS = ('close', 'rsi', 'macd', 'signal', 'histogram', 'sma20', 'sma50')
LABELS = ('Kapanış', 'RSI(14)', 'MACD', 'Sinyal', 'Histogram', 'SMA(20)', 'SMA(50)')


def sma(values, period):
    if period < 1:
        raise ValueError('Periyot pozitif olmalı.')
    return [None if i + 1 < period else sum(values[i-period+1:i+1]) / period
            for i in range(len(values))]


def ema(values, period):
    if period < 1:
        raise ValueError('Periyot pozitif olmalı.')
    out = []
    a = 2.0 / (period + 1)
    for value in values:
        out.append(value if not out else a * value + (1-a) * out[-1])
    return out


def rsi(values, period=14):
    if period < 1:
        raise ValueError('Periyot pozitif olmalı.')
    out = [None] * len(values)
    if len(values) <= period:
        return out
    gains = [max(b-a, 0) for a, b in zip(values, values[1:])]
    losses = [max(a-b, 0) for a, b in zip(values, values[1:])]
    gain, loss = sum(gains[:period]) / period, sum(losses[:period]) / period
    for i in range(period, len(values)):
        if i > period:
            gain = (gain * (period-1) + gains[i-1]) / period
            loss = (loss * (period-1) + losses[i-1]) / period
        out[i] = 50.0 if gain == loss == 0 else (100.0 if loss == 0 else 100 - 100 / (1 + gain/loss))
    return out


def indicators(values):
    if any(not math.isfinite(v) or v <= 0 for v in values):
        raise ValueError('Kapanışlar pozitif ve sonlu olmalı.')
    short, long = ema(values, 12), ema(values, 26)
    macd = [a-b for a, b in zip(short, long)]
    signal = ema(macd, 9)
    series = [values, rsi(values), macd, signal,
              [a-b for a, b in zip(macd, signal)], sma(values, 20), sma(values, 50)]
    return [dict(zip(FIELDS, row)) for row in zip(*series)]


def sign(value):
    return 'up' if value > 1e-10 else ('down' if value < -1e-10 else 'equal')


def zone(value):
    return 'oversold' if value < 30 else ('overbought' if value > 70 else 'neutral')


def cross(previous, current):
    before, now = sign(previous), sign(current)
    if now == 'up' and before in ('down', 'equal'):
        return 'up'
    if now == 'down' and before in ('up', 'equal'):
        return 'down'
    return 'none'


def facts(row, previous):
    macd_pos = sign(row['macd'] - row['signal'])
    ma_pos = sign(row['sma20'] - row['sma50'])
    return {
        'rsi_zone': zone(row['rsi']),
        'rsi_direction': sign(row['rsi'] - previous['rsi']),
        'macd_position': macd_pos,
        'histogram_direction': sign(row['histogram'] - previous['histogram']),
        'ma_relation': ma_pos,
        'price_position': sign(row['close'] - row['sma20']),
        'alignment': 'neutral' if 'equal' in (macd_pos, ma_pos) else ('aligned' if macd_pos == ma_pos else 'mixed'),
        'macd_cross': cross(previous['macd']-previous['signal'], row['macd']-row['signal']),
        'ma_cross': cross(previous['sma20']-previous['sma50'], row['sma20']-row['sma50']),
    }


def tr_number(value):
    # Yuvarlamadan sonra eksi sıfır yazılmasını önle.
    rounded = round(value, 2)
    return f'{0.0 if rounded == 0 else rounded:.2f}'.replace('.', ',')


def generate(row, previous, method='events'):
    if method not in ('template', 'events', 'no_context'):
        raise ValueError('Bilinmeyen yöntem.')
    if any(row.get(k) is None or previous.get(k) is None for k in FIELDS):
        raise ValueError('Açıklama için yeterli geçmiş veri yok.')
    numeric = '; '.join(f'{label}: {tr_number(row[key])}' for key, label in zip(FIELDS, LABELS)) + '.'
    if method == 'template':
        return numeric
    f = facts(row, previous)
    direction = {'up': 'arttı', 'down': 'azaldı', 'equal': 'değişmedi'}
    position = {'up': 'üzerinde', 'down': 'altında', 'equal': 'eşit düzeyde'}
    zone_words = {'oversold': 'aşırı satım bölgesinde', 'overbought': 'aşırı alım bölgesinde', 'neutral': 'nötr bölgede'}
    sentences = [numeric,
        f"RSI {zone_words[f['rsi_zone']]} ve önceki güne göre {direction[f['rsi_direction']]}",
        f"MACD sinyal çizgisinin {position[f['macd_position']]}; histogram önceki güne göre {direction[f['histogram_direction']]}",
        f"SMA(20), SMA(50) ile karşılaştırıldığında {position[f['ma_relation']]}; kapanış SMA(20) ile karşılaştırıldığında {position[f['price_position']]}"]
    if method == 'events':
        alignment = {'mixed': 'MACD ve hareketli ortalama ilişkileri farklı yönlerde',
                     'aligned': 'MACD ve hareketli ortalama ilişkileri aynı yönde',
                     'neutral': 'MACD ve hareketli ortalama ilişkilerinde en az bir eşitlik var'}
        sentences.append(alignment[f['alignment']])
    for key, subject in [('macd_cross', 'MACD-sinyal'), ('ma_cross', 'SMA(20)-SMA(50)')]:
        event = f[key]
        sentences.append(f'{subject} için yeni kesişim yok' if event == 'none' else
                         f"{subject} için {'yukarı' if event == 'up' else 'aşağı'} yönlü kesişim oluştu")
    return '. '.join(sentences).replace('..', '.') + '.'
