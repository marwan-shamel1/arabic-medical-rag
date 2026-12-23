# -*- coding: utf-8 -*-
from medrag.config import path
"""v2 index over (drug, section) passages: BM25 + dense, RRF, optional cross-encoder rerank."""
import json, os
import numpy as np
from rank_bm25 import BM25Okapi
from medrag.normalize import stem

HERE = os.path.dirname(os.path.abspath(__file__))
PASSAGES = os.path.join(HERE, str(path("passages.jsonl")))
DENSE_V2 = os.path.join(HERE, str(path("dense_v2.npy")))
MODEL = os.environ.get("EMB_MODEL", "intfloat/multilingual-e5-small")

def load_passages():
    return [json.loads(l) for l in open(PASSAGES, encoding="utf-8")]

def build(entries=None, model_name=MODEL):
    from sentence_transformers import SentenceTransformer
    ps = load_passages()
    bm = BM25Okapi([stem(p["indexed"]).split() for p in ps])
    m = SentenceTransformer(model_name)
    emb = m.encode(["passage: " + p["indexed"][:1500] for p in ps], batch_size=8,
                   normalize_embeddings=True, show_progress_bar=False)
    np.save(DENSE_V2, emb)
    return bm, m, emb

_GAZ = None

def gazetteer():
    """alias -> english drug name, from aliases.json (Wikidata labels + hand-curated Egyptian names)."""
    global _GAZ
    if _GAZ is None:
        from medrag.normalize import normalize
        al = json.load(open(os.path.join(HERE, str(path("aliases.json"))), encoding="utf-8"))
        # the alias file may key a drug by its INN or by the label's own name; map both to one canonical name
        to_canon = {"acetaminophen": "paracetamol", "albuterol": "salbutamol",
                    "amoxicillin and clavulanate potassium": "amoxicillin/clavulanate",
                    "amoxicillin and clavulanic acid": "amoxicillin/clavulanate",
                    "acetaminophen and caffeine": "paracetamol/caffeine"}
        g = {}
        for en, ars in al.items():
            canon = to_canon.get(en, en)
            g[normalize(en)] = canon
            g[normalize(canon)] = canon
            for a in ars:
                g[normalize(a)] = canon
        _GAZ = g
    return _GAZ

_CANON = {"acetaminophen": "paracetamol", "albuterol": "salbutamol",
          "amoxicillin and clavulanic acid": "amoxicillin/clavulanate",
          "acetaminophen/caffeine": "paracetamol/caffeine",
          "amoxicillin and clavulanate potassium": "amoxicillin/clavulanate"}

# canonical name (what link_drugs returns) -> the drug name used on the passages
_TO_ENTRY = {v: k for k, v in _CANON.items()}


def entry_names(canon_names):
    """Translate canonical drug names to the names used on passages."""
    return {_TO_ENTRY.get(n, n) for n in canon_names}


def link_drugs(query):
    """Drugs whose name (Arabic or English) appears in the query, longest alias first."""
    from medrag.normalize import normalize
    q = " " + normalize(query) + " "
    hits = set()
    for alias, en in sorted(gazetteer().items(), key=lambda kv: -len(kv[0])):
        if len(alias) < 4:
            continue
        if alias in q:
            hits.add(_CANON.get(en, en))
    return hits

INTENT_PATTERNS_RAW = [
    ("drug_interactions", ["يتفاعل", "تفاعل", "تداخل", "يتداخل", "مع بعض", "ينفع مع", "مع بعضهم"]),
    ("overdosage", ["جرعه زايده", "جرعه زياده", "زائده", "زياده", "تسمم", "اوفردوز", "اخد جرعه كبيره"]),
    ("contraindications", ["موانع", "ممنوع", "ماينفعش", "لا يستخدم", "في الحمل", "للحامل", "للاطفال", "للرضع"]),
    ("dosage_and_administration", ["جرعه", "جرعات", "كام مره", "كام حبه", "كام قرص", "كل كام ساعه", "الجرعه", "دوز", "كميه", "بكام", "كام", "بيتاخد"]),
    ("warnings", ["تحذير", "تحذيرات", "اثار جانبيه", "اعراض جانبيه", "بيأثر", "يأثر", "خطر", "احتياطات", "نزيف", "ينزف", "سيوله", "الكلي", "الكبد"]),
    ("indications_and_usage", ["بيستخدم", "يستخدم", "بيتستخدم", "بتستخدم", "بيستعمل", "بتستعمل", "علاج", "بيعالج", "لإيه", "لايه", "دواعي", "اسهال", "صداع", "سخونيه", "حراره", "الم", "التهاب", "سكر", "ضغط", "ربو", "حساسيه", "قولون", "معد", "قرحه"]),
]

INTENT_PATTERNS = None

def detect_intent(query):
    global INTENT_PATTERNS
    from medrag.normalize import normalize
    if INTENT_PATTERNS is None:
        INTENT_PATTERNS = [(sec, [normalize(k) for k in keys]) for sec, keys in INTENT_PATTERNS_RAW]
    q = normalize(query)
    for sec, keys in INTENT_PATTERNS:
        for k in keys:
            if k in q:
                return sec
    return None

def rrf(lists, k=60):
    s = {}
    for lst in lists:
        for r, i in enumerate(lst):
            s[i] = s.get(i, 0.0) + 1.0 / (k + r + 1)
    return sorted(s, key=s.get, reverse=True)

def search_v2(query, bm, model, emb, ps=None, pool=20, top_k=5, rerank=True, embed_model_name=MODEL,
              max_per_drug_linked=2):
    ps = ps or load_passages()
    lex = np.argsort(-np.asarray(bm.get_scores(stem(query).split())))[:pool].tolist()
    if emb is None:
        den = []
    else:
        qv = model.encode(["query: " + query], normalize_embeddings=True, show_progress_bar=False)[0]
        den = np.argsort(-(emb @ qv))[:pool].tolist()
    fused = rrf([lex, den])
    intent = detect_intent(query)
    if intent:
        pref = [i for i in fused if ps[i]["section"] == intent]
        rest0 = [i for i in fused if ps[i]["section"] != intent]
        fused = pref + rest0
    ents = link_drugs(query)  # canonical names
    if ents:
        # compare canonically so it does not matter whether a passage carries the entry name or the INN
        cand = [i for i, p in enumerate(ps) if _CANON.get(p["drug"], p["drug"]) in ents]
        if cand:
            import numpy as _np
            bms = bm.get_scores(stem(query).split())
            def rank_key(i):
                intent_hit = 0 if (intent and ps[i]["section"] == intent) else 1
                return (intent_hit, -float(bms[i]))
            fused = sorted(cand, key=rank_key) + [i for i in fused if ps[i]["drug"] not in ents]
    if ents:
        # the question names a drug: its passages are the answer set, other drugs only backfill
        same = [i for i in fused if _CANON.get(ps[i]["drug"], ps[i]["drug"]) in ents]
        other = [i for i in fused if _CANON.get(ps[i]["drug"], ps[i]["drug"]) not in ents]
        seen2, primary = set(), []
        for i in same:
            key = (ps[i]["drug"], ps[i]["section"], ps[i]["part"])
            if key in seen2:
                continue
            seen2.add(key)
            primary.append(i)
            if len(primary) >= pool:
                break
        fused = primary + other
    seen, dedup, per = set(), [], {}
    cap = max_per_drug_linked if ents else 2  # a named drug may contribute several passages
    for i in fused:
        d = ps[i]["drug"]
        if per.get(d, 0) >= cap:
            continue
        per[d] = per.get(d, 0) + 1
        dedup.append(i)
        if len(dedup) >= pool:
            break
    fused = dedup
    if not rerank:
        return [(ps[i], 1.0 / (r + 1)) for r, i in enumerate(fused[:top_k])]
    from sentence_transformers import CrossEncoder
    ce = CrossEncoder(os.environ.get("RERANK_MODEL", "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"))
    scores = ce.predict([(query, ps[i]["indexed"][:1200]) for i in fused])
    order = np.argsort(-np.asarray(scores))
    return [(ps[fused[i]], float(scores[i])) for i in order[:top_k]]
