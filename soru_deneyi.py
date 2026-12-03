"""Sabit ifade aileleriyle model seçimi, eşleştirilmiş yazım deneyi ve hata dökümü."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import re
import unicodedata

from soru_modeli import LABELS, OUT, SCOPE_PATTERN, THRESHOLDS, ascii_turkish, fit, keyword, predict, tokens

SEED = 20261202
BOOTSTRAPS = 2000


def read_corpus(path):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    ids, expressions, ownership = set(), set(), {}
    parts = {part: [] for part in ("train", "dev", "test")}
    for row in rows:
        key = tuple(tokens(row["question"]))
        if not key or row["id"] in ids or key in expressions:
            raise ValueError("Boş veya yinelenen soru: " + row["id"])
        if row["intent"] not in LABELS or row["split"] not in parts:
            raise ValueError("Bilinmeyen etiket veya bölüm: " + row["id"])
        owner = (row["intent"], row["split"])
        if ownership.setdefault(row["family"], owner) != owner:
            raise ValueError("İfade ailesi etiket veya bölüm sınırını aşıyor: " + row["family"])
        ids.add(row["id"])
        expressions.add(key)
        parts[row["split"]].append(row)
    for part, count in (("train", 24), ("dev", 8), ("test", 12)):
        batch = parts[part]
        if Counter(row["intent"] for row in batch) != {label: count for label in LABELS}:
            raise ValueError(f"{part}: sınıf dağılımı deney protokolüyle uyuşmuyor.")
        if set(Counter(row["family"] for row in batch).values()) != {4}:
            raise ValueError(f"{part}: her ifade ailesinde dört soru bekleniyor.")
    return parts


def noisy_text(question):
    """ASCII klavye yazımı ve bir iç harf değiş tokuşu; aynı sorudan tekrar üretilebilir."""
    text = ascii_turkish(unicodedata.normalize("NFC", question))
    words = sorted(re.finditer(r"[A-Za-z]{4,}", text), key=lambda m: -len(m[0]))
    for match in words:
        word = match[0]
        adjacent = sorted(range(1, len(word)-2), key=lambda i: abs(i + 1 - len(word)/2))
        for index in adjacent:
            if word[index].lower() != word[index+1].lower():
                j = match.start() + index
                return text[:j] + text[j+1] + text[j] + text[j+2:]
    return text


def divide(a, b):
    return a/b if b else 0.0


def measures(gold, guess):
    if len(gold) != len(guess) or not gold:
        raise ValueError("Her soru için bir kestirim gerekli.")
    size = len(LABELS)
    lookup = {label: i for i, label in enumerate(LABELS)}
    matrix = [[0]*size for _ in LABELS]
    for true, predicted in zip(gold, guess):
        matrix[lookup[true]][lookup[predicted]] += 1
    details = {}
    for j, label in enumerate(LABELS):
        tp = matrix[j][j]
        support = sum(matrix[j])
        assigned = sum(row[j] for row in matrix)
        details[label] = dict(support=support, predicted=assigned, correct=tp,
                              precision=divide(tp, assigned), recall=divide(tp, support),
                              f1=divide(2*tp, support+assigned))
    correct = sum(matrix[i][i] for i in range(size))
    outside = details[OUT]
    return dict(n=len(gold), correct=correct, accuracy=correct/len(gold),
                macro_f1=sum(row["f1"] for row in details.values())/size, confusion=matrix,
                per_class=details, rejected=outside["predicted"], correct_rejections=outside["correct"],
                false_accepts=outside["support"]-outside["correct"],
                false_rejects=outside["predicted"]-outside["correct"])


def choose_threshold(raw, dev):
    # Kestirimler eşiği değiştirmek dışında aynı kalır; geliştirme soruları bir kez işlenir.
    gold = [row["intent"] for row in dev]
    trials = []
    for threshold in THRESHOLDS:
        labels = [r["intent"] if r["score"] >= threshold else OUT for r in raw]
        result = measures(gold, labels)
        trials.append(dict(threshold=threshold, macro_f1=result["macro_f1"], false_accepts=result["false_accepts"]))
    best = max(trials, key=lambda r: (r["macro_f1"], -r["false_accepts"], -r["threshold"]))
    return best, trials


def centroid_reader(cache, training):
    """Kodlayıcı sabittir. Her sınıf merkezi yalnız eğitim vektörlerinden oluşur."""
    vectors = cache["vectors"]
    centers = []
    for label in LABELS:
        examples = [vectors[r["question"]] for r in training if r["intent"] == label]
        summed = [sum(values) for values in zip(*examples)]
        norm = math.sqrt(sum(v*v for v in summed))
        centers.append([v/norm for v in summed])

    def classify(question, threshold=0):
        if re.search(SCOPE_PATTERN, ascii_turkish(" ".join(tokens(question)))):
            return {"intent": OUT, "score": 0.0}
        vector = vectors[question]
        logits = [12*sum(a*b for a,b in zip(vector, center)) for center in centers]
        best = max(range(len(LABELS)), key=logits.__getitem__)
        score = 1/sum(math.exp(x-logits[best]) for x in logits)
        return {"intent": LABELS[best] if score >= threshold else OUT, "score": score}
    return classify


def delta_interval(test, word, hybrid):
    indices = {label: defaultdict(list) for label in LABELS}
    for i, row in enumerate(test):
        indices[row["intent"]][row["family"]].append(i)
    rng = random.Random(SEED)
    samples = []
    for _ in range(BOOTSTRAPS):
        selected = []
        for label in LABELS:
            groups = list(indices[label].values())
            for ids in rng.choices(groups, k=len(groups)):
                selected.extend(ids)
        y = [test[i]["intent"] for i in selected]
        w = measures(y, [word[i] for i in selected])["macro_f1"]
        h = measures(y, [hybrid[i] for i in selected])["macro_f1"]
        samples.append(h-w)
    samples.sort()
    def quantile(p):
        at = (len(samples)-1)*p
        lo = int(at)
        return samples[lo] + (at-lo)*(samples[min(lo+1, len(samples)-1)]-samples[lo])
    return dict(low=quantile(0.025), high=quantile(0.975), seed=SEED, draws=BOOTSTRAPS)


def write_json(path, content, *, compact=False):
    options = {"separators": (",", ":")} if compact else {"indent": 2}
    path.write_text(json.dumps(content, ensure_ascii=False, allow_nan=False, **options)+"\n", encoding="utf-8")


def run_experiment(corpus, output, records, checked):
    parts = read_corpus(corpus)
    models, selection = {}, {}
    for kind in ("word", "hybrid"):
        models[kind] = fit(parts["train"], kind)
        best, trials = choose_threshold([predict(r["question"], models[kind]) for r in parts["dev"]], parts["dev"])
        models[kind]["threshold"] = best["threshold"]
        selection[kind] = {**best, "trials": trials, "features": len(models[kind]["vocab"])}
    deployed = max(("word", "hybrid"), key=lambda k: selection[k]["macro_f1"])
    cache = json.loads((corpus.parent/"minilm_vektorleri.json").read_text(encoding="utf-8"))
    if cache["corpus_sha256"] != hashlib.sha256(corpus.read_bytes()).hexdigest():
        raise ValueError("Soru kümesi değişmiş. Önce MiniLM vektörlerini güncelleyin.")
    semantic = centroid_reader(cache, parts["train"])
    best, trials = choose_threshold([semantic(r["question"]) for r in parts["dev"]], parts["dev"])
    selection["minilm"] = {**best, "trials": trials, "features": cache["dimension"]}
    model = models[deployed]
    write_json(output/"soru_modeli.json", model, compact=True)

    test = parts["test"]
    targets = [row["intent"] for row in test]
    methods, predictions, outputs = {}, {}, []
    # Aynı soru bütün yöntemlerde aynı güne gider. Göstergeler sınıflandırıcıya verilmez.
    rng = random.Random(SEED)
    case_indices = rng.sample(range(len(records)), len(test)) if len(records) >= len(test) else rng.choices(range(len(records)), k=len(test))
    classifiers = {"keyword": keyword, "word": lambda q: predict(q, models["word"])["intent"],
                   "hybrid": lambda q: predict(q, models["hybrid"])["intent"],
                   "minilm": lambda q: semantic(q, selection["minilm"]["threshold"])["intent"]}
    for kind, classifier in classifiers.items():
        clean = [classifier(row["question"]) for row in test]
        noisy = [classifier(noisy_text(row["question"])) for row in test]
        report = measures(targets, clean)
        report["noisy_macro_f1"] = measures(targets, noisy)["macro_f1"]
        report["noisy_accuracy"] = measures(targets, noisy)["accuracy"]
        report["dev_macro_f1"] = (measures([r["intent"] for r in parts["dev"]],
                                   [keyword(r["question"]) for r in parts["dev"]])["macro_f1"]
                                   if kind == "keyword" else selection[kind]["macro_f1"])
        grounded_success = supported_correct = 0
        for row, candidate, typo_pred, ix in zip(test, clean, noisy, case_indices):
            record = records[ix]
            accepted = candidate != OUT
            factual = checked[ix][candidate] if accepted else None
            success = candidate == row["intent"] and (not accepted or factual is True)
            grounded_success += int(success)
            supported_correct += int(success and accepted)
            outputs.append(dict(method=kind, id=row["id"], family=row["family"], question=row["question"],
                                gold=row["intent"], predicted=candidate, noisy_question=noisy_text(row["question"]),
                                noisy_predicted=typo_pred, symbol=record["symbol"], date=record["date"],
                                answer=record["answers"].get(candidate), evidence_pass=factual,
                                end_to_end_correct=success))
        report["end_to_end_correct"] = grounded_success
        report["supported_correct"] = supported_correct
        methods[kind] = report
        predictions[kind] = clean

    errors = [r for r in outputs if r["method"] == deployed and r["gold"] != r["predicted"]]
    delta = delta_interval(test, predictions["word"], predictions["hybrid"])
    delta["observed"] = methods["hybrid"]["macro_f1"]-methods["word"]["macro_f1"]
    totals = {label: {"correct": sum(int(v[label]) for v in checked), "total": len(records)}
              for label in LABELS if label != OUT}
    report = dict(labels=LABELS, deployed=deployed, splits={p: len(rows) for p, rows in parts.items()},
                  families={p: len({r["family"] for r in rows}) for p, rows in parts.items()},
                  corpus_sha256=hashlib.sha256(corpus.read_bytes()).hexdigest(), selection=selection,
                  methods=methods, paired_delta=delta, grounding=totals,
                  examples=[{k: r[k] for k in ("question", "gold", "predicted")} for r in errors])
    write_json(output/"soru_metrikleri.json", report)
    with (output/"soru_tahminleri.jsonl").open("w", encoding="utf-8") as stream:
        for row in outputs:
            stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
    return model, report
