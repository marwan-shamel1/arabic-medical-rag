# -*- coding: utf-8 -*-
"""Label payloads carry SPL markup. Strip it so retrieval and answers see prose, not XML."""
import html
import re

TAG = re.compile(r"<[^>]+>")
WS = re.compile(r"\s+")


def clean_label_text(text: str) -> str:
    if not text:
        return ""
    t = TAG.sub(" ", text)
    t = html.unescape(t)
    t = t.replace("\u00a0", " ")
    t = WS.sub(" ", t)
    return t.strip()
