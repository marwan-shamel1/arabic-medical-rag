# -*- coding: utf-8 -*-
from medrag.config import path
"""Arabic normalization for retrieval: alef/taa-marbuta/yaa folding, tashkeel strip, digit folding, light stem."""
import re
import pyarabic.araby as araby

ARABIC_INDIC = {ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}
EXTENDED_INDIC = {ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")}
TASHKEEL = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")

def fold_digits(text: str) -> str:
    return text.translate(ARABIC_INDIC).translate(EXTENDED_INDIC)

def normalize(text: str) -> str:
    if not text:
        return ""
    t = fold_digits(text)
    t = TASHKEEL.sub("", t)
    t = araby.strip_tatweel(t)
    t = re.sub("[إأآٱ]", "ا", t)
    t = t.replace("ى", "ي").replace("ئ", "ي").replace("ؤ", "و")
    t = t.replace("ة", "ه")
    t = re.sub(r"[^\w\s\u0600-\u06FF/%.+-]", " ", t)
    t = re.sub(r"\s+", " ", t).strip().lower()
    return t

def stem(text: str) -> str:
    """Light stemming: strip common Arabic prefixes/suffixes on normalized text."""
    out = []
    for w in normalize(text).split():
        w = araby.strip_tashkeel(w)
        for pre in ("وال", "بال", "كال", "فال", "لل", "ال"):
            if w.startswith(pre) and len(w) > len(pre) + 2:
                w = w[len(pre):]
                break
        for suf in ("هما", "كما", "تين", "تان", "ات", "ون", "ين", "ها", "هم", "كم", "نا", "ه", "ي"):
            if w.endswith(suf) and len(w) > len(suf) + 3:
                w = w[: -len(suf)]
                break
        out.append(w)
    return " ".join(out)

if __name__ == "__main__":
    for s in ["إيه جرعة الأموكسيسيلين للطفل ٥ سنين؟", "الباراسيتامول كام مرة في اليوم", "ألم في الصدر وضيق نفس"]:
        print(s, "->", stem(s))
