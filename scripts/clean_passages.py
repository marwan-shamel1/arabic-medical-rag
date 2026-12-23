# -*- coding: utf-8 -*-
"""One-off: strip markup from the built passages in place and re-encode only the rows that changed."""
import json
import numpy as np

from medrag.config import path
from medrag.corpus.clean import clean_label_text

ps = [json.loads(l) for l in open(path("passages.jsonl"), encoding="utf-8")]
changed = []
for i, p in enumerate(ps):
    old = p["text"]
    new = clean_label_text(old)
    if new != old:
        p["text"] = new
        p["indexed"] = p["indexed"].replace(old, new)
        changed.append(i)
print("changed", len(changed), "of", len(ps))
with open(path("passages.jsonl"), "w", encoding="utf-8") as f:
    for p in ps:
        f.write(json.dumps(p, ensure_ascii=False) + "\n")

if changed:
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer("intfloat/multilingual-e5-small", device="cpu")
    m.max_seq_length = 256
    emb = np.load(path("dense_v2.npy"))
    for k in range(0, len(changed), 64):
        idx = changed[k:k + 64]
        v = m.encode(["passage: " + ps[i]["indexed"][:1200] for i in idx],
                     batch_size=32, normalize_embeddings=True, show_progress_bar=False)
        emb[idx] = v
    np.save(path("dense_v2.npy"), emb)
    print("re-encoded", len(changed), "rows")
