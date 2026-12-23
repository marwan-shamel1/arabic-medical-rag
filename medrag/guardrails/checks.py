# -*- coding: utf-8 -*-
"""Guardrails: dose numbers must be in the retrieved text, refusals when nothing is retrieved."""
import re

DISCLAIMER_AR = ("تنبيه: هذه المعلومات من ملخص المنتج الرسمي ولا تغني عن استشارة الطبيب أو الصيدلي. "
                 "لا تبدأ أو توقف دواءً بناءً على هذا الجواب.")
REFUSAL_AR = "لا توجد معلومة موثوقة في المرجع المتاح للإجابة على السؤال."

AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
UNITS = r"(mg|mcg|µg|g|ml|mg/ml|iu|units|tablet|tablets|capsule|capsules|pill|pills|drop|drops|puff|puffs|ملجم|مجم|جم|مل|جرام|ملليجرام|ميكروجرام|حبة|حبات|قرص|اقراص|أقراص|كبسولة|كبسولات|قطرة|بخة|نقطة)"
# a number (with optional decimal) that is followed by a dose unit, or preceded by a dose word
DOSE_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*" + UNITS, re.IGNORECASE)
NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")


def fold(text: str) -> str:
    return (text or "").translate(AR_DIGITS).replace("٫", ".")


UNIT_CANON = {"حبة": "tab", "حبات": "tab", "قرص": "tab", "اقراص": "tab", "أقراص": "tab",
              "كبسولة": "cap", "كبسولات": "cap", "قطرة": "drop", "نقطة": "drop", "بخة": "puff",
              "tablet": "tab", "tablets": "tab", "capsule": "cap", "capsules": "cap", "pill": "tab",
              "pills": "tab", "drop": "drop", "drops": "drop", "puff": "puff", "puffs": "puff",
              "مجم": "mg", "ملجم": "mg", "مليجرام": "mg", "ميكروجرام": "mcg", "جم": "g",
              "جرام": "g", "مل": "ml", "iu": "iu", "units": "iu"}


def _dose_numbers(text: str):
    """Every (number, canonical unit) pair that looks like a dose."""
    t = fold(text)
    out = []
    for m in DOSE_RE.finditer(t):
        unit = m.group(2).lower()
        out.append((m.group(1).replace(",", "."), UNIT_CANON.get(unit, unit)))
    return out


DUAL_RE = re.compile(r"(حبتين|قرصين|كبسولتين|قطرتين|بختين)")


def dose_numbers(text: str):
    return _dose_numbers(text) + [(("2", "tab")) for _ in DUAL_RE.findall(fold(text))]


def numbers_in(text: str):
    return {n.replace(",", ".") for n in NUM_RE.findall(fold(text))}


def check_answer(answer: str, passages) -> dict:
    """Return a verdict for one answer against the passages the model was given.

    invented_doses: dose numbers in the answer that appear nowhere in the retrieved text.
    supported: no invented dose and the answer is not a refusal.
    needs_review: anything a human should look at before this answer is trusted.
    """
    corpus_text = " ".join(p["text"] for p in passages)
    corpus_nums = numbers_in(corpus_text)
    corpus_doses = set(dose_numbers(corpus_text))
    answer_doses = dose_numbers(answer)
    invented = [d for d in answer_doses if d not in corpus_doses]
    unsupported_numbers = sorted(n for n in numbers_in(answer) - corpus_nums if float(n) >= 10)
    refused = answer.strip().startswith(REFUSAL_AR[:25])
    supported = bool(passages) and not invented and not refused
    return {
        "invented_doses": invented,
        "unsupported_numbers": unsupported_numbers,
        "dose_count": len(answer_doses),
        "refused": refused,
        "supported": supported,
        "needs_review": (not supported) or bool(invented) or len(answer_doses) == 0,
        "disclaimer_present": DISCLAIMER_AR[:20] in answer,
    }


def finalize(answer: str, verdict: dict) -> str:
    """Append the fixed disclaimer once, whatever the model produced."""
    out = answer.strip()
    if DISCLAIMER_AR[:20] not in out:
        out = out + "\n\n" + DISCLAIMER_AR
    if verdict.get("needs_review"):
        out = out + "\n[REVIEW: يحتاج مراجعة بشرية]"
    return out
