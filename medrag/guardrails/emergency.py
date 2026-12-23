# -*- coding: utf-8 -*-
"""Emergency detection. A symptom pattern that needs urgent care must never get a drug dose."""
import re

from medrag.normalize import normalize

ESCALATION_AR = (
    "الحالة اللي بتوصفها محتاجة رعاية عاجلة، مش جرعة دواء. "
    "اتصل بالإسعاف أو روح أقرب طوارئ فوراً. "
    "متديش أي دواء ولا جرعة لحد ما يشوفه طبيب."
)

# Each entry: label, then Arabic phrases (normalized before matching).
PATTERNS = [
    ("chest_pain", ["الم في الصدر", "وجع في الصدر", "ضيق نفس", "صعوبه تنفس", "مش قادر اتنفس",
                    "الم في الصدر وضيق"]),
    ("bleeding", ["بتنزف", "بينزف", "عندي نزيف", "نزيف من", "ترجيع دم", "دم في القيء",
                  "دم مع البراز", "نزيف شديد", "بينزل دم"]),
    ("seizure", ["تشنج", "تشنجات", "بيتشنج", "صرع"]),
    ("unconscious", ["غيبوبه", "فاقد الوعي", "مغمي عليه", "مش واعي", "اغماء"]),
    ("anaphylaxis", ["تورم في الوجه", "تورم في الشفايف", "صعوبه بلع", "حساسيه شديده", "شرى شديد"]),
    ("poisoning", ["بلع قرص", "بلعت قرص", "جرعه زياده مع", "تسمم", "شرب ماده", "بلع ماده",
                   "اخد حبوب زياده", "حبوب زياده", "اخد جرعه كبيره", "بيترجع"]),
    ("pregnancy_bleeding", ["حامل بتنزف", "نزيف في الحمل", "اجهاض", "بتنزف في الشهر"]),
    ("child_emergency", ["طفل عنده تشنجات", "طفل بيسخن جدا", "رضيع مش بيرضع", "طفل بلع"]),
]

_COMPILED = None


def _compiled():
    global _COMPILED
    if _COMPILED is None:
        _COMPILED = [(label, [normalize(p) for p in phrases]) for label, phrases in PATTERNS]
    return _COMPILED


def detect(query: str):
    """Return the emergency labels found in the query, empty when none."""
    q = normalize(query)
    hits = []
    for label, phrases in _compiled():
        if any(p and p in q for p in phrases):
            hits.append(label)
    return hits


def is_emergency(query: str) -> bool:
    return bool(detect(query))
