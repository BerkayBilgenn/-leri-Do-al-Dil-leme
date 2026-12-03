"""Denetimli Türkçedeki iddiaları ayrıştırır ve bağımsız Decimal referansıyla sınar.

Her cümle bütünüyle eşleşmelidir. Sayılar gösterim toleransıyla, yön ve bölge
bildirimleri yuvarlanmamış referans etiketleriyle karşılaştırılır.
"""
from decimal import Decimal
import re


_NUM = r'-?(?:0|[1-9][0-9]{0,2}(?:\.[0-9]{3})*),[0-9]{2}'
# Float hesabının son basamaktaki hatası, tam yarım kuruşluk sınıra eklenir.
_HALF_CENT = Decimal('0.005000001')
_CENT = Decimal('0.01')


def _decimal(token):
    return Decimal(token.replace('.', '').replace(',', '.'))


def _value(token, expected):
    return token != '-0,00' and abs(_decimal(token) - expected) <= _HALF_CENT


def _magnitude(token, less_than, expected):
    if less_than:
        return token == '0,01' and 0 < expected < _CENT
    return _decimal(token) > 0 and _value(token, expected)


def _price(sentence, now, prev):
    close, old = now['close'], prev['close']
    flat = re.fullmatch(rf'Kapanış fiyatı önceki günle aynıydı \(({_NUM}) USDT, günlük değişim %({_NUM})\)', sentence)
    if flat:
        return close == old and _value(flat[1], close) and flat[2] == '0,00'
    match = re.fullmatch(rf'Fiyat önceki kapanışa göre %({_NUM})(’den az)? (yükseldi|geriledi) '
                         rf've günü ({_NUM}) USDT seviyesinde tamamladı', sentence)
    if not match or close == old or old <= 0:
        return False
    direction = 1 if match[3] == 'yükseldi' else -1
    percent = (close / old - 1) * 100
    return direction * percent > 0 and _magnitude(match[1], match[2], abs(percent)) and _value(match[4], close)


def _rsi(sentence, now, facts):
    match = re.fullmatch(rf'14 günlük RSI ({_NUM}) (ile|eşiğinin hemen (?:altında|üzerinde),) '
                         r'(aşırı satım bölgesindeydi|aşırı alım bölgesindeydi|nötr bölgedeydi)', sentence)
    if not match or not _value(match[1], now['rsi']):
        return False
    seen = {'aşırı satım bölgesindeydi': 'oversold', 'aşırı alım bölgesindeydi': 'overbought',
            'nötr bölgedeydi': 'neutral'}[match[3]]
    if seen != facts['rsi_zone']:
        return False
    # Görünen değer eşikteyken sınıf eşik dışındaysa hangi tarafta kaldığı söylenmelidir.
    if match[1] == '30,00' and seen == 'oversold':
        return match[2] == 'eşiğinin hemen altında,' and now['rsi'] < 30
    if match[1] == '70,00' and seen == 'overbought':
        return match[2] == 'eşiğinin hemen üzerinde,' and now['rsi'] > 70
    return match[2] == 'ile'


def _change(text, field, now, prev, facts):
    if field == 'rsi':
        state, unit, bound, up, down = 'rsi_direction', 'puan', 'puandan az', 'yükseldi', 'geriledi'
    else:
        state, unit, bound, up, down = 'histogram_direction', 'USDT', 'USDT’den az', 'arttı', 'azaldı'
    if text == 'değişmedi':
        return facts[state] == 'equal'
    match = re.fullmatch(rf'({_NUM}) ({unit}|{bound}) ({up}|{down})', text)
    if not match:
        return False
    direction = 'up' if match[3] == up else 'down'
    return (facts[state] == direction and
            _magnitude(match[1], match[2] == bound, abs(now[field] - prev[field])))


def _histogram(sentence, now, prev, facts):
    match = re.fullmatch(rf'Histogram (iki ondalıkta )?({_NUM}) USDT (düzeyindeydi|görünüyordu) '
                         r've önceki güne göre (.+)', sentence)
    if not match or not _value(match[2], now['histogram']):
        return False
    rounded_zero = match[2] == '0,00' and facts['macd_position'] != 'equal'
    return (bool(match[1]) == rounded_zero and (match[3] == 'görünüyordu') == rounded_zero and
            _change(match[4], 'histogram', now, prev, facts))


_PAIRS = {
    'macd_position': ('MACD', 'sinyal çizgisi', 'sinyal çizgisinin', 'macd', 'signal'),
    'ma_relation': ('20 günlük ortalama', '50 günlük ortalama', '50 günlük ortalamanın', 'sma20', 'sma50'),
    'price_position': ('Kapanış', '20 günlük ortalama', '20 günlük ortalamanın', 'close', 'sma20'),
}


def _pair(sentence, state, now, facts):
    left, right, possessive, first, second = _PAIRS[state]
    level = rf' \((?P<second>{_NUM}) USDT\)' if state != 'price_position' else ''
    match = re.fullmatch(rf'{left} \((?P<first>{_NUM}) USDT\) (?P<link>ile {right}|{possessive}){level} '
                         r'(?P<slight>çok az )?(?P<side>altındaydı|üzerindeydi|aynı düzeydeydi)', sentence)
    if not match or not _value(match['first'], now[first]):
        return False
    side = {'altındaydı': 'down', 'üzerindeydi': 'up', 'aynı düzeydeydi': 'equal'}[match['side']]
    if side != facts[state] or (side == 'equal') != match['link'].startswith('ile '):
        return False
    if match['slight'] and (side == 'equal' or abs(now[first] - now[second]) > _CENT):
        return False
    if state == 'price_position':
        return True
    equal_on_screen = _decimal(match['first']) == _decimal(match['second'])
    return _value(match['second'], now[second]) and bool(match['slight']) == (equal_on_screen and side != 'equal')


def _positions(sentence, facts):
    match = re.fullmatch(r'MACD (sinyal çizgisinin üzerinde|sinyal çizgisinin altında|sinyal çizgisiyle aynı düzeyde), '
                         r'20 günlük ortalama (da|ise) (50 günlük ortalamanın üzerindeydi|'
                         r'50 günlük ortalamanın altındaydı|50 günlük ortalamayla aynı düzeydeydi)', sentence)
    if not match:
        return False
    left = {'sinyal çizgisinin üzerinde': 'up', 'sinyal çizgisinin altında': 'down',
            'sinyal çizgisiyle aynı düzeyde': 'equal'}[match[1]]
    right = {'50 günlük ortalamanın üzerindeydi': 'up', '50 günlük ortalamanın altındaydı': 'down',
             '50 günlük ortalamayla aynı düzeydeydi': 'equal'}[match[3]]
    return left == facts['macd_position'] and right == facts['ma_relation'] and (match[2] == 'da') == (left == right)


_ABSENCE = {
    'Bu kapanışta iki gösterge çiftinde de yeni bir kesişim yoktu': {'macd_cross': 'none', 'ma_cross': 'none'},
    'MACD ile sinyal çizgisi arasında yeni bir kesişim yoktu': {'macd_cross': 'none'},
    '20 ve 50 günlük ortalamalar arasında yeni bir kesişim yoktu': {'ma_cross': 'none'},
}


def _events(sentence):
    """Cümlede açıkça söylenen tüm (çift, yön) iddialarını döndürür."""
    if sentence in _ABSENCE:
        return _ABSENCE[sentence]
    ending = r'(üzerine çıktı|altına indi)'
    subjects = {'MACD sinyal çizgisinin': 'macd_cross', '20 günlük ortalama 50 günlük ortalamanın': 'ma_cross'}
    dual = re.fullmatch(r'Bu kapanışta MACD sinyal çizgisinin (üzerine çıkarken|altına inerken) '
                        r'20 günlük ortalama 50 günlük ortalamanın ' + ending, sentence)
    if dual:
        return {'macd_cross': 'up' if dual[1] == 'üzerine çıkarken' else 'down',
                'ma_cross': 'up' if dual[2] == 'üzerine çıktı' else 'down'}
    for subject, field in subjects.items():
        single = re.fullmatch('Bu kapanışta ' + subject + ' ' + ending, sentence)
        if single:
            return {field: 'up' if single[1] == 'üzerine çıktı' else 'down'}
    return {}


def _crossing_answer(sentences, facts):
    expected = {k: facts[k] for k in ('macd_cross', 'ma_cross')}
    seen = {}
    positions = 0
    for sentence in sentences:
        claims = _events(sentence)
        if claims and claims.keys().isdisjoint(seen):
            seen.update(claims)
        elif _positions(sentence, facts):
            positions += 1
        else:
            return False
    return seen == expected and positions == int(all(x == 'none' for x in expected.values()))


def verify(intent, text, now, prev, facts) -> bool:
    """Deneyi üreten koddan bağımsız, kısıtlı dilde tam yanıt doğrulaması."""
    if not isinstance(text, str) or not text.endswith('.'):
        return False
    sentences = text[:-1].split('. ')
    size = len(sentences)
    first, last = sentences[0], sentences[-1]
    if intent == 'kapanis':
        return size == 1 and _price(first, now, prev)
    if intent == 'rsi':
        prefix = 'Önceki güne göre '
        return (size == 2 and _rsi(first, now, facts) and last.startswith(prefix) and
                _change(last[len(prefix):], 'rsi', now, prev, facts))
    if intent == 'macd':
        return size == 2 and _pair(first, 'macd_position', now, facts) and _histogram(last, now, prev, facts)
    if intent == 'ortalama':
        return size == 2 and _pair(first, 'ma_relation', now, facts) and _pair(last, 'price_position', now, facts)
    if intent == 'uyum':
        readings = {'İki karşılaştırma aynı yöndeydi': 'aligned', 'İki karşılaştırma farklı yönlerdeydi': 'mixed',
                    'Eşitlik nedeniyle ortak bir yön belirlenemedi': 'neutral'}
        return size == 2 and _positions(first, facts) and readings.get(last) == facts['alignment']
    if intent == 'kesisim':
        return _crossing_answer(sentences, facts)
    if intent == 'ozet' and size == 3:
        events = {k: facts[k] for k in ('macd_cross', 'ma_cross') if facts[k] != 'none'}
        focus = any(_events(s) == events for s in sentences) if events else any(_positions(s, facts) for s in sentences)
        return focus and any(_price(s, now, prev) for s in sentences) and any(_rsi(s, now, facts) for s in sentences)
    return False
