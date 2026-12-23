# -*- coding: utf-8 -*-
"""Prompt construction and the two generation backends: local GGUF and Gemini free tier."""
import json
import os
import time
import urllib.request

from medrag.guardrails.checks import DISCLAIMER_AR, REFUSAL_AR, check_answer, finalize
from medrag.guardrails.extractive import extractive_answer

GGUF_REPO = "marwan-shamel1/arabic-medical-qwen2.5-1.5b-gguf"
GGUF_FILE = "med-q4km.gguf"
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")

PLAIN_SYSTEM = (
    "أنت مساعد طبي يجيب بالعربية على أسئلة المرضى عن الأدوية. أجب بإيجاز وبالعربية."
)

SYSTEM = (
    "أنت مساعد صيدلي يجيب بالعربية من مقاطع مرجعية مرقمة فقط.\n"
    "قواعد:\n"
    "1) استخدم فقط المعلومات الموجودة في المقاطع. لا تضف معلومات من معرفتك.\n"
    "2) أي رقم جرعة تكتبه يجب أن يكون موجوداً حرفياً في المقاطع بنفس الوحدة. لو غير موجود، لا تكتبه.\n"
    "3) اذكر رقم المقطع بين قوسين بعد كل معلومة، مثل [1].\n"
    "4) لو المقاطع فيها معلومة عن الموضوع لكن بصيغة مختلفة (مثلاً الجرعة مكتوبة بالمليجرام والسؤال\n"
    "   بيسأل عن عدد الأقراص)، جاوب باللي في المقاطع وقل إن المرجع ما يحددش الصيغة اللي اتسألت.\n"
    "   اكتب " + REFUSAL_AR + " فقط لو المقاطع مالهاش علاقة بالموضوع خالص.\n"
    "5) اذكر المسار (فموي/موضعي/وريدي) لو المقاطع تحدد مساراً، لأن الجرعة تختلف باختلاف المسار."
)


def build_prompt(question: str, passages) -> str:
    """The model sees the question and the retrieved passages, nothing else."""
    blocks = []
    for i, p in enumerate(passages, 1):
        # the prompt is CPU-bound: keep each passage to the part that carries the answer
        blocks.append(f"[{i}] {p['drug']} | {p['section']} | {p.get('source_label', '')}\n{p['text'][:520]}")
    return (SYSTEM + "\n\nالمقاطع:\n" + "\n\n".join(blocks) +
            f"\n\nالسؤال: {question}\nالجواب:")


class LocalModel:
    """Qwen2.5-1.5B Q4_K_M through llama.cpp, CPU only."""

    def __init__(self, n_ctx: int = 2048, n_threads: int | None = None):
        from huggingface_hub import hf_hub_download
        from llama_cpp import Llama

        path = hf_hub_download(GGUF_REPO, GGUF_FILE)
        self.llm = Llama(model_path=path, n_ctx=n_ctx, n_threads=n_threads or os.cpu_count(),
                         verbose=False)

    def __call__(self, prompt: str, max_tokens: int = 200, grammar=None) -> str:
        kwargs = dict(max_tokens=max_tokens, temperature=0.1, top_p=0.9, repeat_penalty=1.18,
                      stop=["\n\n\n", "\nالسؤال:", "\nالمقاطع:"])
        if grammar is not None:
            kwargs["grammar"] = grammar
        out = self.llm(prompt, **kwargs)
        return out["choices"][0]["text"].strip()


class GeminiModel:
    """Gemini free tier. The key is read from the environment and never stored."""

    def __init__(self, model: str = GEMINI_MODEL):
        self.key = os.environ.get("GEMINI_API_KEY")
        if not self.key:
            raise RuntimeError("GEMINI_API_KEY is not set")
        self.model = model

    def __call__(self, prompt: str, max_tokens: int = 800) -> str:
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
               f"{self.model}:generateContent?key={self.key}")
        body = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                           "generationConfig": {"temperature": 0.1, "maxOutputTokens": max_tokens}}).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        last = None
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    d = json.load(r)
                parts = d["candidates"][0]["content"].get("parts") or []
                text = "".join(p.get("text", "") for p in parts).strip()
                if not text:
                    raise RuntimeError("empty response from " + self.model)
                return text
            except Exception as exc:  # 429 and 503 are normal on the free tier
                last = exc
                time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"gemini call failed after retries: {last}")


def answer(question: str, passages, model, with_context: bool = True, repair: bool = True,
           constrain: bool = False) -> dict:
    """One answer plus its guardrail verdict. with_context=False is the model-alone arm.

    repair=True makes the guardrail corrective: an answer that carries a number the passages do not
    contain is replaced by a verbatim quote of the label sentence that does state the dose.
    """
    prompt = build_prompt(question, passages) if with_context else (
        PLAIN_SYSTEM + f"\n\nالسؤال: {question}\nالجواب:")
    grammar = None
    if constrain and with_context:
        from medrag.generate.grammar import compile_grammar
        grammar = compile_grammar(passages)
    text = model(prompt, grammar=grammar) if grammar is not None else model(prompt)
    verdict = check_answer(text, passages if with_context else [])
    repaired = False
    if repair and with_context and verdict["invented_doses"]:
        from medrag.retrieval.search import detect_intent, link_drugs
        ex = extractive_answer(question, passages, detect_intent(question), link_drugs(question))
        if ex:
            text = ex["answer"]
            repaired = True
        else:
            # nothing in the passages states a dose: ship a refusal, never the invented number
            text = REFUSAL_AR
            repaired = True
        verdict = check_answer(text, passages)
        verdict["repaired_from_invented"] = True
    return {"answer": text, "final": finalize(text, verdict), "verdict": verdict,
            "repaired": repaired, "prompt_chars": len(prompt)}
