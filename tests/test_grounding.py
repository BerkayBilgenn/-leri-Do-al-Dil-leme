from decimal import Decimal
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import answer_check
import evaluation
import grounding


def record(**values):
    return {key: Decimal(str(value)) for key, value in values.items()}


class GroundedAnswerTests(unittest.TestCase):
    def setUp(self):
        self.now = record(close=1012.50, rsi=72, macd=5.4, signal=4.2,
                          histogram=1.2, sma20=1000, sma50=1020)
        self.prev = record(close=1000, rsi=68.5, macd=2, signal=3,
                           histogram=-1, sma20=1010, sma50=1000)

    def produce(self, now, prev):
        return grounding.answers({k: float(v) for k, v in now.items()},
                                 {k: float(v) for k, v in prev.items()})

    def check(self, intent, text, now=None, prev=None):
        now = self.now if now is None else now
        prev = self.prev if prev is None else prev
        truth = evaluation.reference_facts(now, prev)
        return answer_check.verify(intent, text, now, prev, truth)

    def test_seven_grounded_answers_and_distinct_units(self):
        texts = self.produce(self.now, self.prev)
        expected = {'kapanis', 'rsi', 'macd', 'ortalama', 'kesisim', 'uyum', 'ozet'}
        self.assertEqual(set(texts), expected)
        self.assertEqual(set(grounding.LABELS), expected | {'kapsam_disi'})
        self.assertEqual(set(grounding.EVIDENCE_FIELDS), expected)
        for intent, text in texts.items():
            with self.subTest(intent=intent):
                self.assertTrue(self.check(intent, text), text)
                self.assertTrue(set(grounding.EVIDENCE_FIELDS[intent]) <= self.now.keys())
        self.assertIn('1.012,50 USDT', texts['kapanis'])
        self.assertIn('%1,25', texts['kapanis'])
        self.assertIn('3,50 puan', texts['rsi'])
        self.assertIn('aşırı alım', texts['rsi'])
        self.assertIn('2,20 USDT', texts['macd'])
        self.assertIn('farklı yönlerde', texts['uyum'])
        self.assertFalse(self.check('kapsam_disi', texts['ozet']))

    def test_both_opposite_crossings_survive_summary_selection(self):
        texts = self.produce(self.now, self.prev)
        for intent in ('kesisim', 'ozet'):
            with self.subTest(intent=intent):
                self.assertIn('sinyal çizgisinin üzerine çıkarken', texts[intent])
                self.assertIn('50 günlük ortalamanın altına indi', texts[intent])
                corrupted = texts[intent].replace('altına indi', 'üzerine çıktı')
                self.assertFalse(self.check(intent, corrupted))
        wrong_events = dict(evaluation.reference_facts(self.now, self.prev), ma_cross='none')
        self.assertFalse(answer_check.verify('ozet', texts['ozet'], self.now, self.prev, wrong_events))

    def test_visible_mutations_invalidate_their_claims(self):
        texts = self.produce(self.now, self.prev)
        changes = [
            ('kapanis', '%1,25', '%1,27'),
            ('kapanis', 'USDT', 'USD'),
            ('kapanis', '%', ''),
            ('rsi', '72,00', '70,00'),
            ('rsi', '3,50 puan', '3,50 USDT'),
            ('rsi', 'aşırı alım', 'aşırı satım'),
            ('rsi', 'yükseldi', 'geriledi'),
            ('macd', '4,20 USDT', '3,20 USDT'),
            ('macd', 'arttı', 'azaldı'),
            ('ortalama', '1.020,00 USDT', '1.040,00 USDT'),
            ('ortalama', 'altındaydı', 'üzerindeydi'),
            ('uyum', 'farklı yönlerdeydi', 'aynı yöndeydi'),
            ('ozet', '1.012,50 USDT', '1.020,00 USDT'),
        ]
        for intent, old, new in changes:
            with self.subTest(intent=intent, old=old):
                self.assertIn(old, texts[intent])
                self.assertFalse(self.check(intent, texts[intent].replace(old, new, 1)))
        for intent, text in texts.items():
            with self.subTest(extra_or_missing=intent):
                self.assertFalse(self.check(intent, text + ' Fiyat yarın artacak.'))
                self.assertFalse(self.check(intent, text + ' ' + text))
                self.assertFalse(self.check(intent, text.split('. ')[-1].removesuffix('.')))
        self.assertFalse(self.check('rsi', texts['rsi'].split('. ')[0] + '.'))
        wrong_prev = dict(self.prev, close=Decimal('1010'))
        self.assertFalse(self.check('kapanis', texts['kapanis'], prev=wrong_prev))

    def test_flat_day_includes_threshold_in_neutral_zone_and_no_crossing(self):
        for boundary in (30, 70):
            now = record(close=110, rsi=boundary, macd=1, signal=1,
                         histogram=0, sma20=110, sma50=110)
            texts = self.produce(now, now)
            self.assertIn('nötr', texts['rsi'])
            self.assertIn('değişmedi', texts['rsi'])
            self.assertIn('%0,00', texts['kapanis'])
            self.assertIn('aynı düzeyde', texts['ortalama'])
            self.assertIn('Eşitlik', texts['uyum'])
            self.assertIn('yeni bir kesişim yoktu', texts['kesisim'])
            for intent, text in texts.items():
                with self.subTest(boundary=boundary, intent=intent):
                    self.assertTrue(self.check(intent, text, now, now), text)

    def test_touch_is_absence_and_departure_from_equality_is_an_event(self):
        touch = dict(self.now, macd=self.now['signal'], histogram=Decimal(0),
                     sma20=self.now['sma50'])
        for now, prev, has_events in ((touch, self.prev, False), (self.now, touch, True)):
            texts = self.produce(now, prev)
            for intent in ('kesisim', 'ozet', 'uyum'):
                self.assertTrue(self.check(intent, texts[intent], now, prev), texts[intent])
            self.assertEqual('üzerine çıkarken' in texts['kesisim'], has_events)
        single = dict(self.now, sma20=self.now['sma50'])
        texts = self.produce(single, self.prev)
        self.assertIn('üzerine çıktı', texts['kesisim'])
        self.assertIn('yeni bir kesişim yoktu', texts['kesisim'])
        self.assertTrue(self.check('kesisim', texts['kesisim'], single, self.prev))
        self.assertTrue(self.check('ozet', texts['ozet'], single, self.prev))
        first_sentence = texts['kesisim'].split('. ')[0] + '.'
        self.assertFalse(self.check('kesisim', first_sentence, single, self.prev))

    def test_tiny_real_changes_and_thresholds_survive_display_rounding(self):
        now = record(close='100.001', rsi='29.999', macd='1.0008', signal='1.0009',
                     histogram='-0.0001', sma20='100.002', sma50='100.003')
        prev = record(close=100, rsi='29.998', macd='1.0009', signal='1.0009',
                      histogram=0, sma20='100.002', sma50='100.003')
        texts = self.produce(now, prev)
        self.assertIn('%0,01’den az', texts['kapanis'])
        self.assertIn('30,00 eşiğinin hemen altında', texts['rsi'])
        self.assertIn('0,01 puandan az', texts['rsi'])
        self.assertIn('çok az altındaydı', texts['macd'])
        self.assertNotIn('-0,00', ' '.join(texts.values()))
        for intent, text in texts.items():
            with self.subTest(intent=intent):
                self.assertTrue(self.check(intent, text, now, prev), text)
        self.assertFalse(self.check('kapanis', texts['kapanis'].replace('0,01', '0,00'), now, prev))
        self.assertFalse(self.check('rsi', texts['rsi'].replace('altında', 'üzerinde'), now, prev))


if __name__ == '__main__':
    unittest.main()
