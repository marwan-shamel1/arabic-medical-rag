# -*- coding: utf-8 -*-
from medrag.config import path
"""For each (drug, canonical section) the primary label lacks, find another FDA label that has it."""
import json,urllib.request,urllib.parse,time,os
CANON={'purpose':'indications_and_usage','indications_and_usage':'indications_and_usage',
'do_not_use':'contraindications','contraindications':'contraindications',
'warnings_and_cautions':'warnings','boxed_warning':'warnings','warnings':'warnings',
'dosage_and_administration':'dosage_and_administration','overdosage':'overdosage',
'drug_interactions':'drug_interactions','adverse_reactions':'adverse_reactions',
'use_in_specific_populations':'use_in_specific_populations',
'information_for_patients':'information_for_patients'}
FIELDS={'indications_and_usage':['indications_and_usage','purpose'],
 'dosage_and_administration':['dosage_and_administration'],
 'contraindications':['contraindications','do_not_use'],
 'warnings':['warnings','warnings_and_cautions','boxed_warning'],
 'overdosage':['overdosage'],'drug_interactions':['drug_interactions'],
 'adverse_reactions':['adverse_reactions'],
 'use_in_specific_populations':['use_in_specific_populations','pregnancy','pediatric_use','geriatric_use'],
 'information_for_patients':['information_for_patients']}
SYN={'vitamin_d':['cholecalciferol','ergocalciferol'],'ferrous_sulfate':['ferrous sulfate'],
 'amoxicillin_and_clavulanate_potassium':['amoxicillin','clavulanate'],
 'zinc_sulfate':['zinc sulfate','zinc'],'calcium_carbonate':['calcium carbonate'],
 'heparin':['heparin sodium'],'insulin_glargine':['insulin glargine']}
def api(search,limit=10):
    u=f'https://api.fda.gov/drug/label.json?search={urllib.parse.quote(search)}&limit={limit}'
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'r/1.0'}),timeout=30).read()).get('results',[])
    except Exception as e:
        return [] if '404' in str(e) else []
best={}
for l in open(str(path('labels_best.jsonl'))):
    r=json.loads(l); best[r['_drug_id']]=r
entries={e['id']:e for e in (json.loads(l) for l in open(str(path('entries.jsonl'))))}
out=[]
t0=time.time()
for did,rec in best.items():
    have={CANON[k] for k in rec if k in CANON and rec[k]}
    for sec,fields in FIELDS.items():
        if sec in have: continue
        if time.time()-t0>80: print('BUDGET'); break
        names=[entries[did]['generic_name']]+SYN.get(did,[])
        got=None
        for nm in names:
            for f in fields:
                res=api(f'openfda.generic_name:"{nm.upper()}" AND _exists_:{f}',10)
                if not res: continue
                res.sort(key=lambda r: len(r.get('openfda',{}).get('substance_name',[]) or ['x']))
                got=(res[0],f); break
            if got: break
        if got:
            lab,f=got
            out.append({'drug_id':did,'drug':entries[did]['name_en'],'section':sec,'field':f,
                'text':lab.get(f),'set_id':lab.get('set_id',''),
                'product':(lab.get('openfda',{}).get('brand_name') or [''])[0],
                'route':', '.join(lab.get('openfda',{}).get('route',[])),
                'substances':lab.get('openfda',{}).get('substance_name',[]),
                'effective_time':lab.get('effective_time','')})
with open(str(path('gaps_filled.jsonl')),'w') as f:
    for o in out: f.write(json.dumps(o,ensure_ascii=False)+'\n')
print('filled',len(out))
from collections import Counter
print(Counter(o['section'] for o in out))
print('still missing:',[ (d,s) for d,r in best.items() for s in FIELDS if s not in {CANON[k] for k in r if k in CANON and r[k]} and not any(o['drug_id']==d and o['section']==s for o in out)])
