import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import soru_modeli as model
import soru_deneyi as experiment


class QuestionTests(unittest.TestCase):
    def test_turkish_normalization_preserves_rsi(self):
        self.assertEqual(model.tokens("RSI’ın İŞARETİ?"), ["rsi", "ın", "işareti"])
        self.assertEqual(model.tokens("IŞIK"), ["ışık"])

    def test_reference_label_order_includes_empty_prediction_classes(self):
        result = experiment.measures(["rsi", "kesisim"], ["rsi", "rsi"])
        self.assertEqual(result["accuracy"], 0.5)
        self.assertAlmostEqual(result["macro_f1"], (2 / 3) / 8)
        self.assertEqual(sum(sum(row) for row in result["confusion"]), 2)

    def test_noisy_input_is_paired_repeatable_and_changes_text(self):
        value = experiment.noisy_text("Göstergelerin yönü uyuşuyor mu?")
        self.assertTrue(value.isascii())
        self.assertNotEqual(value, "Gostergelerin yonu uyusuyor mu?")
        self.assertEqual(value, experiment.noisy_text("Göstergelerin yönü uyuşuyor mu?"))

    def test_dictionary_and_empty_feature_inputs_can_abstain(self):
        self.assertEqual(model.keyword("Yarın RSI ne olacak?"), "kapsam_disi")
        training = [{"question": "RSI hangi bölgede?", "intent": "rsi"},
                    {"question": "Kapanış kaç USDT?", "intent": "kapanis"}]
        fitted = model.fit(training, "word")
        self.assertNotIn("w:bilinmeyen", fitted["vocab"])
        self.assertEqual(model.predict("bilinmeyen", fitted)["intent"], "kapsam_disi")
        self.assertEqual(model.predict("RSI hangi bölgede?", fitted)["intent"], "rsi")
        self.assertTrue(math.isfinite(model.predict("?", fitted)["score"]))
