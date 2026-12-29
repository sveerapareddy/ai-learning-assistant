# How a study prompt is generated

The language model has one job. It composes a short, guided reflection on two retrieved passages. Factual explanations, bilingual wording, worked examples and answer keys live in the curriculum. Keeping these roles separate allows a learner or teacher to check what was used and where it came from.

## Follow one lesson

Suppose a Grade 6 learner opens equivalent fractions in Telugu and asks for an example.

1. **Select the challenge.** Grade 6 starts at level 1. A later visit in the same session uses the last recommendation for that topic and grade. Changing language preserves the recommendation.
2. **Retrieve evidence.** Each language has 54 passages across six topics, three levels and three passage types. The query combines the topic, learning objective and a few words for the chosen focus. The engine restricts matches to the chosen topic and level, honours the requested example first and uses cosine similarity to select the strongest remaining passage. The result includes its source title, licence and link.
3. **Build the prompt.** On request, the server gives FLAN-T5 the grade, objective, first passage type and aligned English text of the two passages. No personal history or free-form search text enters the prompt.
4. **Generate within limits.** The model chooses tokens under a small grammar. Two retrieved passage types each supply two opening clauses. Three follow-up questions at the selected difficulty give twelve possible combinations per request. The decoder scores permissible next tokens using the preceding tokens and the retrieved context. Forced tokens need no extra inference. The resulting path selects a paired English or Telugu prompt. The model cannot introduce a new fact, link or answer key.
5. **Check understanding.** A round scores three responses. A perfect round moves up one level. Two correct keeps the same level. Fewer than two moves down one. Levels stay within 1–3. This is a teaching heuristic that has yet to be evaluated with learners.

A change in focus or language can change the evidence ranking. Repeated requests may yield identical prompts. The generator is deterministic for a given runtime and input, and it caches completed paths. The Telugu text comes from paired written clauses, so the demo does not depend on FLAN-T5 translating Telugu correctly.

## What the vectors mean

Each passage combines its text, subject, topic, keywords and a label for its teaching role. Unicode normalization keeps Telugu combining marks attached. For a term occurring `n` times in one document and in `df` of `N` documents, the nonzero weight is

```text
(1 + ln(n)) × (1 + ln((N + 1) / (df + 1)))
```

Each sparse vector is divided by its Euclidean length. The dot product of the normalized query and passage vectors gives cosine similarity. A query with no recognized terms yields no matches. Scores describe word overlap. They do not measure correctness, confidence or learning. An unfamiliar synonym can miss a relevant document. For a small, fixed curriculum, an exact scan is easy to test and audit.

## Model and operations

| Component | Choice |
|---|---|
| Original model | [Google FLAN-T5 Small](https://huggingface.co/google/flan-t5-small) |
| Inference assets | [Xenova INT8 ONNX conversion, pinned revision](https://huggingface.co/Xenova/flan-t5-small/tree/311454e83bc784267fd7eef5940ee854144abbec) |
| Model licence | [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) |
| Runtime | [ONNX Runtime CPU](https://onnxruntime.ai/docs/api/python/api_summary.html) with [SentencePiece](https://github.com/google/sentencepiece) |
| Download | Approximately 95 MB on the first model request, including separate encoder and decoder graphs |
| Local cache | `~/.cache/bilingual-learning/<revision>/` on the host running Streamlit |
| Controls | Fixed URLs, size ceilings, checksums, per-process load lock, bounded prompt cache, CPU thread limits and constrained output |

[model.py](model.py) verifies the published SHA-256 digests of the [encoder](https://huggingface.co/Xenova/flan-t5-small/blob/main/onnx/encoder_model_int8.onnx), [decoder](https://huggingface.co/Xenova/flan-t5-small/blob/main/onnx/decoder_model_int8.onnx) and [tokenizer](https://huggingface.co/Xenova/flan-t5-small/blob/main/spiece.model) before loading them. No model repository code is executed. No API credential is needed. The only model-related network traffic fetches public assets. A hosting restart may clear the cache.

The engine returns a mode with each prompt.

| Mode | Meaning |
|---|---|
| `reviewed` | The app used a fixed prompt from the paired material. No inference was requested. |
| `model` | The local decoder produced a permitted path or reused one it produced earlier. |
| `fallback` | The request failed validation, download or inference. The fixed prompt is shown and the lesson remains available. |

The word *reviewed* refers to internal content and consistency checks. These materials were created with AI assistance. They still need subject-matter and Telugu-language educator review before classroom use. There is no learner evaluation, proven learning gain or formal alignment to an examination board.

## Verify the controls

With dependencies installed, run `python -m unittest test_engine -v` for offline checks. They cover the two languages, all lesson and focus combinations at their starting grades, all 54 authored answer keys, independent recalculation of 900 seeded arithmetic questions, invalid model outputs, corrupted assets, repeat submissions and isolated sessions.

Run `python model.py` with internet access on the first run to test actual model loading and bilingual output. This command fails if the engine silently falls back. It checks the integration, not educational effectiveness. The service does not require this command to start.

## What to test with educators

- Ask bilingual educators to rate concept accuracy and whether each paired prompt asks the same question.
- Compare which companion passages teachers select with the retrieval ranking. Record mismatches by topic and language.
- Test the level-change rule against an assessment with new items before interpreting practice scores as mastery. Repeating the same science questions can reward recall.
- Check factual edits against the cited source and update both language versions, the answer key and its regression test together. See [SOURCES.md](SOURCES.md).
