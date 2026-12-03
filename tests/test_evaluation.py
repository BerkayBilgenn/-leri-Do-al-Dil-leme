from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import core
import evaluation


class TextTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(close=100., rsi=75., macd=2., signal=1., histogram=1., sma20=102., sma50=99.)
        self.previous = dict(close=99., rsi=72., macd=0., signal=1., histogram=-1., sma20=98., sma50=99.)
        self.expected = dict(rsi_zone='overbought', rsi_direction='up', macd_position='up',
                             histogram_direction='up', ma_relation='up', price_position='down',
                             alignment='aligned', macd_cross='up', ma_cross='up')

    def test_generated_text_and_semantics(self):
        text = core.generate(self.row, self.previous)
        score = evaluation.score(text, self.row, self.expected)
        self.assertTrue(score['complete'])
        self.assertEqual(score['numeric_correct'], 7)
        self.assertEqual(score['state_correct'], 7)
        self.assertEqual(score['event_tp'], 2)

    def test_wrong_number_is_detected(self):
        text = core.generate(self.row, self.previous).replace('RSI(14): 75,00', 'RSI(14): 74,00')
        self.assertFalse(evaluation.score(text, self.row, self.expected)['complete'])

    def test_wrong_relation_is_detected(self):
        text = core.generate(self.row, self.previous).replace('MACD sinyal çizgisinin üzerinde', 'MACD sinyal çizgisinin altında')
        score = evaluation.score(text, self.row, self.expected)
        self.assertEqual(score['state_wrong'], 1)
        self.assertFalse(score['complete'])

    def test_omission_and_ablation(self):
        a = evaluation.score(core.generate(self.row, self.previous, 'template'), self.row, self.expected)
        b = evaluation.score(core.generate(self.row, self.previous, 'no_context'), self.row, self.expected)
        self.assertEqual(a['state_correct'], 0)
        self.assertEqual(b['state_correct'], 6)
        self.assertFalse(b['complete'])

    def test_extra_conflicting_claim_is_not_overwritten(self):
        text = core.generate(self.row, self.previous) + ' MACD sinyal çizgisinin altında.'
        self.assertFalse(evaluation.score(text, self.row, self.expected)['complete'])

    def test_missing_history_rejected(self):
        with self.assertRaises(ValueError):
            core.generate(dict(self.row, rsi=None), self.previous)

    def test_repeated_event_does_not_inflate_true_positive_count(self):
        text = core.generate(self.row, self.previous) + ' MACD-sinyal için yukarı yönlü kesişim oluştu.'
        score = evaluation.score(text, self.row, self.expected)
        self.assertEqual(score['event_tp'], 2)
        self.assertFalse(score['complete'])

    def test_reference_agrees_with_known_rsi(self):
        r = evaluation.reference([1, 2, 1, 2, 1], rsi_period=2)
        self.assertEqual([None if x['rsi'] is None else float(x['rsi']) for x in r], [None, None, 50., 75., 37.5])


if __name__ == '__main__':
    unittest.main()
