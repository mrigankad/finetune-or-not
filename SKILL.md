---
name: finetune-or-not
description: |
  Decides whether a model should be fine-tuned, or whether prompting, few-shot examples or retrieval (RAG) meet the target first, measured on one eval set.
  Covers data prep (format, dedupe, split, leakage check), baseline versus tuned comparison on a held-out set, and training and serving cost.
  Use when someone says "should we fine-tune", "fine-tune or prompt", "train our own model", "is RAG enough", "we need a custom model", or asks to check a training JSONL.
metadata:
  version: "1.0.0"
---

# Fine-tune or not

## Why it exists
Fine-tuning is the most expensive rung on the ladder and the one teams reach for first. It costs data work, training runs, an eval harness, a serving path and a retuning cycle every time the base model changes. Most of the time the target is met by a better prompt, a few examples or a retrieval step. The rest of the time, fine-tuning is the right answer for a reason that can be written down: a format the prompt cannot hold, a style that must hold across thousands of outputs, a latency or cost target a smaller tuned model meets.

The decision has three parts, and each needs a number:
- **Measured first.** Prompting, few-shot and retrieval are tried and scored on the same eval before any training.
- **Reason named.** Fine-tuning is chosen for format, style, latency, cost or a fixed tool protocol, not for facts that change or for a vague wish to "make it ours".
- **Data clean enough.** Duplicates, leakage and bad answers in the training file make the tuned model look better on paper and worse in production.

## Working rules
- The eval set exists before the first training run. Its items are never used for training.
- Every rung is scored on the same eval with the same grader. Gains are compared, not remembered.
- A fine-tune is justified by a named reason and a number for it. "Better" is not a reason.
- Fine-tuning does not add facts. Facts that change belong in retrieval.
- The gain threshold is written before training, so the result cannot move the goalposts.
- The comparison is against the best prompt setup the team could run, never against a weak baseline that was easy to beat.
- A fine-tune that passes the gain threshold still needs the regression floor and the cost case. One passing number is not a decision.
- Plain words. No em or en dashes in the decision record or data card.

## How to work
1. **Scope gate.** Confirm in one sentence: the task, the input, the output, the current setup (prompt, models, retrieval if any), and the target with its metric, hard limits and volume. Then check these:
   - Eval: is there a held-out set of at least 50 real or realistic items with gold answers or a rubric?
   - Baseline: what does the current setup score on that set, and at what p95 and cost?
   - Volume: requests per month. Training cost only pays back at volume.
   - Data: how many past examples exist, where they came from, and whether they may be used for training.
   - Change rate: how often the facts or the rules change. Frequent change points to retrieval.
   If there is no eval set and no baseline number, ask for them, at most three questions. If they do not come, report BLOCKED.
2. **Write the target and the gain threshold.** Primary metric and threshold, hard limits (format validity, p95, cost per 1k requests), the gain the tuned model must show over the baseline, and the regression floor. Write the numbers into the decision record before any run.
3. **Measure the baseline.** Run the eval on the current setup. Then climb the ladder in `references/decision-ladder.md`: prompt rules, few-shot examples at 0, 3 and 8, then retrieval if the answer depends on facts. Record each rung's score.
4. **Name the reason, if you go past rung three.** Pick one reason from the table in the ladder file (format, style, latency, cost, tool protocol) and show the measured gap that makes it the reason. If no reason is measurable, stop and report DONE_WITH_CONCERNS with the best prompt setup.
5. **Prepare the data.** Follow `references/data-prep.md`: chat format, source and consent notes, redaction, cleaning, dedupe, a frozen split by group, and a leakage check against the test file.
6. **Run the data checker.** `python -I scripts/check_train_data.py train.jsonl --test test.jsonl`. Fix every FAIL. Decide each WARN and write down why it stays. Re-run until there are no FAILs and the score is at least 90.
7. **Train and compare.** Train at two checkpoints. Score each on the held-out test set with the same grader and prompt, blinded where possible. Compare with the best prompt-only baseline on the metric, format validity, latency, cost and the regression set.
8. **Price training and serving.** Use `references/cost-and-eval.md`: training cost with failed runs, the serving path cost per 1k requests, the break-even month if cost is the reason, and the 12-month total against the prompt-only path.
9. **Decide: go, no-go or hold.** Apply the rules in `references/cost-and-eval.md`. Write the decision with the numbers, the checker output and the eval version. Name the rollback path if go.
10. **Set the re-check.** Re-run the ladder when the base model changes, when the eval grows or traffic shifts, when prices change, and when the tuned model's score drops on the weekly sample.

## Output spec
- `decision.md`: target and gain threshold, rungs and scores, the reason (or the reason not to tune), data summary, training and serving cost, go, no-go or hold, re-check trigger. Skeleton with example values:

  ```
  Target: rubric mean >= 4.2 on 150 held-out items; format validity >= 99.5 percent
  Gain threshold (set before training): +0.2 over the best prompt setup
  Rungs: prompt 3.9 | few-shot (5) 4.1 | fine-tune (800 examples) 4.3, validity 99.7
  Reason: format validity misses target on prompt and few-shot; schema failures break the parser
  Training: 5 planned runs, about 7.20 in compute; serving 1.10 per 1k vs 3.20 prompt-only
  Decision: GO with rollback to the prompt setup kept warm for 30 days
  Checker: python -I scripts/check_train_data.py train.jsonl --test test.jsonl  Score: 96/100
  ```

- `data-card.md` next to the data: sources, counts before and after each cleaning step, split rule, reviewer rejection rate, redaction steps, checker output.
- Checker output: the OK, WARN and FAIL lines, and a score out of 100.
- Status line at the end: DONE, DONE_WITH_CONCERNS or BLOCKED.

## 1. Eval before anything
Before: "Let's fine-tune and see if it is better."
After: "Eval: 150 held-out items, rubric mean, grader checked against 30 human labels at 90 percent agreement. Baseline prompt scores 3.9."

## 2. Climb the ladder in order
Stop at the first rung that meets the target. Each rung costs more than the one before it. Prompting costs an afternoon; fine-tuning costs weeks.

## 3. Name one reason
Format, style, latency, cost, or a fixed tool protocol. Pick the one the measurements support.
Before: "Fine-tune to improve quality."
After: "Reason: format validity is 97.8 percent on prompt and few-shot, target is 99.5 percent, and schema failures break the downstream parser."

## 4. Facts go to retrieval
A fine-tune memorises what the training data says, at training time, and goes stale on the next policy change. Facts that change belong in retrieval, with citations.
Before: "Train the model on the product manual so it knows the specs."
After: "Specs are retrieved from the manual at query time; the model is judged on answering from the retrieved passage."

## 5. Measure retrieval before blaming the model
If the right passage is not in the top k, no model can answer well. Measure recall at k first, then answer quality with retrieved context in place.

## 6. Gain threshold written before the run
Decide the gain the tuned model must show, for example plus 0.2 on the rubric. Write it in the decision record. A result that misses it is a no-go, whatever the chart looks like.

## 7. Regression floor is part of the test
A tuned model that wins on the task and loses on a general set learned the template, not the skill. Keep a small general set and set a floor.

## 8. Clean data beats more data
Two hundred clean examples teach more than two thousand with duplicates and wrong answers. Remove duplicates, fix or drop wrong answers, and check a random sample by hand.

## 9. Split by group, freeze the test set
A customer, document or thread with several examples goes to one side of the split. The test set is written once, versioned and never regenerated.

## 10. Check for leakage on every version
Exact overlap between train and test is a FAIL. Shared final user messages are a WARN to review. Run the checker with `--test` each time the training file changes.

## 11. Duplicates inflate the count
The checker fails a file where exact duplicates pass 5 percent. Duplicates over-weight a few patterns and make the tuned model look more consistent than it is.

## 12. Empty and broken turns are bugs
An empty assistant turn teaches the model to say nothing. A last turn from the user teaches it to talk to itself. Both are FAILs.

## 13. Compare on the same grader and prompt
The tuned model is served with the same system prompt it was trained on. Comparing a tuned model with a different prompt compares two systems.

## 14. Report the item count with every score
A score on 30 items is a story, not a measure. Show the count and the spread. Re-run with a second sample when the gap is small.

## 15. Price the training with its failures
Training runs fail, get re-run and are tuned again. Plan five runs for one that ships, and measure throughput on a small run before trusting any estimate.

## 16. Serving cost decides cost cases
A tuned hosted model can cost more per token than the base model. The saving then comes only from removing few-shot tokens. Compute the net per 1k requests, and the months to break even, before saying "cheaper".

## 17. Keep the rollback path
Keep the prompt-only setup warm for a month after release, or on a small share of traffic, so the comparison stays live and the rollback takes a day, not a quarter.

## 18. Re-decide when the base model changes
A new base model can meet the target with prompting alone. Put the ladder check on the calendar for each base model change.

## When not to act
- The task has no eval set and no owner who will grade. Report that fine-tuning cannot be decided yet.
- The data contains regulated personal records and no privacy sign-off exists. Stop at the data step.
- The request is for a demo with no production use. A short note on the ladder is enough; no training run.
- The user wants a model "trained on our data" with no named task. Ask for the task, the eval and the reason.
- The change needed is a new fact or a policy update. Point to retrieval and prompt changes, not training.

## What to return
- Status line: DONE, DONE_WITH_CONCERNS (name each concern) or BLOCKED (name the missing input). Example: `DONE_WITH_CONCERNS: test set has 58 items, below the 150 in the eval plan; cost case not re-priced after the price change.`
- The decision: go, no-go or hold, with the rung reached and the reason.
- The numbers: baseline and tuned scores with item counts, format validity, p95, cost per 1k, training and serving cost.
- The checker command, its output lines and the score, for example "Score: 96/100", with each WARN kept and why.
- Evidence: the eval set version, the training seed and the checkpoint compared.
- Re-check trigger and the path to `decision.md` and `data-card.md`.

## References
- `references/decision-ladder.md`: the rungs (prompting, few-shot, retrieval, fine-tuning), the reasons that justify tuning, data sufficiency, and a decision record template.
- `references/data-prep.md`: chat format, sources and consent, cleaning, dedupe, splitting by group, leakage checks and a quality gate.
- `references/cost-and-eval.md`: baseline comparison rules, gain threshold, training and serving cost formulas with worked examples, the go, no-go and hold outcomes.
- `scripts/check_train_data.py`: dependency-free checker for chat-format JSON Lines. Run `python -I scripts/check_train_data.py train.jsonl --test test.jsonl`. Samples in `scripts/examples/`: `train.sample.jsonl` with `test.sample.jsonl` scores 100 (the data is synthetic and shows the mechanics only), `train.bad.jsonl` with the same test file scores in the 50s.
