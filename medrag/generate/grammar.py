# -*- coding: utf-8 -*-
"""Constrained decoding: a GBNF grammar that lets the model write only numbers present in the passages."""
import re

from medrag.guardrails.checks import dose_numbers, fold

NUM = re.compile(r"\d+(?:[.,]\d+)?")


def allowed_numbers(passages) -> list[str]:
    """Every number that appears in the retrieved text, as written there."""
    out = set()
    for p in passages:
        for n in NUM.findall(fold(p["text"])):
            out.add(n.replace(",", ""))
    return sorted(out, key=lambda s: (len(s), s))


def dose_grammar(passages) -> str:
    """Any text is allowed except digit runs; digits may only appear as one of the passage's numbers."""
    nums = allowed_numbers(passages)
    alt = " | ".join(f'"{n}"' for n in nums) if nums else '"0"'
    return (
        "root ::= body\n"
        "body ::= (text | num)+\n"
        "text ::= [^0-9]+\n"
        f"num ::= {alt}\n"
    )


def compile_grammar(passages):
    """A LlamaGrammar the sampler can attach, or None when no numbers were retrieved."""
    nums = allowed_numbers(passages)
    if not nums:
        return None
    from llama_cpp import LlamaGrammar  # imported here so the module stays light to import

    return LlamaGrammar.from_string(dose_grammar(passages), verbose=False)
