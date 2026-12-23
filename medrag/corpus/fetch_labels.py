# -*- coding: utf-8 -*-
from medrag.config import path
import json,urllib.request,urllib.parse,time,os,sys
CANON={'purpose':'indications_and_usage','indications_and_usage':'indications_and_usage',
'do_not_use':'contraindications','contraindications':'contraindications',
'warnings_and_cautions':'warnings','boxed_warning':'warnings','warnings':'warnings',
'dosage_and_administration':'dosage_and_administration','overdosage':'overdosage',
'drug_interactions':'drug_interactions','adverse_reactions':'adverse_reactions',
'use_in_specific_populations':'use_in_specific_populations',
'information_for_patients':'information_for_patients'}
OUT=str(path('labels_best.jsonl'))
done=set()
if os.path.exists(OUT):
    for l in open(OUT):
        try: done.add(json.loads(l)['id'])
        except: pass
LABEL_SYNONYMS = {
    "paracetamol": "acetaminophen",
    "salbutamol": "albuterol",
    "amoxicillin/clavulanate": "amoxicillin and clavulanate potassium",
    "amoxicillin and clavulanic acid": "amoxicillin and clavulanate potassium",
    "vitamin d": "cholecalciferol",
    "oral rehydration salts": "oral rehydration salts",
    "paracetamol/caffeine": "acetaminophen and caffeine",
}


def label_name(drug):
    """US labels do not always use the INN; query with the name the label actually carries."""
    return LABEL_SYNONYMS.get(drug.strip().lower(), drug)


def get(u):
    r=urllib.request.Request(u,headers={'User-Agent':'research/1.0'})
    return json.loads(urllib.request.urlopen(r,timeout=40).read())
def single_ingredient(res,drug):
    of=res.get('openfda',{})
    gnames=[g.upper() for g in of.get('generic_name',[])]
    if not gnames: return True  # no openfda block: keep, flagged later
    d=drug.upper()
    for g in gnames:
        if g==d: return True
        if g.startswith(d) and (' AND ' not in g) and len(g)<=len(d)+12: return True
    return False
entries=[json.loads(l) for l in open(str(path('entries.jsonl')))]
t0=time.time()
f=open(OUT,'a')
for e in entries:
    if e['id'] in done: continue
    if time.time()-t0>85:
        print('TIME BUDGET HIT, resume later'); break
    drug=e['generic_name'] or e['name_en']
    q=f'openfda.generic_name:"{drug.upper()}"'
    try:
        d=get('https://api.fda.gov/drug/label.json?search='+urllib.parse.quote(q)+'&limit=50')
    except Exception as ex:
        print('ERR',e['id'],ex); continue
    best=None;bestscore=-1
    for res in d.get('results',[]):
        if not single_ingredient(res,drug): continue
        secs={CANON[k] for k in res if k in CANON and res[k]}
        sc=len(secs)
        et=res.get('effective_time','')
        if sc>bestscore or (sc==bestscore and et>best.get('effective_time','')):
            bestscore=sc;best=res
    if best is None:
        print('NOLABEL',e['id']); continue
    best['_drug_id']=e['id']
    f.write(json.dumps(best,ensure_ascii=False)+'\n')
    print(e['id'],bestscore,best.get('openfda',{}).get('route'))
f.close()
# rewrite deduped: the file is append-only across runs, so a changed drug list can repeat a drug
seen = {}
for line in open(OUT, encoding="utf-8"):
    r = json.loads(line)
    seen[r["_drug_id"]] = r
with open(OUT, "w", encoding="utf-8") as fh:
    for k in sorted(seen):
        fh.write(json.dumps(seen[k], ensure_ascii=False) + "\n")
print('have', len(seen), 'of', len(entries))
