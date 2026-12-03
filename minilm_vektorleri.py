"""Sabit MiniLM sürümünü indirerek paketteki vektörleri yeniden üretir (isteğe bağlı)."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import urllib.request
from soru_deneyi import noisy_text

ROOT = Path(__file__).resolve().parent
REPO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REV = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
FILES = {"tokenizer.json": "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8",
         "onnx/model_qint8_arm64.onnx": "783fea82d71a58179b830a4dbd2d58447e640609e98eedf9ffa12622d375a672"}


def get_files(cache):
    cache.mkdir(exist_ok=True, parents=True)
    paths = []
    for name, expected in FILES.items():
        path = cache/Path(name).name
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            data = urllib.request.urlopen(f"https://huggingface.co/{REPO}/resolve/{REV}/{name}", timeout=120).read()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"Dosya özeti uyuşmuyor: {name}")
            path.write_bytes(data)
        paths.append(path)
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    args = parser.parse_args()
    tokenizer_file, model_file = get_files(args.cache)
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    tokenizer = Tokenizer.from_file(str(tokenizer_file))
    tokenizer.enable_truncation(max_length=128)
    tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    session = ort.InferenceSession(str(model_file), sess_options=options, providers=["CPUExecutionProvider"])
    corpus = ROOT/"data/sorular.tsv"
    with corpus.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    texts = [r["question"] for r in rows] + [noisy_text(r["question"]) for r in rows if r["split"] == "test"]
    vectors = {}
    for start in range(0, len(texts), 16):
        batch = texts[start:start+16]
        enc = tokenizer.encode_batch(batch)
        mask = np.array([x.attention_mask for x in enc], dtype=np.int64)
        values = {"input_ids": np.array([x.ids for x in enc], dtype=np.int64),
                  "attention_mask": mask, "token_type_ids": np.zeros_like(mask)}
        hidden = session.run(None,{node.name:values[node.name] for node in session.get_inputs()})[0]
        pooled = (hidden * mask[:,:,None]).sum(axis=1)/mask.sum(axis=1)[:,None]
        pooled /= np.linalg.norm(pooled,axis=1)[:,None]
        for text, vec in zip(batch, pooled):
            vectors[text] = [round(float(v),7) for v in vec]
    output = dict(model=REPO, revision=REV, files=FILES, dimension=384,
                  corpus_sha256=hashlib.sha256(corpus.read_bytes()).hexdigest(), vectors=vectors)
    (ROOT/"data/minilm_vektorleri.json").write_text(json.dumps(output,ensure_ascii=False,separators=(",",":")), encoding="utf-8")
    print("MiniLM kodlaması tamamlandı:", len(vectors))


if __name__ == "__main__":
    main()
