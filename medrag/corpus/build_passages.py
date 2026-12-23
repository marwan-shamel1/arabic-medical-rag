# -*- coding: utf-8 -*-
from medrag.config import path
"""Passages from the richest single-ingredient FDA label per drug, with route + product title."""
import json, re
from collections import Counter
SECTION_MAP = {
    "indications_and_usage":"indications_and_usage","purpose":"indications_and_usage",
    "dosage_and_administration":"dosage_and_administration","dosage_and_administration_table":"dosage_and_administration",
    "contraindications":"contraindications","do_not_use":"contraindications",
    "warnings":"warnings","warnings_and_cautions":"warnings","boxed_warning":"warnings",
    "overdosage":"overdosage","drug_interactions":"drug_interactions",
    "pregnancy":"use_in_specific_populations","nursing_mothers":"use_in_specific_populations",
    "pediatric_use":"use_in_specific_populations","geriatric_use":"use_in_specific_populations",
    "use_in_specific_populations":"use_in_specific_populations",
    "adverse_reactions":"adverse_reactions","information_for_patients":"information_for_patients",
}
SIZE=900
aliases=json.load(open(str(path("aliases.json")),encoding="utf-8"))
entries={e["id"]:e for e in (json.loads(l) for l in open(str(path("entries.jsonl")),encoding="utf-8"))}
out=[]
seen_passages=set()  # labels_best.jsonl is append-only; a rebuilt drug must not duplicate passages
for rec in (json.loads(l) for l in open(str(path("labels_best.jsonl")),encoding="utf-8")):
    did=rec["_drug_id"]; e=entries[did]
    of=rec.get("openfda",{})
    route=", ".join(of.get("route",[])) or "unspecified"
    title=" ".join(of.get("brand_name",[]) or [e.get("brand_name","")])[:80]
    ar=e.get("name_ar",[])
    head=f"{e['name_en']} | {e.get('generic_name','')} | {' '.join(ar)} | ATC {' '.join(e.get('atc_codes',[]))} | route {route}"
    for field,text in rec.items():
        if field.startswith("_") or field=="openfda": continue
        canon=SECTION_MAP.get(field)
        if not canon or not isinstance(text,str) and not isinstance(text,list): continue
        if isinstance(text,list): text=" ".join(str(t) for t in text)
        text=re.sub(r"\s+"," ",text).strip()
        for i in range(0,len(text),SIZE):
            chunk=text[i:i+SIZE]
            if len(chunk)<120 and not (i==0 and len(text.strip())>=25): continue
            _key=(did, field, i//SIZE, rec.get("set_id",""))
            if _key in seen_passages: continue
            seen_passages.add(_key)
            out.append({"entry_id":did,"drug":e["name_en"],"section":canon,"field":field,
                "part":i//SIZE,"text":chunk,"indexed":f"{head} | {canon} | {chunk}",
                "route":route,"product":title,
                "source":"FDA label (openFDA / DailyMed)","source_label":f"US FDA label, {route}, effective {rec.get('effective_time','')}",
                "source_url":f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={rec.get('set_id','')}",
                "set_id":rec.get("set_id",""),"version":rec.get("effective_time",""),
                "atc_codes":e.get("atc_codes",[]),"name_ar":ar})
with open(str(path("passages.jsonl")),"w",encoding="utf-8") as f:
    for p in out: f.write(json.dumps(p,ensure_ascii=False)+"\n")
print("passages",len(out),"drugs",len({p['drug'] for p in out}))
print(dict(Counter(p['section'] for p in out).most_common()))

# ---- supplementary labels: fill sections the primary label lacks, each passage keeps its own product/route/date
import os
if os.path.exists(str(path("gaps_filled.jsonl"))):
    sup=[]
    for g in (json.loads(l) for l in open(str(path("gaps_filled.jsonl")),encoding="utf-8")):
        e=entries[g["drug_id"]]; text=g["text"]
        if isinstance(text,list): text=" ".join(str(t) for t in text)
        if not isinstance(text,str): continue
        text=re.sub(r"\s+"," ",text).strip()
        route=g.get("route") or "unspecified"
        head=f"{e['name_en']} | {e.get('generic_name','')} | {' '.join(e.get('name_ar',[]))} | ATC {' '.join(e.get('atc_codes',[]))} | route {route} | product {g.get('product','')}"
        for i in range(0,len(text),SIZE):
            chunk=text[i:i+SIZE]
            if len(chunk)<120 and not (i==0 and len(text.strip())>=25): continue
            sup.append({"entry_id":g["drug_id"],"drug":e["name_en"],"section":g["section"],"field":g["field"],
                "part":i//SIZE,"text":chunk,"indexed":f"{head} | {g['section']} | {chunk}",
                "route":route,"product":g.get("product",""),
                "source":"FDA label (openFDA / DailyMed), supplementary product",
                "source_label":f"US FDA label, {g.get('product','')}, route {route}, effective {g.get('effective_time','')}",
                "source_url":f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={g.get('set_id','')}",
                "set_id":g.get("set_id",""),"version":g.get("effective_time",""),
                "atc_codes":e.get("atc_codes",[]),"name_ar":e.get("name_ar",[]),"supplementary":True})
    out.extend(sup)
    with open(str(path("passages.jsonl")),"w",encoding="utf-8") as f:
        for p in out: f.write(json.dumps(p,ensure_ascii=False)+"\n")
    print("with supplementary:",len(out),dict(Counter(p['section'] for p in out).most_common()))
