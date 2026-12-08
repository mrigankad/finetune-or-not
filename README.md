<p align="center"><img src="assets/logo.png" width="88" alt="finetune-or-not logo"></p>
<h1 align="center">finetune-or-not</h1>
<p align="center">Decides whether fine-tuning is worth it, then preps clean data and compares tuned against baseline on held-out cases.</p>
<p align="center"><a href="https://github.com/mrigankad/finetune-or-not/releases"><img src="https://img.shields.io/github/v/release/mrigankad/finetune-or-not?color=111111&label=release" alt="release"></a> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-111111" alt="MIT"></a> <img src="https://img.shields.io/badge/python-3.8%2B-111111?logo=python&logoColor=white" alt="python"> <img src="https://img.shields.io/badge/Claude%20Code-skill-111111?logo=anthropic&logoColor=white" alt="Claude Code skill"></p>
<p align="center"><img src="assets/hero.png" alt="finetune-or-not"></p>
## What it does
Decides whether a model should be fine-tuned, or whether prompting, few-shot examples or retrieval (RAG) meet the target first, measured on one eval set. Covers data prep (format, dedupe, split, leakage check), baseline versus tuned comparison on a held-out set, and training and serving cost. Use when someone says "should we fine-tune", "fine-tune or prompt", "train our own model", "is RAG enough", "we need a custom model", or asks to check a training JSONL.

## How it works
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

## Install
```sh
git clone https://github.com/mrigankad/finetune-or-not ~/.claude/skills/finetune-or-not
```
Restart Claude Code, then ask for it by name or run `/finetune-or-not`.

## Check the output
Every run ends with a checker pass. You can also run it yourself, no dependencies:
```sh
python scripts/check_train_data.py scripts/examples/test.sample.jsonl
```

## The rules (18)
| # | Rule |
|---|---|
| 1 | Eval before anything |
| 2 | Climb the ladder in order |
| 3 | Name one reason |
| 4 | Facts go to retrieval |
| 5 | Measure retrieval before blaming the model |
| 6 | Gain threshold written before the run |
| 7 | Regression floor is part of the test |
| 8 | Clean data beats more data |
| 9 | Split by group, freeze the test set |
| 10 | Check for leakage on every version |
| 11 | Duplicates inflate the count |
| 12 | Empty and broken turns are bugs |
| 13 | Compare on the same grader and prompt |
| 14 | Report the item count with every score |
| 15 | Price the training with its failures |
| 16 | Serving cost decides cost cases |
| 17 | Keep the rollback path |
| 18 | Re-decide when the base model changes |

Full rules with examples are in [SKILL.md](SKILL.md).

## Repo layout
| Path | What |
|---|---|
| `SKILL.md` | the skill Claude loads |
| `references/cost-and-eval.md` | cost and eval |
| `references/data-prep.md` | data prep |
| `references/decision-ladder.md` | decision ladder |
| `scripts/check_train_data.py` | output checker |

## Part of a set
One of a family of Claude Code skills that ship with a checker and a designed README. See also [humanize](https://github.com/mrigankad/humanize).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
[MIT](LICENSE)
