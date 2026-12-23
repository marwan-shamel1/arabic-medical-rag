# -*- coding: utf-8 -*-
from medrag.config import path
"""One retrieval entry per drug: label sections + ATC + Arabic names + source metadata."""
import json, os, time, urllib.parse, urllib.request
from collections import defaultdict

UA = {"User-Agent": "arabic-medical-rag/1.0"}
EXTRA = {"paracetamol": "acetaminophen", "salbutamol": "albuterol",
         "amoxicillin/clavulanate": "amoxicillin and clavulanate potassium",
         "paracetamol/caffeine": "acetaminophen and caffeine"}

rows = [json.loads(l) for l in open(str(path("corpus.jsonl")), encoding="utf-8")]
by_drug = defaultdict(lambda: defaultdict(list))
meta = {}
for r in rows:
    by_drug[r["drug"]][r["section"]].append(r["text"])
    meta[r["drug"]] = {"generic": r["generic_name"], "brand": r["brand_name"],
                       "set_id": r["set_id"], "effective_time": r["effective_time"],
                       "dailymed": r["dailymed"]}

aliases = json.load(open(str(path("aliases.json")), encoding="utf-8")) if os.path.exists(str(path("aliases.json"))) else {}

def atc_for(name):
    url = ("https://rxnav.nlm.nih.gov/REST/rxclass/class/byDrugName.json?drugName="
           + urllib.parse.quote(name) + "&relaSource=ATC")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
            d = json.load(r)
        items = (d.get("rxclassDrugInfoList") or {}).get("rxclassDrugInfo") or []
        codes = sorted({(i["rxclassMinConceptItem"]["classId"], i["rxclassMinConceptItem"]["className"]) for i in items})
        return [c[0] for c in codes[:3]], [c[1] for c in codes[:3]]
    except Exception:
        return [], []

entries = []
for drug, sections in sorted(by_drug.items()):
    m = meta[drug]
    atc_codes, atc_names = atc_for(EXTRA.get(drug, drug))
    ar = aliases.get(EXTRA.get(drug, drug).lower(), [])
    text_parts = []
    for sec, texts in sections.items():
        text_parts.append(f"[{sec}] " + " ".join(texts))
    entries.append({
        "id": drug.replace(" ", "_").replace("/", "-"),
        "name_en": drug,
        "generic_name": m["generic"],
        "brand_name": m["brand"],
        "name_ar": ar,
        "atc_codes": atc_codes,
        "atc_classes": atc_names,
        "sections": {k: " ".join(v) for k, v in sections.items()},
        "text": "\n".join(text_parts),
        "source": "openFDA drug label API",
        "source_url": m["dailymed"],
        "set_id": m["set_id"],
        "version": m["effective_time"],
    })
    time.sleep(0.2)

with open(str(path("entries.jsonl")), "w", encoding="utf-8") as f:
    for e in entries:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
print("entries", len(entries), "with atc", sum(1 for e in entries if e["atc_codes"]),
      "with arabic names", sum(1 for e in entries if e["name_ar"]))
print("avg chars", round(sum(len(e["text"]) for e in entries)/len(entries)))
