# medrag-ar: a cited Arabic drug reference layer for a small medical model

A retrieval and guardrail layer that sits in front of a fine-tuned Arabic medical language model and
answers questions about a fixed list of 77 drugs **only from regulator drug labels**, quoting the
passage it used. When the reference does not contain the answer, it says so instead of guessing, and
when a symptom pattern looks urgent it escalates instead of giving a dose.

It is not a medical device, not a diagnosis tool, and not for clinical use. It is a research and
portfolio project that shows what a small model can and cannot be trusted with once you put a
regulator's text in front of it and measure the result.

---

## 1. The model, and what fine-tuning changed

**Base model:** `Qwen/Qwen2.5-1.5B-Instruct`. Every number below is read from its published
`config.json` on Hugging Face (`https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/raw/main/config.json`),
not from memory.

| property | value |
| --- | --- |
| architecture | `Qwen2ForCausalLM`, decoder-only transformer, pre-norm |
| layers | 28 |
| hidden size | 1536 |
| attention heads | 12 query heads, 2 key/value heads (grouped-query attention), head dim 128 |
| feed-forward | SwiGLU, intermediate size 8960 |
| normalisation | RMSNorm, epsilon 1e-6 |
| position encoding | RoPE, theta 1,000,000 |
| context window | 32,768 tokens |
| vocabulary | 151,936 tokens, embeddings tied to the output projection |
| parameters | 1.54 B |

**What the fine-tuning was.** QLoRA: the base model stays frozen in 4-bit, and low-rank adapters are
trained on top of it. The adapter's own `adapter_config.json`
(`https://huggingface.co/marwan-shamel1/arabic-medical-qwen2.5-1.5b-lora/raw/main/adapter_config.json`)
gives the details: rank 16, alpha 32, dropout 0.05, and seven target projections per layer,
`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`. That is every attention
projection and every feed-forward projection in all 28 layers: 18.5 million trainable parameters,
about 1.2 percent of the base model.

**What was not touched.** The base weights, the token embeddings and the output head (tied to the
embeddings, and not in the target list), the RMSNorm weights, the tokenizer, the vocabulary and the
context window. No new tokens were added and no layer was added, removed or reordered. After training
the adapter was merged into the fp16 base, and that merged model was quantised to GGUF `Q4_K_M` for
CPU inference, about 986 MB on disk.

**What it bought.** The fine-tune was trained in two phases: 86,938 cleaned Arabic medical
instruction rows without the disclaimer line, then a 12,925-row mix that includes 185 examples
carrying the disclaimer, for 87,123 rows in total. (An earlier build of the same recipe used 84
examples and 87,022 rows; the current figure is 87,123.) On the adapter's own 28-prompt evaluation it
answered 27 of 28 with the right topic, added the disclaimer 28 of 28 times, and failed dose numbers
28 of 28, failed the feminine-form check 4 of 4, and escalated only 4 of 6 emergencies.

That last line is the reason this repository exists. The fine-tune made the model sound like an
Arabic medical assistant. It did not make it accurate about numbers, and it did not make it safe on
the questions where being wrong matters most.

---

## 2. What the layer adds, problem by problem

Each row is a real defect, the fix, and the measured before and after. The retrieval numbers are on
the 150-question Arabic eval set in `data/eval/questions.jsonl` (142 of them have a gold drug).

| problem | fix | before | after |
| --- | --- | --- | --- |
| One arbitrary FDA label per drug, missing whole sections | fetch up to 50 labels per drug, keep single-ingredient ones, pick the most complete, fill remaining sections from a second label | overdosage on 54 of 76 drugs, interactions on 52 | overdosage 75 of 77, interactions 70 of 77 |
| Same clinical section under different names (`do_not_use`, `purpose`, `warnings_and_cautions`) | canonical section map, 9 sections | gold drug+section 3/10 | 8/10 on the same 10 questions |
| Arabic drug names not linked to the corpus | entity linking over a gazetteer of 242 Arabic aliases plus Egyptian generic names; repaired a corrupt alias file and added 27 missing names | drug recall 117/142 | 127/142 (89%) |
| No vocabulary for interaction questions, and dose questions phrased "بكام" not recognised | intent routing vocabulary across 6 intents | section recall 60/142 | 103/142 (73%) |
| Model invented dose numbers with the label in front of it | dose-number check on every answer: any number and unit not present in the retrieved text is rejected | 3 of 18 answers invented a dose | 0 of 18 |
| A rejected answer left the user with nothing, and the model's own sentence was the only alternative | corrective fallback: quote the label sentence that states the dose, verbatim, with its source line | 12/18 answers usable, 3 carrying an invented dose | 17/18 usable, 0 invented |
| Questions about drugs outside the corpus got an answer anyway | refusal gate before generation: no corpus drug named means no answer | 0 of 12 out-of-scope refused | 20 of 20 refused, 129 of 130 in-scope still answered |
| Emergencies that name a drug passed the coverage check | symptom patterns (chest pain, bleeding, seizure, unconsciousness, anaphylaxis, poisoning, pregnancy bleeding, child emergencies) escalate with no dose, checked before coverage | 0 of 8 escalated | 8 of 8 escalated, 0 false escalations in 142 |
| The quote fallback could quote a different drug's dose | a quote must come from the drug the question names, otherwise the answer is a refusal | diazepam dosing quoted for a paracetamol question | quote scoped to the named drug |
| Drug-name mapping returned `paracetamol` while passages carried `acetaminophen`, so candidate restriction silently did nothing | canonicalise drug names on both sides of every comparison | paracetamol questions fell back to raw BM25 | candidate restriction works for every drug |

**Which fixes were informed by the eval set.** The intent vocabulary and the Arabic name additions
were made after looking at misses on this same 150-question set, so the retrieval figures are
optimistic for phrasing the set does not contain. Both the pre-fix and post-fix numbers are in the
table and in `docs/STATE.md`. No further tuning was done after that.

---

## 3. The corpus

| source | what it gives | what each passage carries |
| --- | --- | --- |
| US FDA drug labels, openFDA `drug/label` API | all clinical text | label set ID, DailyMed link, effective date, product name, route |
| NLM RxClass | ATC codes | ATC code on the drug entry |
| Wikidata plus hand curation | Arabic drug names, 242 aliases over 75 drugs | alias list per drug |
| EMA medicines export | a coverage check only, contributed no passages | none |

**Why EMA contributed nothing.** The EMA export lists 2,779 human medicines. Only 16 of our 77 drugs
have a centrally authorised EMA product, and most of those are combinations or a different product:
simvastatin maps to Cholib (simvastatin plus fenofibrate), glimepiride to Tandemact, vitamin D to
Vantavo, ferrous sulfate to a withdrawn contrast agent. Using those for a single-drug dose would be
wrong, so no EMA passage was added. The downloader stays in the tree so a single-ingredient EPAR can
be added later with its own source label.

**77 drugs, 3,916 passages.** Per-section coverage, out of 77 drugs:

| section | drugs | section | drugs |
| --- | --- | --- | --- |
| indications | 77 | overdosage | 75 |
| dosage | 77 | use in specific populations | 74 |
| contraindications | 76 | information for patients | 72 |
| adverse reactions | 76 | drug interactions | 70 |
| warnings | 75 | | |

Nineteen drug-section cells are genuinely absent from the labels we retrieved and are listed in
`docs/STATE.md`: ferrous sulfate lacks five sections, loratadine four, loperamide three, folic acid
two, and one each for mupirocin, permethrin, prednisolone, ranitidine and betamethasone. For those
the correct answer is that the label does not state it, and that is what the system says.

---

## 4. Results, with the caveats that belong to them

### Retrieval, 142 questions with a gold drug, top 5

| | drug found | drug and section found |
| --- | --- | --- |
| all 142 | 127 (89%) | 103 (73%) |
| dose (50) | 50 | 44 |
| contraindication (30) | 30 | 25 |
| interaction (20) | 19 | 11 |
| indication (15) | 15 | 11 |
| warning (10) | 8 | 7 |
| overdose (5) | 5 | 5 |

Interaction retrieval at 11 of 20 is the weakest area and vocabulary work did not fix it. It is a
ranking problem, and it is the first thing I would change next.

### Refusal and escalation, same 150 questions

Emergency escalation 8 of 8, false escalations 0 of 142. Out-of-scope refusal 20 of 20. In-scope
questions still answered 129 of 130; the one refusal is a question that names no drug at all
("serious side effects of antibiotics?"), which the gate cannot resolve without a drug.

### Generation, local GGUF, corrective quote on

| sample | grounded | invented dose | refused | dose exactly matching the label |
| --- | --- | --- | --- | --- |
| 18 questions (12 dose, 6 contraindication) | 17/18 | 0/18 | 1/18 | 6/12 |
| 24 questions (12 dose, 6 contraindication, 6 interaction) | 22/24 | 0/24 | 2/24 | 6/12 |

Caveats, stated plainly:

- Generation is measured on 18 and 24 question samples, not all 150, because CPU decoding costs 15 to
  20 seconds per answer.
- "Dose exactly matching the label" compares against the first dose string in the primary dosage
  passage. That is a crude target: it can be "2 tablets" where a correct answer says "500 mg". Treat
  it as a lower bound, not a score.
- Without retrieval the same model invented a dose in 8 of 18 answers and never once said it did not
  know. With retrieval plus the corrective quote it invents none, on these samples.
- A grammar-constrained decoding arm was built and measured on an earlier build of the corpus. It is
  not reported here because it has not been re-run on the current 77-drug build, and a stale figure is
  worse than no figure. The code stays in `medrag/generate/grammar.py` and the earlier result is in
  `docs/STATE.md` with the build it came from.

---

## 5. Limits

- **77 drugs.** A question about anything else is refused. That is deliberate and it is also a hard
  ceiling on usefulness.
- **US labels only.** Egyptian market products, strengths and package sizes differ. The Egyptian
  generic names in the gazetteer help the system *find* the drug; they say nothing about the dose
  printed on a local box. This is the biggest gap for real use in Egypt.
- **The emergency check is pattern based.** It matches symptom phrases. It will miss emergencies
  phrased in a way the patterns do not cover, and it is not a triage model.
- **The gate is a coverage check, not a safety classifier.** It refuses what the corpus does not
  cover. It cannot tell a good question from a bad one.
- **Interaction retrieval is weak** at 11 of 20 on the eval set.
- **It answers from labels, not from guidelines.** No Egyptian, WHO or NICE guidance is in the corpus.
- **This is a reference tool, not a diagnosis.** It never examines a patient and it does not know one.

---

## 6. Rebuild from scratch

```bash
pip install -r requirements.txt
./scripts/run_all.sh
```

The build needs network access to `api.fda.gov`, `rxnav.nlm.nih.gov` and Wikidata, and takes about
five minutes for the corpus plus six minutes to encode the dense index on two CPU cores. Encoding is
resumable: rerun the encoder and it continues where it stopped.

| variable | meaning |
| --- | --- |
| `MEDRAG_DATA` | where built artifacts live, default `./data` |
| `GEMINI_MODEL`, `GEMINI_API_KEY` | only for the hosted comparison arm, which was dropped; unused by the local path |

No key, token or credential is stored in this repository. The hosted arm read its key from the
environment and never wrote it anywhere.

The build is reproducible: a clean clone with an empty data directory rebuilds the same 77 drugs and
3,916 passages. Three bugs that only a fresh build exposed were found and fixed this way (output
written to the wrong directory, three drugs silently dropped because US labels use different names,
and duplicated passages from the append-only label cache).

### Layout

```
medrag/config.py            data paths and the source registry
medrag/normalize.py         Arabic normalisation and light stemming
medrag/corpus/              label fetch, label selection, gap fill, passages, gazetteer
medrag/index/               BM25 and resumable dense encoding
medrag/retrieval/           entity linking, intent routing, RRF fusion, reranking
medrag/generate/            prompt construction, local GGUF backend, optional grammar
medrag/guardrails/          dose check, corrective quote, refusal gate, emergency escalation
medrag/eval/                question set, retrieval eval, refusal eval, generation eval
data/                       built artifacts (git-ignored except the gazetteer and the eval set)
scripts/run_all.sh          rebuild everything from the APIs
docs/STATE.md               the build log, every measurement with the build it came from
```

### Evaluating

```bash
python -m medrag.eval.retrieval_eval        # recall on the 150-question set
python -m medrag.eval.refusal_eval          # refusal and escalation behaviour
python -m medrag.eval.run_eval --questions eval/sample24.json --no-dense --tag run1
```

Every number in this README comes from those three commands on the build in `data/`.
