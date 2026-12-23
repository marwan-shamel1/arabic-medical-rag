# -*- coding: utf-8 -*-
"""Corrective fallback: when an answer carries a number the passages do not contain, do not ship it.
Quote the label sentence that does contain the dose, verbatim, and say it is a quote."""
import re

from medrag.guardrails.checks import DISCLAIMER_AR, dose_numbers, fold

QUOTE_HEADER = "الإجابة منقولة حرفياً من المرجع، بدون أي تعديل في الأرقام:"
QUOTE_FOOTER = "الرقم والوحدة منقولان كما هما في الملصق الإنجليزي."

SENT = re.compile(r"(?<=[.!?;])\s+")
SECTION_PRIORITY = ["dosage_and_administration", "overdosage", "use_in_specific_populations",
                    "contraindications", "warnings", "drug_interactions"]


def _sentences(text: str):
    """Sentences with a flag: clean_start is True when the sentence begins at a real boundary."""
    out = []
    for part in SENT.split(text):
        part = part.strip()
        if len(part) < 25 or part[:1] in ")]},;":
            continue
        first = part[:1]
        clean = first.isupper() or first.isdigit() or "\u0600" <= first <= "\u06ff"
        out.append((part, clean))
    return out


def best_quote(question: str, passages, intent: str | None = None, drugs=None):
    """Pick the passage sentence that states a dose.

    A passage about the drug the question names always wins: quoting another drug's dose under this
    question would be worse than refusing.
    """
    from medrag.retrieval.search import _CANON
    drugs = set(drugs or [])
    order = sorted(passages, key=lambda p: (0 if _CANON.get(p.get("drug"), p.get("drug")) in drugs else 1,
                                            0 if (intent and p.get("section") == intent) else 1,
                                            SECTION_PRIORITY.index(p["section"]) if p.get("section") in SECTION_PRIORITY else 9))
    candidates = [p for p in order if not drugs or _CANON.get(p.get("drug"), p.get("drug")) in drugs]
    if not candidates:
        return None
    for p in candidates:  # a clean sentence first
        for s, clean in _sentences(p["text"]):
            if clean and dose_numbers(s):
                return {"sentence": s, "passage": p}
    for p in candidates:  # then any sentence of the same drug, still verbatim
        for s, _ in _sentences(p["text"]):
            if dose_numbers(s):
                return {"sentence": s, "passage": p}
    return None


def extractive_answer(question: str, passages, intent: str | None = None, drugs=None) -> dict | None:
    """A verbatim quoted dose sentence, or None when no passage states one."""
    q = best_quote(question, passages, intent, drugs)
    if not q:
        return None
    p = q["passage"]
    body = (f"{QUOTE_HEADER}\n\n«{q['sentence']}»\n\n"
            f"المصدر: {p.get('drug', '')} - {p.get('section', '')} - {p.get('source_label', '')} "
            f"[{p.get('source_url', '')}]\n{QUOTE_FOOTER}")
    return {"answer": body, "passage": p, "sentence": q["sentence"]}
