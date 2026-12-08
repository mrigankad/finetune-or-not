# Cost, baseline comparison and the go or no-go

Use this file to compare the tuned model with the baseline on the held-out set, and to price the training and the serving before a decision is made.

## 1. The baseline comparison

The tuned model must beat the best prompt-only setup on the same held-out items with the same grader. Compare these:

| Measure | Baseline (best prompt setup) | Tuned | Difference | Decision rule |
|---|---|---|---|---|
| Primary metric (for example rubric mean) | 3.9 of 5 | 4.3 of 5 | +0.4 | Must exceed the gain threshold you set before training (for example +0.2) |
| Format validity | 97.8 percent | 99.7 percent | +1.9 points | Must reach the hard limit (for example 99.5 percent) |
| p50 latency | 1,100 ms | 600 ms | -500 ms | Must not get worse unless the cost case is the reason |
| p95 latency | 2,900 ms | 1,400 ms | -1,500 ms | Must meet the limit |
| Cost per 1k requests | 3.20 | 1.10 | -2.10 | Must meet the limit, including training amortised |
| Regression on a general set | 4.0 | 3.8 | -0.2 | A drop above the agreed floor blocks the release |

Rules for a fair comparison:
- Same held-out items, same grader, same blinded order. Shuffle the outputs when two models are graded side by side.
- Same system prompt at serve time as at train time. A tuned model with a different prompt is a different system.
- Report the item count with each score. A gap of 0.2 on 50 items is noise until a second sample agrees.
- Run the regression set. A tuned model that wins on the task and loses on everything else often learned the template, not the skill.
- Measure the tuned model at two checkpoints (for example, two epochs and four epochs). If the later checkpoint is worse on the regression set, prefer the earlier one.

## 2. Gain threshold

Set the number before training. Otherwise the threshold drifts to match the result.

A reasonable rule: the tuned model must beat the baseline by more than the measurement noise plus the cost of carrying the tuned model. Noise is estimated from two runs of the same model on the same set. If the two runs differ by 0.1, a gain of 0.2 is weak.

## 3. Training cost

Training cost is compute time times the price of compute, times the number of runs. Include the failed runs.

```
training_cost = gpu_hours_per_run * price_per_gpu_hour * runs_planned
gpu_hours_per_run ~ (examples * avg_tokens_per_example * epochs) / tokens_per_gpu_hour
```

Estimate `tokens_per_gpu_hour` from a 10 percent run first. Do not trust a list price for throughput; measure it.

Worked example with placeholder numbers:
- 800 examples, 600 tokens each, 3 epochs: 1.44 million training tokens.
- Measured throughput on a small run: 2 million tokens per GPU hour.
- One run: 0.72 GPU hours. Price 2.00 per GPU hour: 1.44.
- Planned runs: 5 (two sweeps, one retrain, one final, one spare): 7.20.
- Add data preparation and review time at the team's hourly rate. This is usually larger than the compute.

## 4. Serving cost

Compare the tuned serving path with the baseline, per 1k requests.

| Serving path | Cost terms | Notes |
|---|---|---|
| Hosted fine-tuned model | Price per token for the tuned model, often higher than the base model's price per token | Check the price page on the decision date |
| Self-hosted tuned model | GPU hours for serving, utilisation, the ops engineer's time, the eval harness upkeep | Fixed cost; pays off only at volume |
| Prompt-only base model | Price per token for the base model, plus the prompt tokens of few-shot examples on every call | Few-shot tokens are billed every time |

Break-even formula for a hosted tune:

```
# prices are per million input tokens; token counts are per request
saving_per_1k      = few_shot_tokens_removed * base_price_per_M * 1000 / 1,000,000
extra_price_per_1k = tokens_per_request * (tuned_price_per_M - base_price_per_M) * 1000 / 1,000,000
net_saving_per_1k  = saving_per_1k - extra_price_per_1k
months_to_break_even = training_cost / (net_saving_per_1k * requests_per_month / 1000)
```

If `net_saving_per_1k` is zero or negative, the cost reason is not a reason. Say so and drop the cost goal; keep the quality goal only if it is still met.

Worked example with placeholder numbers: 1,200 few-shot tokens removed per request at 2.00 per million gives 2.40 saved per 1k requests. The tuned model costs 0.90 more per 1k in extra price, so the net is 1.50 per 1k. With 400,000 requests a month, that is 600 a month. A training cost of 1,500 breaks even in 2.5 months. That is a cost case worth checking against the risk of retuning.

## 5. Total cost of ownership

Add these for each option, over 12 months:
- Data preparation and review hours.
- Training runs, including failures.
- Eval runs, including the grader's cost.
- Serving cost at the expected volume.
- Retuning. Plan one retune per base model change or quarterly drift check.
- Monitoring. Use the trace logs from `llm-observability` to watch the tuned model on the same metrics.
- Rollback path. Keep the prompt-only setup warm so you can switch back in a day.

Write the 12-month total for the prompt-only path and the tuned path side by side. Use the same volume and the same price date.

## 6. Go, no-go and what to write

Write one of three outcomes:

- **Go.** The tuned model beats the baseline by the set gain threshold, meets every hard limit, passes the regression floor, and the 12-month cost is lower or the quality gain justifies the cost. Name the rollback path.
- **No-go, stay on a rung.** The tuned model does not beat the baseline by the threshold, or fails a limit. Say what the next rung is and what data would change the answer.
- **Hold.** The result is inside noise or the data is not clean enough. Name the one thing to fix (more items, a second grader, a cleaner split) and the date to re-decide.

Record the decision with the numbers, the checker outputs for the data files, the training command and the seed, and the eval set version. A decision without those cannot be re-checked later.

## 7. Monitoring after release

- Watch format validity, the primary metric on a weekly sample, refusal rate and cost per 1k requests.
- Keep the baseline running on 5 percent of traffic for the first month, if the product allows it, so the comparison stays live.
- Alert when the tuned model drops more than the agreed floor on the weekly sample.
- Re-run the ladder when the base model changes. A new base model can make the tune unnecessary.
