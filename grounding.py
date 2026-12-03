"""İki günlük kapanış verisinden, sorunun istediği olgularla sınırlı yanıt üretir."""
import math

import core


LABELS = {
    'ozet': 'Günün özeti',
    'kapanis': 'Kapanış ve günlük değişim',
    'rsi': 'RSI',
    'macd': 'MACD ve sinyal çizgisi',
    'ortalama': 'Hareketli ortalamalar',
    'kesisim': 'Kesişimler',
    'uyum': 'Gösterge uyumu',
    'kapsam_disi': 'Kapsam dışı',
}

# Anahtarlar her iki dönemde de aynı anlamı taşır. Arayüz önceki günü de gösterebilir.
EVIDENCE_FIELDS = {
    'kapanis': ['close'],
    'rsi': ['rsi'],
    'macd': ['macd', 'signal', 'histogram'],
    'ortalama': ['sma20', 'sma50', 'close'],
    'kesisim': ['macd', 'signal', 'sma20', 'sma50'],
    'uyum': ['macd', 'signal', 'sma20', 'sma50'],
    'ozet': ['close', 'rsi', 'macd', 'signal', 'sma20', 'sma50'],
}

_PUNCTUATION = str.maketrans({',': '.', '.': ','})
_ZONES = {'oversold': 'aşırı satım bölgesindeydi', 'overbought': 'aşırı alım bölgesindeydi',
          'neutral': 'nötr bölgedeydi'}
_POSITION = {'up': 'üzerindeydi', 'down': 'altındaydı'}
_CROSS = {'up': 'üzerine çıktı', 'down': 'altına indi'}


def _number(value):
    shown = format(value, ',.2f').translate(_PUNCTUATION)
    return '0,00' if shown == '-0,00' else shown


def _price(row, previous):
    close, old = row['close'], previous['close']
    if close == old:
        return f'Kapanış fiyatı önceki günle aynıydı ({_number(close)} USDT, günlük değişim %0,00).'
    percent = _number(abs(close - old) * 100 / old)
    magnitude = '%0,01’den az' if percent == '0,00' else '%' + percent
    verb = 'yükseldi' if close > old else 'geriledi'
    return f'Fiyat önceki kapanışa göre {magnitude} {verb} ve günü {_number(close)} USDT seviyesinde tamamladı.'


def _rsi_level(value, zone):
    shown = _number(value)
    # 29,999 ve 70,001 gibi gözlemler yuvarlanınca eşikte görünür.
    if shown == '30,00' and zone == 'oversold':
        level = '30,00 eşiğinin hemen altında,'
    elif shown == '70,00' and zone == 'overbought':
        level = '70,00 eşiğinin hemen üzerinde,'
    else:
        level = f'{shown} ile'
    return f'14 günlük RSI {level} {_ZONES[zone]}.'


def _change(difference, direction, unit, tiny_unit, upward, downward):
    if direction == 'equal':
        return 'değişmedi'
    amount = _number(abs(difference))
    magnitude = f'0,01 {tiny_unit} az' if amount == '0,00' else f'{amount} {unit}'
    verb = upward if direction == 'up' else downward
    return f'{magnitude} {verb}'


def _pair(left, right, right_genitive, first, second, direction, show_second=True):
    left = f'{left} ({_number(first)} USDT)'
    suffix = f' ({_number(second)} USDT)' if show_second else ''
    if direction == 'equal':
        return f'{left} ile {right}{suffix} aynı düzeydeydi.'
    qualifier = 'çok az ' if _number(first) == _number(second) else ''
    return f'{left} {right_genitive}{suffix} {qualifier}{_POSITION[direction]}.'


def _positions(facts):
    macd, average = facts['macd_position'], facts['ma_relation']
    left = {'up': 'sinyal çizgisinin üzerinde', 'down': 'sinyal çizgisinin altında',
            'equal': 'sinyal çizgisiyle aynı düzeyde'}[macd]
    right = {'up': '50 günlük ortalamanın üzerindeydi', 'down': '50 günlük ortalamanın altındaydı',
             'equal': '50 günlük ortalamayla aynı düzeydeydi'}[average]
    connector = 'da' if macd == average else 'ise'
    return f'MACD {left}, 20 günlük ortalama {connector} {right}.'


def _crossings(facts):
    """İki kapanıştaki göreli konum değişimini anlatır. Eşitlikten çıkış olaydır."""
    macd, average = facts['macd_cross'], facts['ma_cross']
    if macd != 'none' and average != 'none':
        first = {'up': 'üzerine çıkarken', 'down': 'altına inerken'}[macd]
        return (f'Bu kapanışta MACD sinyal çizgisinin {first} '
                f'20 günlük ortalama 50 günlük ortalamanın {_CROSS[average]}.', '')
    if macd != 'none':
        return (f'Bu kapanışta MACD sinyal çizgisinin {_CROSS[macd]}.',
                '20 ve 50 günlük ortalamalar arasında yeni bir kesişim yoktu.')
    if average != 'none':
        return (f'Bu kapanışta 20 günlük ortalama 50 günlük ortalamanın {_CROSS[average]}.',
                'MACD ile sinyal çizgisi arasında yeni bir kesişim yoktu.')
    return 'Bu kapanışta iki gösterge çiftinde de yeni bir kesişim yoktu.', _positions(facts)


def answers(row, previous) -> dict[str, str]:
    """Yedi alan içi niyet için iki tamamlanmış günün ölçümlerini söze döker."""
    if any(r.get(k) is None or not math.isfinite(r[k]) for r in (row, previous) for k in core.FIELDS):
        raise ValueError('Yanıt için her iki günün de göstergeleri sonlu olmalı.')
    if min(row['close'], previous['close']) <= 0:
        raise ValueError('Kapanış fiyatı pozitif olmalı.')
    facts = core.facts(row, previous)
    price = _price(row, previous)
    rsi = _rsi_level(row['rsi'], facts['rsi_zone'])
    rsi_change = _change(row['rsi'] - previous['rsi'], facts['rsi_direction'],
                         'puan', 'puandan', 'yükseldi', 'geriledi')
    histogram_change = _change(row['histogram'] - previous['histogram'], facts['histogram_direction'],
                               'USDT', 'USDT’den', 'arttı', 'azaldı')
    histogram = _number(row['histogram'])
    if histogram == '0,00' and facts['macd_position'] != 'equal':
        hist_level = 'Histogram iki ondalıkta 0,00 USDT görünüyordu'
    else:
        hist_level = f'Histogram {histogram} USDT düzeyindeydi'
    macd = _pair('MACD', 'sinyal çizgisi', 'sinyal çizgisinin',
                 row['macd'], row['signal'], facts['macd_position'])
    averages = _pair('20 günlük ortalama', '50 günlük ortalama', '50 günlük ortalamanın',
                     row['sma20'], row['sma50'], facts['ma_relation'])
    close_position = _pair('Kapanış', '20 günlük ortalama', '20 günlük ortalamanın',
                           row['close'], row['sma20'], facts['price_position'], show_second=False)
    positions = _positions(facts)
    agreement = {'aligned': 'İki karşılaştırma aynı yöndeydi.',
                 'mixed': 'İki karşılaştırma farklı yönlerdeydi.',
                 'neutral': 'Eşitlik nedeniyle ortak bir yön belirlenemedi.'}[facts['alignment']]
    event, other = _crossings(facts)
    if facts['macd_cross'] != 'none' or facts['ma_cross'] != 'none':
        summary = (event, price, rsi)
    elif facts['rsi_zone'] != 'neutral':
        summary = (rsi, price, positions)
    else:
        summary = (price, positions, rsi)
    return {
        'kapanis': price,
        'rsi': f'{rsi} Önceki güne göre {rsi_change}.',
        'macd': f'{macd} {hist_level} ve önceki güne göre {histogram_change}.',
        'ortalama': f'{averages} {close_position}',
        'kesisim': ' '.join(filter(None, (event, other))),
        'uyum': f'{positions} {agreement}',
        'ozet': ' '.join(summary),
    }
