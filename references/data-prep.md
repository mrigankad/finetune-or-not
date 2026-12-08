# Data preparation for fine-tuning

Use this file once the decision ladder points to fine-tuning. The goal is a training file and a test file that measure the same thing, with no leakage between them and no duplicates inflating the count.

## 1. Format

Chat format, one example per line in JSON Lines:

```json
{"messages":[{"role":"system","content":"You are a support assistant. Answer in two sentences."},{"role":"user","content":"Where is order 10008?"},{"role":"assistant","content":"Order 10008 is at the regional hub. I have asked the carrier for an update."}]}
```

Rules:
- Every line is one JSON object with a `messages` list.
- Roles are `system`, `user` and `assistant`. Use `system` only if the production prompt has one; train with the same system prompt you will serve.
- The last message is always `assistant`. That is the turn the model learns to produce.
- Content is text. For tool use, follow the provider's tool-call format exactly and keep the tool result turns in place.
- Keep the system prompt identical across examples unless the product really varies it. Varied system prompts make the model's behaviour harder to predict.

## 2. Sources and consent

- Write down where each example came from: a log export, a human writer, a synthetic generator, a public dataset. Each source has its own licence and privacy rules.
- Remove personal data before training. Redact names, contact details, account numbers and anything an employee or customer would not expect to see in a model's output.
- Synthetic examples help with coverage, but they carry the style of the generator. Label them, measure them separately, and do not let them dominate the set.
- Do not train on the eval set. The eval is the measuring stick; training on it hides the regression.

## 3. Cleaning

| Step | What to do | Check |
|---|---|---|
| Normalise text | Trim whitespace, fix broken encodings, remove HTML tags that were not meant to be output | Diff a random 20 items before and after |
| Remove empties | Drop examples with empty user or assistant content | Count the removed; a large count means a bug in extraction |
| Fix answers | Drop or rewrite answers that are wrong, rude or off-format. A human reviews a random 10 percent. | Track the rejection rate; above 30 percent means the source is not usable |
| Trim pasted documents | Shorten inputs that paste whole documents when the answer needs one paragraph | Keep the real question and the relevant part |
| Remove templates that leak | Strip placeholders such as `{name}` or `[ADD]` | Grep the file for braces and brackets |

## 4. Deduplication

Duplicates inflate the count and over-weight a few patterns.

1. Exact duplicates: normalise case and whitespace, then remove repeats of the whole conversation. Keep one.
2. Same input, different answers: pick the better answer and drop the other, or keep both only if the task truly accepts both. The checker warns on this.
3. Near duplicates: the same template with one word changed. Use a similarity measure on the user turn (for example, a token overlap above 0.9) and keep a diverse subset.

The checker fails the file when exact duplicates are above 5 percent of the set. Fix the source before training.

## 5. Splitting

- Split by group, not by row. If one customer, one document or one conversation thread produces several examples, all of them go to the same side of the split.
- Stratify by the tags that matter: task type, hard case, language, length bucket. Both sides should have the hard cases.
- Typical split: 85 to 90 percent train, 10 to 15 percent test for sets under 2,000 examples. Keep at least 50 test examples; more is better for a small effect.
- Freeze the test file. Write it once, version it, and never regenerate it from the same source with a new seed.

## 6. Leakage check

Leakage is the most common reason a fine-tune looks great in the notebook and fails in production.

Check for:
- Exact overlap: a test conversation that appears in train. The checker fails on this.
- Shared final user message: the same question with a different answer, or the same question with light rewording. The checker warns on the exact form.
- Shared source documents: two examples built from the same paragraph, one in each split.
- Time leakage: test examples dated earlier than train examples when production is forward in time. Split by time when the task depends on recency.
- Eval items reused as training examples after a fix. Add the fixed version to the eval and remove the old one from both places.

Run the checker with `--test` on every new version of the training file:

```sh
python -I scripts/check_train_data.py train.jsonl --test test.jsonl
```

## 7. Length and balance

- Look at the length distribution in tokens (characters divided by four is a fair estimate). Note p50, p90, p99 and the maximum.
- Cut or split examples over the training context limit. Truncation mid-answer teaches the model to stop mid-answer.
- A long tail (p99 more than ten times the median) usually means pasted documents. Trim them or move them to retrieval.
- Balance the task types the way production sees them. If 70 percent of traffic is one task, 70 percent of the data should be that task, unless you deliberately over-sample a hard task and say so.
- Check the assistant share. Examples where the answer is one word teach a different behaviour from paragraph answers. Keep the answer length close to what production needs.

## 8. Quality gate before training

- [ ] Format valid on every line (checker: schema OK)
- [ ] No empty assistant turns (checker: OK)
- [ ] Exact duplicates under 5 percent and removed (checker: OK or WARN handled)
- [ ] No input with conflicting answers (checker: OK)
- [ ] Test split frozen and versioned, at least 50 items (checker: OK)
- [ ] No exact overlap with train (checker: OK)
- [ ] Shared final user messages reviewed (checker: OK or each WARN explained)
- [ ] Source, consent and redaction recorded for each source
- [ ] A human reviewed a random 10 percent of answers and recorded the rejection rate
- [ ] Eval set does not appear in train

## 9. Keep a data card

Store a short card next to the files: source list, counts before and after each cleaning step, the split rule, the reviewer's rejection rate, the redaction steps, the checker output and its score. A future reader can then judge whether a result is comparable.
