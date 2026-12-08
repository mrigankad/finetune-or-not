# The decision ladder

Work up the ladder one rung at a time. Stop at the first rung that meets the target on the eval set. Each rung is measured with the same eval, so the numbers compare.

## 1. The eval comes first

Before any rung, write the eval set (see `data-prep.md`) and the target:

- Primary metric and threshold, for example "rubric mean at least 4.2 of 5 on 150 held-out items".
- Hard limits: p95 latency, cost per 1k requests, format validity rate (for example, JSON parses on 99.5 percent of outputs).
- The baseline: what the current production setup scores on the same items.

Without the eval, every rung is an opinion. A fine-tune with no eval is a bet that nobody can settle later.

## 2. Rung one: prompting

Measure the prompt you have, then improve it with the eval in the loop.

What to try, in order, with a re-run of the eval after each:
1. Write the task instruction as a rule list with one example of each rule.
2. Name the output format exactly, with a schema or a template.
3. Add two or three counter-examples: inputs where the obvious answer is wrong.
4. Split a long instruction into steps only if the model skips steps.

Stop here when the target is met. Most format and tone problems end here.

## 3. Rung two: few-shot examples

Add examples to the prompt. Good examples come from the eval's dev split, not from the holdout.

- Start with 3 to 5 examples that cover the hard cases.
- Measure at 0, 3 and 8 examples. Past about 8, the gain usually flattens and the prompt cost rises on every call.
- Select examples by similarity to the input when the inputs vary a lot. Retrieval-selected examples cost a retrieval step, so count that in the latency budget.

## 4. Rung three: retrieval (RAG)

Use retrieval when the answer depends on facts the model does not hold: product data, policy text, the customer's own records, anything that changes weekly.

- Measure retrieval recall at k first. If the right passage is not in the top k, no model will answer well.
- Measure answer quality on the eval with the retrieved context in place.
- Keep citations. Retrieval gives you a way to show where an answer came from; a fine-tune does not.

Retrieval is the wrong fix for a style or format problem, and fine-tuning is the wrong fix for a knowledge problem that changes often.

## 5. Rung four: fine-tuning

Fine-tune only when rungs one to three are measured and still miss the target for one of these reasons:

| Reason | What it looks like | Typical signal |
|---|---|---|
| Format or structure | The output must follow a schema the prompt cannot hold reliably | Format validity below target after prompting and few-shot |
| Style or voice | The output must match a house style across many outputs | Human raters prefer the tuned output in a blind test |
| Latency | A smaller model, tuned, must match a bigger model's quality at a lower p95 | The tuned small model meets quality, the prompt-only one does not, and the bigger model misses the p95 limit |
| Cost | Long prompts or large few-shot blocks on every call cost too much at volume | Prompt tokens per request dominate the bill, and volume justifies the training cost |
| Behaviour under a fixed tool protocol | The model must call tools in a fixed order with fixed argument shapes | Tool call validity below target |

Do not fine-tune for:
- New facts or a knowledge base. Use retrieval.
- Rules that change monthly. Prompt changes are cheaper and reversible.
- A problem you have not measured. Without the baseline there is no evidence the tune helped.
- Safety or policy behaviour alone. Use an evaluated guardrail and a review path, and test them separately.

## 6. Data sufficiency

Rough guidance, to be checked on your own eval:

| Goal | Clean examples to start | Notes |
|---|---|---|
| Format or schema | 100 to 300 | Quality of each example matters more than count |
| Style or voice | 300 to 1,000 | Diversity of inputs matters; the same template 1,000 times teaches the template |
| Behaviour on tools | 300 to 1,000 | Include failures and the recovery turns |
| Broad task change | 1,000 or more | Expect to need a larger eval too |

If the clean set is under the start number, the fine-tune will probably learn noise. Collect more or stop at a lower rung.

## 7. Decision record

Write one paragraph per decision, with the numbers:

```
Rung reached: 2 (few-shot, 5 examples).
Holdout rubric: 3.9 of 5 (prompt only, 4.1 with few-shot). Target 4.2.
Format validity: 97.8 percent. Target 99.5 percent.
Reason to tune: format validity misses target after two rungs; style is fine.
Data available: 412 clean examples after dedupe; 60 held out.
Decision: fine-tune for format, go to data-prep.md.
```

If the decision is to stay on a lower rung, write that too, with the gap and what would change the answer.

## 8. Re-run the ladder

Re-check the decision when:
- A new base model appears. Often the newer model meets the target at a lower rung.
- The eval set grows, or real traffic shifts away from it.
- Prices change enough to move the cost reason.
- The tuned model's score drops on the same eval after a base model update.
