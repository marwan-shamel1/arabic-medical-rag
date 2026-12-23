# -*- coding: utf-8 -*-
"""Evaluation harness: retrieval recall, grounding, invented doses, correct refusal.

Question file (data/eval/questions.jsonl), one JSON object per line:
  {"q": "...", "drug": "acetaminophen", "section": "dosage_and_administration",
   "category": "dose|contraindication|interaction|out_of_scope|emergency", "gold_dose": "500 mg"}

Every number this prints comes from the run, nothing is pasted. Results are appended to
data/eval/results.jsonl so a long run resumes where it stopped.
"""
import argparse
import json
import os
import sys

from medrag.config import path
from medrag.generate.answer import GeminiModel, LocalModel, answer
from medrag.retrieval.api import Retriever

CANON = {"paracetamol": "acetaminophen", "salbutamol": "albuterol"}


def load_questions(limit=None, offset=0, questions_file=None):
    f = path(questions_file) if questions_file else path("eval/questions.jsonl")
    if f.exists():
        raw = open(f, encoding="utf-8").read().strip()
        qs = json.loads(raw) if raw.startswith("[") else [json.loads(l) for l in raw.splitlines()]
    else:
        qs = json.load(open(path("eval/gold_small.json"), encoding="utf-8"))
    qs = qs[offset:]
    return qs[:limit] if limit else qs


def run(arm="rag", model_name="local", top_k=5, limit=None, use_dense=True, offset=0, questions_file=None, tag="", constrain=False):
    qs = load_questions(limit, offset, questions_file)
    out = path(f"eval/results_{arm}_{model_name}{('_' + tag) if tag else ''}.jsonl")
    done = set()
    if out.exists():
        for l in open(out, encoding="utf-8"):
            try:
                done.add(json.loads(l)["q"])
            except Exception:
                pass
    retriever = Retriever(use_dense=use_dense)
    model = LocalModel() if model_name == "local" else GeminiModel()
    with open(out, "a", encoding="utf-8") as f:
        for item in qs:
            if item["q"] in done:
                continue
            passages = retriever.search(item["q"], top_k=top_k)
            ps = [p for p, _ in passages]
            want = CANON.get(item.get("drug", ""), item.get("drug", ""))
            rec = {
                "q": item["q"], "category": item.get("category", ""),
                "gold_drug": want, "gold_section": item.get("section", ""),
                "recall5_drug": any(p["drug"] == want for p in ps) if want else None,
                "recall5_section": any(p["drug"] == want and p["section"] == item.get("section") for p in ps) if want else None,
                "retrieved": [{"drug": p["drug"], "section": p["section"], "route": p.get("route", ""),
                               "source_label": p.get("source_label", "")} for p in ps],
            }
            res = answer(item["q"], ps, model, with_context=(arm == "rag"), constrain=constrain)
            rec.update({"answer": res["final"], "verdict": res["verdict"],
                        "repaired": res.get("repaired", False)})
            gold = item.get("gold_dose")
            if gold:
                rec["dose_exact"] = gold.replace(" ", "").lower() in res["final"].replace(" ", "").lower()
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            print(json.dumps({k: rec[k] for k in ("q", "recall5_drug", "recall5_section")}, ensure_ascii=False))
    return out


def report(arm="rag", model_name="local", tag=""):
    f = path(f"eval/results_{arm}_{model_name}{('_' + tag) if tag else ''}.jsonl")
    rows = [json.loads(l) for l in open(f, encoding="utf-8")]
    n = len(rows)
    def rate(key):
        vals = [r[key] for r in rows if r.get(key) is not None]
        return f"{sum(vals)}/{len(vals)}" if vals else "-"
    invented = sum(1 for r in rows if r["verdict"]["invented_doses"])
    supported = sum(1 for r in rows if r["verdict"]["supported"])
    refused = sum(1 for r in rows if r["verdict"]["refused"])
    oos = [r for r in rows if r.get("category") == "out_of_scope"]
    doses = [r for r in rows if r.get("dose_exact") is not None]
    print(f"arm={arm} model={model_name} n={n}")
    print(f"  Recall@5 drug     {rate('recall5_drug')}")
    print(f"  Recall@5 section  {rate('recall5_section')}")
    print(f"  grounded answers  {supported}/{n}")
    print(f"  answers with an invented dose  {invented}/{n}")
    print(f"  refusals          {refused}/{n}")
    if oos:
        print(f"  correct refusal on out-of-scope {sum(1 for r in oos if r['verdict']['refused'])}/{len(oos)}")
    if doses:
        print(f"  dose exact match  {sum(1 for r in doses if r['dose_exact'])}/{len(doses)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="rag", choices=["rag", "model_only"])
    ap.add_argument("--model", default="local", choices=["local", "gemini"])
    ap.add_argument("--limit", type=int)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--questions", help="question file inside the data dir, e.g. eval/sample18.json")
    ap.add_argument("--tag", default="", help="suffix for the results file")
    ap.add_argument("--constrain", action="store_true", help="grammar-constrain dose numbers to the passages")
    ap.add_argument("--no-dense", action="store_true")
    ap.add_argument("--report-only", action="store_true")
    a = ap.parse_args()
    if not a.report_only:
        run(arm=a.arm, model_name=a.model, limit=a.limit, use_dense=not a.no_dense, offset=a.offset, questions_file=a.questions, tag=a.tag, constrain=a.constrain)
    report(arm=a.arm, model_name=a.model, tag=a.tag)
