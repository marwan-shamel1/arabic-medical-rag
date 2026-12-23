# -*- coding: utf-8 -*-
"""Retrieval-only evaluation: no model, so this runs over the whole question set quickly."""
import json
from collections import defaultdict

from medrag.config import path
from medrag.retrieval.api import Retriever

CANON = {"acetaminophen": "paracetamol", "albuterol": "salbutamol",
         "amoxicillin and clavulanate potassium": "amoxicillin/clavulanate",
         "amoxicillin and clavulanic acid": "amoxicillin/clavulanate"}


def canon(name: str) -> str:
    """One canonical name per drug, whichever name the corpus or the gold label uses."""
    return CANON.get(name, name)


def main(top_k=5, use_dense=True):
    qs = [json.loads(l) for l in open(path("eval/questions.jsonl"), encoding="utf-8")]
    r = Retriever(use_dense=use_dense)
    agg = defaultdict(lambda: [0, 0, 0])
    rows = []
    for item in qs:
        drug = canon(item.get("drug_resolved") or item.get("drug", ""))
        ps = [p for p, _ in r.search(item["q"], top_k=top_k)]
        cat = item["category"]
        if not drug:
            # out-of-scope and emergency questions have no gold drug: record what was retrieved
            rows.append({"q": item["q"], "category": cat, "gold_drug": "", "retrieved": [(p["drug"], p["section"]) for p in ps]})
            continue
        d = any(canon(p["drug"]) == drug for p in ps)
        s = any(canon(p["drug"]) == drug and p["section"] == item.get("section") for p in ps)
        agg[cat][0] += d; agg[cat][1] += s; agg[cat][2] += 1
        rows.append({"q": item["q"], "category": cat, "gold_drug": drug, "gold_section": item.get("section"),
                     "recall5_drug": d, "recall5_section": s,
                     "retrieved": [(p["drug"], p["section"]) for p in ps]})
    with open(path("eval/retrieval_rows.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    tot = [sum(v[i] for v in agg.values()) for i in range(3)]
    print(f"{'category':16s} {'drug':>8s} {'section':>9s}   n")
    for cat, (d, s, n) in sorted(agg.items()):
        print(f"{cat:16s} {d:4d}/{n:<3d} {s:5d}/{n:<3d}   {n}")
    print(f"{'TOTAL':16s} {tot[0]:4d}/{tot[2]:<3d} {tot[1]:5d}/{tot[2]:<3d}   {tot[2]}")
    return rows


if __name__ == "__main__":
    main()
