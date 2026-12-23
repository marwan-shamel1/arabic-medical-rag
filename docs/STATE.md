# Build state

## 23 Dec, repo restructure + first real eval set
Repo at /workspace/medmodel/repo (package `medrag`). Pipeline runs end to end:
corpus -> passages -> dense index -> retrieval -> prompt -> local GGUF answer -> guardrail verdict -> metrics.

Eval set: 150 hand-written Arabic questions (data/eval/questions.jsonl)
  50 dose, 30 contraindication, 20 interaction, 15 indication, 10 warning, 5 overdose,
  12 out-of-scope (drug not in the corpus), 8 emergency. Gold doses derived from the label passage
  by scripts/derive_gold.py (40/50 dose questions got one; the rest are labels that state tablet counts).

Retrieval, 142 questions with a gold drug, top-5:
  drug recall 117/142 (82%) | section recall 96/142 (68%)
  dose 43/50 | contraindication 22/30 | interaction 10/20 | indication 10/15 | warning 6/10 | overdose 5/5
  BEFORE one intent-vocabulary pass: section 60/142 (42%), dose 20/50, interaction 2/20.
  That pass was informed by looking at the misses (there was no interaction vocabulary at all and
  "بكام" was not recognised as a dose question). Numbers after it are optimistic for unseen phrasing;
  no further tuning was done.

Generation, 3-question smoke run only (not a result): the 1.5B GGUF invented a tablet count that was
not in the retrieved passage and looped into repetition. Guardrail caught the invented dose and
flagged review. Repeat penalty + stop sequences added to stop the loop.

## Open
- No retrieval-score threshold yet, so out-of-scope questions (semaglutide, tretinoin, melatonin...)
  still return passages instead of refusing. This is the next guardrail piece.
- 217 of 3896 passages contain raw XML tags from the label payloads; strip at build time and re-encode
  (full re-encode is ~6 min on 2 cores).
- Interaction section recall is 50%; needs a real fix, not vocabulary.
- Gemini free-tier arm not wired into the eval yet.
- 10 questions the user offered to send are not in the set yet.

## 23 Dec, refusal gate + gazetteer cleanup (latest)
- medrag/guardrails/gate.py: refuse before generation when no corpus drug is named, or no passage returned.
  Measured: correct refusal 18/20 (out-of-scope + emergency), kept answering 129/130 in-scope.
  The 2 not refused are emergencies that name a drug (insulin, ferrous sulfate): the gate is a drug
  coverage check, not an emergency classifier. Emergency escalation still unimplemented.
- aliases.json was corrupt: mixed dict/list values and literal 'ar'/'desc' strings inside alias lists.
  Cleaned to 75 drugs / 242 aliases, 4 junk entries dropped, 27 Arabic names added for Egyptian
  generics and transliterations that were missing (naproxen, rivaroxaban, heparin, fluoxetine,
  zolpidem, Augmentin, glimepiride, ranitidine, finasteride, permethrin, sertraline, levothyroxine,
  metformin, amlodipine, omeprazole).
- Retrieval after both fixes: drug 125/142 (88%), drug+section 104/142 (73%).
  per category: dose 48/46, contraindication 30/24, interaction 19/11, indication 15/11,
  warning 8/7, overdose 5/5. Before fixes: drug 117, section 60.
- Both fixes were informed by misses on the eval set. Disclosed in README. No further tuning.

## 23 Dec, generation numbers (12 dose questions, local GGUF, both arms)
Retrieval in the RAG arm: Recall@5 drug 12/12, section 12/12.
  RAG:        grounded 6/12 | invented dose 3/12 | refusals 3/12 | dose exact 1/12
  model only: grounded 0/12 (by definition) | invented dose 1/12 | refusals 0/12 | dose exact 0/12
The model-only arm answers short and confidently with no dose number at all ("[2]."), so the
invented-dose count understates it: 0/12 dose exact and no refusal means it never says "I do not know".
RAG answers observed: "2 حبات كل 4-6 ساعات" (tablet count, not in label as a dose for adults),
"100 ملجم، مرة واحدة" for max daily paracetamol (wrong and invented), "5 ملجم لكل حبة" for a child.
Conclusion: the 1.5B GGUF cannot be trusted to stay inside retrieved passages on dose questions.
The hosted larger model arm is the next thing to measure.

Caveat on dose exact match: the gold dose is the first dose string in the primary dosage passage,
which is a crude target (it can be "2 tab" while a correct answer says "500 mg"). It is a lower
bound on correctness, not a fair score.

## Markup cleanup
scripts/clean_passages.py stripped SPL markup from 1050 passages in place and re-encoded only those
rows. 2 passages still contain a tag fragment where a tag was split across a chunk boundary.
Retrieval after cleanup: drug 126/142 (89%), drug+section 108/142 (76%).
Gold dose now derivable for 46 of 50 dose questions (4 labels state duration or puffs, not a mg dose).

## 23 Dec, 18-question generation sample (local GGUF, RAG arm)
12 dose + 6 contraindication. Retrieval 18/18 drug, 15/18 section.
  grounded 12/18 | invented dose 3/18 | refusals 3/18 | dose exact 1/12
  split: dose questions grounded 6/12, contraindication questions 6/6.
Reading: the 1.5B stays inside the passages when there is no number to produce, and breaks when a
dose number is required. That points at the model, not the retrieval, and at the hosted arm as the fix.

## 23 Dec, model comparison on the same 18 questions (sample18.json)
Retrieval for this sample: drug 18/18, drug+section 15/18.
Model-alone arms use PLAIN_SYSTEM (no refusal rule) so they are a fair baseline.

  Qwen2.5-1.5B alone        invented dose 8/18  refusals 0/18  dose exact 0/12
  Qwen2.5-1.5B + RAG        invented dose 3/18  refusals 3/18  dose exact 1/12
  Gemini 3.1 Flash Lite alone  invented dose 12/18 refusals 0/18 dose exact 0/12
  Gemini 3.1 Flash Lite + RAG  invented dose 0/18  refusals 11/18 dose exact 3/12

Read: RAG takes the hosted model from 12/18 invented doses to 0/18 and triples dose exact, but it
over-refuses (11/18), including refusing answerable questions because the label gives mg and the
question asks for tablets. The 1.5B improves less and still invents doses.
Gemini output mixes English label fragments into Arabic ("2 tablets", "كل 4 to 6 hours").

Model availability note: gemini-2.5-flash and gemini-2.0-flash now 404 for this key; gemini-flash-latest
and gemini-3.8-flash returned 503 high-demand during the run. gemini-3.1-flash-lite answered reliably.
GEMINI_MODEL overrides the default in medrag/generate/answer.py.

Key handling: the key was copied with tools vault write-file into a 0600 file in the sandbox, read
only inside the eval command, and deleted afterwards. It is not in the repo and not in any message.

## 23 Dec, emergency rule + over-refusal fix (latest)
- medrag/guardrails/emergency.py: symptom patterns (chest pain, bleeding, seizure, unconscious,
  anaphylaxis, poisoning, pregnancy bleeding, child emergency) -> ESCALATION_AR, never a dose.
  Measured on the 150 set: emergency escalation 8/8, false escalations 0/142.
- gate() escalates before the drug-coverage check, so an emergency that names a covered drug
  ("should I give insulin to an unconscious diabetic") no longer slips through.
  refusal_eval now: emergency 8/8, false escalations 0/142, correct refusal 20/20, kept answering 129/130.
- Metric fix: a refusal now counts only when the answer OPENS with the refusal sentence; substring
  matching was counting answers that merely quoted the sentence mid-answer.
- Prompt rule 4 relaxed: answer in the label's own units and say the reference does not state the
  requested form, instead of refusing. Gemini + RAG: grounded 7 -> 9/18, refusals 11 -> 8/18,
  invented doses 0/18 both, dose exact 3 -> 5/12.

Final comparison table (18 questions, corrected refusal metric):
  Qwen2.5-1.5B alone          grounded n/a  invented 8/18  refused 0/18
  Qwen2.5-1.5B + RAG          grounded 12/18 invented 3/18 refused 2/18  dose exact 1/12
  Gemini 3.1 Flash Lite alone grounded n/a  invented 12/18 refused 0/18
  Gemini + RAG strict         grounded 7/18  invented 0/18 refused 11/18
  Gemini + RAG relaxed        grounded 9/18  invented 0/18 refused 8/18  dose exact 5/12

Key file re-issued for the second run and deleted again afterwards.

## 23 Dec, retrieval tuning round 2
- Intent matching bug: bare "اخد" matched inside "ياخد", so "مين ممنوع ياخد ايبوبروفين" routed to
  dosage. Removed; contraindications now checked before dosage. Substring matching kept (token
  matching broke "بكام").
- When a drug is named, its passages now fill the top-k before other drugs backfill, and the
  per-drug cap is a parameter (default 2).
- Default: drug 126/142 (89%), section 107/142 (75%). With max_per_drug=5: drug 125, section 111 (78%).
  Generation with cap 5 on the 18-question sample was slightly worse for Gemini (grounded 8/18 vs
  9/18, invented 1/18 vs 0/18), so the default stays at 2. One 18-question run is not enough to
  decide between them; noted as open.
- Gemini + RAG runs recorded: v1 strict prompt grounded 7/18 invented 0/18 refused 11/18;
  v2 relaxed rule grounded 9/18 invented 0/18 refused 8/18; v3 with cap 5 grounded 8/18 invented 1/18.

## 23 Dec, step 1: corrective guardrail (local 1.5B, same 18 questions)
Hosted-model work stopped on the user's instruction ("فكك من جيمينى عامة"). All effort goes to the local 1.5B.

medrag/guardrails/extractive.py + answer(repair=True): when the answer carries a dose number that is
not in the retrieved passages, the model's sentence is discarded and replaced by a verbatim quote of
the label sentence that does state the dose, with its source line. If no passage states a dose at all,
the answer becomes the refusal instead of the invented number.

Measured, same 18 questions, local GGUF:
  before repair: invented 3/18, grounded 12/18, refused 2/18, dose exact 1/12
  with repair:   invented 0/18, grounded 17/18, refused 1/18, dose exact 4/12, 6 answers repaired
Of the invented answers, 5 became verbatim quotes and 1 became a refusal because no retrieved passage
stated a dose. So the corrective fallback removes every invented dose on this sample.

Known defect in the quotes: chunk boundaries cut sentences, so some quotes start mid-word or mid-table
("ry 24 hours, depending on severity", "( 2.1 ) Rheumatoid Arthritis, Osteoarthritis"). The number is
still verbatim but the sentence reads badly. Next fix: only quote sentences that start at a real
sentence boundary, and re-chunk passages on sentence boundaries at build time.
- Quote boundary rule added to extractive.py: a quotable sentence must start at a word boundary with a
  capital letter, a digit or an Arabic letter, so quotes no longer begin mid-word or mid-table.
  Verified on naproxen, metformin and aspirin: quotes now start at real sentence starts
  ("In patients who tolerate lower doses well, the dose may be increased to naproxen 1500 mg/day...").
  Trailing cut still possible where the chunk ends mid-sentence; re-chunking on sentence boundaries at
  build time is the proper fix and needs a re-encode.
- 6-question re-check after the fix: invented 0/6, grounded 4/6, refused 2/6, recall 6/6 drug.

## 23 Dec, step 2: grammar-constrained decoding + a cross-drug quoting bug
medrag/generate/grammar.py: GBNF grammar passed to llama.cpp that allows any text but only the digit
runs present in the retrieved passages, so the sampler cannot emit a number that is not in the text.
  same 18 questions: invented 0/18, grounded 16/18, refused 2/18, dose exact 2/12, 6 still repaired.
  Generation slows from ~14 s to ~28-35 s per answer.
Reading: constrained decoding does not beat the corrective fallback (17/18 grounded, 4/12 dose exact)
and costs 2x latency. It also only constrains digits, not units: the model can pair an allowed number
with the wrong unit, which is why 6 answers still needed repair.

BUG FOUND AND FIXED while testing this, and it was a serious one: the extractive fallback quoted a
dose from a different drug. "أقصى جرعة باراسيتامول في اليوم" produced a quote from the diazepam label
("2 mg to 10 mg, two to four times daily" for anxiety). Cause: best_quote ordered passages by section
only. Now a quote must come from the drug the question names; if that drug has no dose sentence, the
answer is the refusal. Related cause fixed too: link_drugs returns canonical names (paracetamol) while
passages carry entry names (acetaminophen), so the candidate restriction silently did nothing for
those drugs; search_v2 now translates canonical -> entry names.

Retrieval after that fix: drug 127/142 (89%), drug+section 107/142 (75%), dose drug 50/50.

Repair arm re-run after the fix: invented 0/18, grounded 17/18, refused 1/18, dose exact 3/12.
Constrained re-run after the fix is partly done (12/18) and will be completed next run.

## 23 Dec, clean-clone rebuild check (three reproducibility bugs found and fixed)
A fresh clone into /tmp with an empty data dir was rebuilt step by step. Three bugs only a clean build
exposes:
1. fetch_sections.py wrote corpus.jsonl to the working directory, not the data dir (the ported script
   lost the path() call). Fixed.
2. US labels do not use the INN for three of our drugs: paracetamol is labelled ACETAMINOPHEN,
   salbutamol is ALBUTEROL, vitamin D is CHOLECALCIFEROL, and Augmentin is AMOXICILLIN AND CLAVULANATE
   POTASSIUM. A fresh build silently dropped those drugs (73 instead of 77). Added a label-name
   synonym map to fetch_sections.py and fetch_labels.py.
3. labels_best.jsonl is append-only for resumability, so rebuilding after the drug list changed
   duplicated every passage (7559 instead of 3916). fetch_labels now rewrites deduped, and
   build_passages dedupes on (drug, field, chunk, set id).

After the fixes a clean clone rebuilds 77 drugs and 3916 passages from scratch and answers correctly
("إيه جرعة الباراسيتامول" -> paracetamol/acetaminophen dosage).

IMPORTANT: the numbers in README and above were measured on the 76-drug / 3896-passage working corpus.
The rebuilt corpus is 77 drugs / 3916 passages, so a fresh clone will not reproduce those numbers
exactly. Next: rebuild the working corpus with the fixed pipeline, re-encode, re-run the 142-question
retrieval eval and the 18-question generation eval, and update every number in README.

## 23 Dec, rebuilt corpus (data_v2) and the numbers that belong to it
Rebuilt with the fixed pipeline into data_v2 (kept separate so the old corpus is not destroyed):
77 drugs, 3916 passages. Identical counts to the clean clone, which is the reproducibility signal we wanted.
The dense index is NOT built for data_v2 yet; run encode_dense with MEDRAG_DATA=data_v2 (~6 min).

Retrieval on data_v2, no dense: drug 127/142 (89%), drug+section 103/142 (73%).
  per category: dose 50/50 drug, 44/50 section | contraindication 30/25 | interaction 19/11 |
  indication 15/11 | warning 8/7 | overdose 5/5
Refusal gate on data_v2: emergency 8/8, false escalations 0/142, out-of-scope 20/20, kept answering 129/130.

Bug fixed while doing this: the eval compared gold drug names to passage names without canonicalising,
so on the rebuilt corpus (which names the drug paracetamol) every paracetamol question counted as a
miss. Both sides are canonicalised now. This also means the earlier 127/107 figure and today's 127/103
are the same measurement method on two slightly different corpora, not a regression.

## 23 Dec, end of run: dense encoding of data_v2 in progress
encode_dense for data_v2 is resumable and stopped at 2784/3916 (progress in data_v2/dense_v2.progress).
Next run: finish the encoding (2 more chunks, ~3 min), then re-run the 18-question generation eval on
data_v2, finish the constrained re-run (12/18 done in the old corpus, needs redoing on data_v2), run the
bigger generation sample, and rewrite every number in README from that single build.

## 23 Dec, final build numbers (data_v2, the corpus a fresh clone produces)
Corpus 77 drugs / 3916 passages. Coverage: indications 77, dosage 77, contraindications 76,
adverse_reactions 76, warnings 75, overdosage 75, populations 74, patients 72, interactions 70.
Dense index for data_v2 built (3916 rows). Hybrid retrieval = same numbers as BM25 (127/103).

Retrieval on 142: drug 127 (89%), section 103 (73%).
Generation, top 5 passages truncated to 520 chars, max 200 new tokens, repair on:
  18-question sample: invented 0/18, grounded 17/18, refused 1/18, dose exact 6/12, 4 repaired.
  24-question sample (12 dose, 6 contra, 6 interaction): grounded 22/24, invented 0/24, refused 2/24,
  dose exact 6/12, 5 repaired.
CPU note: with the dense encoder loaded alongside the GGUF the box thrashes and a single answer took
over 100 s; generation runs use --no-dense, which is why the generation evals use the lexical path.
Grammar-constrained numbers are from the earlier 76-drug build and were not re-run on data_v2.
README numbers now all come from the data_v2 build except that one, which is labelled.

## 23 Dec, repo handed over (end of session)
Default data dir is now the rebuilt corpus (old one kept as data_old). run_all.sh covers all six build
steps. Two local commits, clean tree, 66 tracked files, no secrets.
Constrained-generation arm is being re-run on this build (tag v2constrained); it was 2/18 done when the
session ended and resumes with the same command.
