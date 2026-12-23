# -*- coding: utf-8 -*-
from medrag.config import path
"""Build a small, citable drug reference corpus: openFDA label sections + Arabic names from Wikidata."""
import json, os, re, time, urllib.parse, urllib.request

DRUGS = [
    "paracetamol","ibuprofen","aspirin","diclofenac","naproxen","metformin","glimepiride","insulin glargine",
    "amlodipine","losartan","enalapril","atenolol","hydrochlorothiazide","furosemide","atorvastatin","simvastatin",
    "amoxicillin","azithromycin","ciprofloxacin","doxycycline","cefixime","metronidazole","fluconazole",
    "omeprazole","esomeprazole","ranitidine","ondansetron","metoclopramide","loperamide","lactulose",
    "salbutamol","budesonide","montelukast","cetirizine","loratadine","prednisolone","levothyroxine",
    "warfarin","clopidogrel","rivaroxaban","heparin","gabapentin","pregabalin","amitriptyline","sertraline",
    "fluoxetine","diazepam","alprazolam","zolpidem","tramadol","codeine","morphine","paracetamol/caffeine",
    "ferrous sulfate","folic acid","vitamin d","calcium carbonate","zinc sulfate","oral rehydration salts",
    "amoxicillin/clavulanate","ceftriaxone","vancomycin","acyclovir","oseltamivir","hydroxychloroquine",
    "methotrexate","allopurinol","colchicine","tamsulosin","finasteride","sildenafil","levonorgestrel",
    "medroxyprogesterone","clotrimazole","betamethasone","hydrocortisone","mupirocin","permethrin",
]
SECTIONS = ["indications_and_usage", "dosage_and_administration", "warnings", "contraindications", "overdosage"]
OUT = str(path("corpus.jsonl"))

LABEL_SYNONYMS = {
    "paracetamol": "acetaminophen",
    "salbutamol": "albuterol",
    "amoxicillin/clavulanate": "amoxicillin and clavulanate potassium",
    "vitamin d": "cholecalciferol",
    "paracetamol/caffeine": "acetaminophen and caffeine",
}


def label_name(drug):
    """US labels do not always use the INN; query with the name the label actually carries."""
    return LABEL_SYNONYMS.get(drug.strip().lower(), drug)


def fda(drug):
    q = urllib.parse.quote(f'openfda.generic_name:"{label_name(drug).upper()}"')
    url = f"https://api.fda.gov/drug/label.json?search={q}&limit=1"
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r)["results"][0]
    except Exception:
        return None

def chunks(text, size=700):
    text = re.sub(r"\s+", " ", text).strip()
    out, i = [], 0
    while i < len(text):
        out.append(text[i:i+size])
        i += size
    return out

rows = []
for drug in DRUGS:
    r = fda(drug)
    if not r:
        print("miss", drug); continue
    set_id = r.get("set_id") or ""
    effective = r.get("effective_time") or ""
    brand = (r.get("openfda", {}).get("brand_name") or [""])[0]
    generic = (r.get("openfda", {}).get("generic_name") or [drug])[0]
    for sec in SECTIONS:
        for txt in r.get(sec) or []:
            for j, ch in enumerate(chunks(txt)):
                rows.append({
                    "drug": drug, "generic_name": generic, "brand_name": brand,
                    "section": sec, "chunk": j, "text": ch,
                    "source": f"https://api.fda.gov/drug/label.json?search=set_id:{set_id}",
                    "dailymed": f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={set_id}",
                    "set_id": set_id, "effective_time": effective,
                })
    time.sleep(0.15)

with open(OUT, "w", encoding="utf-8") as f:
    for row in rows:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print("rows", len(rows), "drugs", len({r['drug'] for r in rows}))
