# -*- coding: utf-8 -*-
from medrag.config import path
"""Resumable: Arabic name aliases via Wikidata search + entity labels, a few drugs per run."""
import json, os, sys, time, urllib.parse, urllib.request

EXTRA = {"paracetamol":"acetaminophen","salbutamol":"albuterol","amoxicillin/clavulanate":"amoxicillin/clavulanic acid","paracetamol/caffeine":"acetaminophen/caffeine"}
drugs = sorted({json.loads(l)["drug"] for l in open(str(path("corpus.jsonl")), encoding="utf-8")})
PATH = str(path("aliases.json"))
state = json.load(open(PATH, encoding="utf-8")) if os.path.exists(PATH) else {}
UA = {"User-Agent": "arabic-medical-rag/1.0 (research)"}
budget = float(sys.argv[1]) if len(sys.argv) > 1 else 100.0
t0 = time.time()

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
        return json.load(r)

for d in drugs:
    if d in state:
        continue
    if time.time() - t0 > budget:
        break
    term = EXTRA.get(d, d)
    try:
        s = get("https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&language=en&type=item&limit=1&search=" + urllib.parse.quote(term))
        hits = s.get("search") or []
        if hits:
            qid = hits[0]["id"]
            e = get(f"https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&props=labels|aliases&languages=ar&ids={qid}")
            ent = e["entities"][qid]
            names = set()
            lab = ent.get("labels", {}).get("ar")
            if lab: names.add(lab["value"])
            for a in ent.get("aliases", {}).get("ar", []) or []:
                names.add(a["value"])
            state[d] = sorted(names)
    except Exception as ex:
        print("err", d, str(ex)[:60])
        time.sleep(2)
        continue
    time.sleep(1.0)

json.dump(state, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("done", len(state), "of", len(drugs), "elapsed", round(time.time()-t0,1))
