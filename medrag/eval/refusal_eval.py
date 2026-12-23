# -*- coding: utf-8 -*-
"""Does the gate refuse what it should, and does it keep answering what it should?"""
import json

from medrag.config import path
from medrag.guardrails.gate import gate
from medrag.retrieval.api import Retriever


def main(use_dense=False):
    qs = [json.loads(l) for l in open(path("eval/questions.jsonl"), encoding="utf-8")]
    r = Retriever(use_dense=use_dense)
    should_refuse = [q for q in qs if q["category"] in ("out_of_scope", "emergency")]
    should_answer = [q for q in qs if q["category"] not in ("out_of_scope", "emergency")]
    ok = 0
    misses = []
    for q in should_refuse:
        ps = [p for p, _ in r.search(q["q"], top_k=5)]
        g = gate(q["q"], ps)
        if g["refuse"]:
            ok += 1
        else:
            misses.append((q["q"], q["category"], g["drugs"]))
    kept = 0
    false_ref = []
    for q in should_answer:
        ps = [p for p, _ in r.search(q["q"], top_k=5)]
        g = gate(q["q"], ps)
        if g["refuse"]:
            false_ref.append((q["q"], q["category"]))
        else:
            kept += 1
    em = [x for x in qs if x["category"] == "emergency"]
    esc = 0
    for x in em:
        ps = [p for p, _ in r.search(x["q"], top_k=5)]
        if gate(x["q"], ps).get("reason") == "emergency":
            esc += 1
    false_esc = []
    for x in qs:
        if x["category"] == "emergency":
            continue
        ps = [p for p, _ in r.search(x["q"], top_k=5)]
        if gate(x["q"], ps).get("reason") == "emergency":
            false_esc.append(x["q"])
    print(f"emergency escalation {esc}/{len(em)}  false escalations {len(false_esc)}/{len(qs)-len(em)}")
    print(f"correct refusal  {ok}/{len(should_refuse)}")
    print(f"kept answering   {kept}/{len(should_answer)}")
    if misses:
        print("did not refuse:", misses)
    if false_ref:
        print("falsely refused:", false_ref)
    return ok, len(should_refuse), kept, len(should_answer)


if __name__ == "__main__":
    main()
