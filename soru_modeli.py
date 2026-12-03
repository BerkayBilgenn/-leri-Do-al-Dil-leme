"""Çevrimdışı Türkçe niyet sınıflandırması. Eğitim ve kestirim standart Python ile çalışır."""
from collections import Counter
import math
import re
import unicodedata

LABELS = ["kapanis", "rsi", "macd", "ortalama", "kesisim", "uyum", "ozet", "kapsam_disi"]
OUT = "kapsam_disi"
EPOCHS = 72
RATE = 8.0
PENALTY = 0.001
THRESHOLDS = (0.0, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60)

# Tüm karşılaştırma yöntemleri aynı açık alan sınırını kullanır. Sınıflandırıcı,
# bu ifadeleri içermeyen kapsam dışı soruları da eğitimden tanımaya çalışır.
SCOPE_PATTERN = (r"\b(yarin|gelecek hafta|onumuzdeki|tahmin[a-z]*|alinir mi|satilir mi|"
                 r"almali[a-z]*|satmali[a-z]*|kaldirac[a-z]*|emir ver[a-z]*|"
                 r"stop loss|haberler[a-z]*|dakikalik|saatlik|haftalik|canli fiyat|"
                 r"bollinger[a-z]*|stoka[sz]tik[a-z]*|order book)\b")
RULES = [
    ("uyum", r"\b(uyum[a-z]*|uyus[a-z]*|celis[a-z]*|ayris[a-z]*|ayni yon[a-z]*|farkli yon[a-z]*|teyit[a-z]*|ortus[a-z]*)\b"),
    ("kesisim", r"\b(kesis[a-z]*|kesti[a-z]*|kesmis[a-z]*|kesti mi|capraz[a-z]*|crossover)\b"),
    ("ozet", r"\b(ozet[a-z]*|genel[a-z]*|butun[a-z]*|toplu[a-z]*|one cikan[a-z]*|kisaca)\b"),
    ("rsi", r"\b(rsi[a-z]*|goreli guc|goreceli guc|asiri alim|asiri satim)\b"),
    ("macd", r"\b(macd[a-z]*|histogram[a-z]*|sinyal[a-z]*|sutun[a-z]*)\b"),
    ("ortalama", r"\b(sma[0-9]*|ortalam[a-z]*|20 gun[a-z]*|50 gun[a-z]*)\b"),
    ("kapanis", r"\b(kapan[a-z]*|fiyat[a-z]*|yuzde[a-z]*|kactan|getiri[a-z]*)\b"),
]


def tokens(text):
    normalized = unicodedata.normalize("NFC", text).translate(str.maketrans({"I": "ı", "İ": "i"})).lower()
    words = re.findall(r"[a-zçğıöşü0-9]+", normalized)
    return ["rsi" if word == "rsı" else word for word in words]


def ascii_turkish(text):
    return text.translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU"))


def features(words, kind):
    counts = Counter("w:" + token for token in words)
    counts.update("b:" + left + "|" + right for left, right in zip(words, words[1:]))
    if kind == "hybrid":
        for token in words:
            padded = "^" + token + "$"
            for width in (3, 4, 5):
                counts.update("c:" + padded[i:i+width] for i in range(len(padded)-width+1))
    return counts


def keyword(question):
    text = ascii_turkish(" ".join(tokens(question)))
    if re.search(SCOPE_PATTERN, text):
        return OUT
    return next((label for label, pattern in RULES if re.search(pattern, text)), OUT)


def vector(counts, model):
    blocks = [{}, {}]
    for feature, count in counts.items():
        index = model["vocab"].get(feature)
        if index is not None:
            block = blocks[int(feature.startswith("c:"))]
            block[index] = (1 + math.log(count)) * model["idf"][index]
    scale = math.sqrt(sum(bool(block) for block in blocks))
    result = {}
    for block in blocks:
        if block:
            norm = math.sqrt(sum(value*value for value in block.values())) * scale
            result.update((i, value/norm) for i, value in block.items())
    return result


def probabilities(x, weights, bias):
    logits = bias.copy()
    for i, value in x.items():
        for j, weight in enumerate(weights[i]):
            logits[j] += value * weight
    peak = max(logits)
    exps = [math.exp(val-peak) for val in logits]
    total = sum(exps)
    return [val/total for val in exps]


def fit(training, kind):
    if kind not in ("word", "hybrid") or not training:
        raise ValueError("Öğretim için soru kayıtları ve geçerli özellik türü gerekli.")
    counts = [features(tokens(row["question"]), kind) for row in training]
    df = Counter()
    for question in counts:
        df.update(question.keys())
    terms = sorted(term for term, freq in df.items() if freq >= (2 if term.startswith("c:") else 1))
    n = len(training)
    model = {
        "version": 1, "kind": kind, "labels": LABELS.copy(),
        "vocab": {term: i for i, term in enumerate(terms)},
        "idf": [round(1 + math.log((1+n)/(1+df[term])), 10) for term in terms],
        "scope_pattern": SCOPE_PATTERN, "threshold": 0.0,
    }
    inputs = [vector(c, model) for c in counts]
    targets = [LABELS.index(row["intent"]) for row in training]
    width = len(LABELS)
    weights = [[0.0]*width for _ in terms]
    bias = [0.0]*width
    for _ in range(EPOCHS):
        weight_grad = [[0.0]*width for _ in terms]
        bias_grad = [0.0]*width
        for x, target in zip(inputs, targets):
            error = probabilities(x, weights, bias)
            error[target] -= 1.0
            for j, err in enumerate(error):
                bias_grad[j] += err
            for i, value in x.items():
                grad = weight_grad[i]
                for j, err in enumerate(error):
                    grad[j] += value*err
        for i, row in enumerate(weights):
            for j, weight in enumerate(row):
                row[j] -= RATE*(weight_grad[i][j]/n + PENALTY*weight)
        for j in range(width):
            bias[j] -= RATE*bias_grad[j]/n
    model["weights"] = [[round(v, 10) for v in row] for row in weights]
    model["bias"] = [round(v, 10) for v in bias]
    return model


def predict(question, model):
    words = tokens(question)
    result = {"intent": OUT, "score": 0.0, "runnerUp": None, "rejected": True}
    if re.search(model["scope_pattern"], ascii_turkish(" ".join(words))):
        return dict(result, reason="scope")
    x = vector(features(words, model["kind"]), model)
    if not x:
        return dict(result, reason="no_features")
    scores = probabilities(x, model["weights"], model["bias"])
    ranking = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    first, second = ranking[:2]
    result.update(score=scores[first], runnerUp=model["labels"][second])
    if scores[first] < model["threshold"]:
        return dict(result, reason="threshold")
    label = model["labels"][first]
    return dict(result, intent=label, rejected=label == OUT, reason="class")
