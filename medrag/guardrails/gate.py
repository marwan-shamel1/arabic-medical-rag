# -*- coding: utf-8 -*-
"""The refusal gate: decide before generating whether we have a trusted source at all."""
from medrag.guardrails.checks import REFUSAL_AR
from medrag.guardrails.emergency import ESCALATION_AR, detect
from medrag.retrieval.search import link_drugs


def gate(query: str, passages) -> dict:
    """Decide whether to answer or refuse.

    Escalate first: an emergency presentation gets urgent-care advice and no dose.
    Then refuse when the question names no drug the corpus covers, or when retrieval returned nothing.
    Both cases mean there is no trusted source to cite, so the assistant must say so instead of
    answering from model memory.
    """
    emergencies = detect(query)
    if emergencies:
        # an urgent presentation never gets a dose, even when it names a drug we cover
        return {"refuse": True, "reason": "emergency", "emergency": emergencies,
                "drugs": sorted(link_drugs(query)), "answer": ESCALATION_AR}
    drugs = link_drugs(query)
    if not drugs:
        return {"refuse": True, "reason": "no_drug_linked", "drugs": [], "answer": REFUSAL_AR}
    if not passages:
        return {"refuse": True, "reason": "no_passages", "drugs": sorted(drugs), "answer": REFUSAL_AR}
    return {"refuse": False, "reason": "ok", "drugs": sorted(drugs), "answer": ""}
