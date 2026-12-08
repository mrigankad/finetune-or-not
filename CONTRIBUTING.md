# Contributing

## Changing a check
1. Edit the check in `scripts/check_train_data.py`. Each check gives one status: OK, WARN or FAIL.
2. Update the rule in `SKILL.md` and the matching guidance in `references/data-prep.md` if the threshold or meaning changed.
3. Run the checker on both sample pairs. The clean pair must still score 100 and the bad pair must still fail.

## Changing a threshold
The duplicate limit (5 percent), the minimum example count (200 by default), the test minimum (50) and the length rule (p99 above ten times the median) are rules of thumb. Change them in the checker and in the text together, and say why in the change note.

## Testing
```sh
python -I scripts/check_train_data.py scripts/examples/train.sample.jsonl --test scripts/examples/test.sample.jsonl
python -I scripts/check_train_data.py scripts/examples/train.bad.jsonl --test scripts/examples/test.sample.jsonl
```

## Samples
`train.sample.jsonl` and `test.sample.jsonl` are synthetic support-style examples generated for the checker. They show the format and the mechanics, not a realistic data distribution. Do not use them to tune a model.

## Style
Plain words. No em or en dashes in skill text, examples or the checker's messages. Keep checker output to ASCII. Examples are invented and name no company, product or person.
