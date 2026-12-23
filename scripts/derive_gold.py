# -*- coding: utf-8 -*-
"""Resolve each question's drug to a corpus entry and derive the gold dose string from the label."""
import json, re
from medrag.config import path
from medrag.normalize import normalize
from medrag.guardrails.checks import dose_numbers

SYN = {"paracetamol": "acetaminophen", "salbutamol": "albuterol",
       "amoxicillin/clavulanate": "amoxicillin and clavulanate potassium",
       "ferrous sulfate": "ferrous sulfate", "vitamin d": "vitamin d",
       "acetaminophen/caffeine": "acetaminophen and caffeine"}
entries = {e["name_en"]: e for e in (json.loads(l) for l in open(path("entries.jsonl"), encoding="utf-8"))}
by_norm = {normalize(k): k for k in entries}
passages = [json.loads(l) for l in open(path("passages.jsonl"), encoding="utf-8")]

def resolve(drug):
    if not drug: return None
    for cand in (SYN.get(drug, drug), drug):
        if cand in entries: return cand
        n = normalize(cand)
        if n in by_norm: return by_norm[n]
        for k in by_norm:
            if n and (n in k or k in n) and len(n) > 3: return by_norm[k]
    return None

qs = [json.loads(l) for l in open(path("eval/questions.jsonl"), encoding="utf-8")]
unresolved, no_dose = [], []
for item in qs:
    ent = resolve(item["drug"])
    item["drug_resolved"] = ent or ""
    if item["drug"] and not ent:
        unresolved.append(item["drug"])
    if item["category"] == "dose" and ent:
        cands = [p for p in passages if p["drug"] == ent and p["section"] == "dosage_and_administration"]
        cands.sort(key=lambda p: (p.get("supplementary", False), p["part"]))
        gold = None
        for p in cands:
            ds = dose_numbers(p["text"])
            if ds:
                gold = f"{ds[0][0]} {ds[0][1]}"
                break
        item["gold_dose"] = gold
        item["gold_dose_source"] = cands[0].get("source_label", "") if cands else ""
        if not gold:
            no_dose.append(item["q"])
with open(path("eval/questions.jsonl"), "w", encoding="utf-8") as f:
    for item in qs:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")
print("questions", len(qs))
print("unresolved drugs", len(unresolved), sorted(set(unresolved)))
print("dose questions without a derivable gold dose", len(no_dose), no_dose[:5])
print("with gold dose", sum(1 for q in qs if q.get("gold_dose")))
