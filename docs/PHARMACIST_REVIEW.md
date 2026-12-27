# What a pharmacist has to check

Nobody with clinical training has reviewed this yet. These are the choices that need one. About an hour.

## 1. Rules that treat two things as the same

| Rule | Agree? |
|---|---|
| "Subah shaam" (morning, evening) is accepted for 1-0-1 | |
| "At night" is accepted for "at bedtime" | |
| "Empty stomach" is treated as "before food" | |
| "Three times a day" is not accepted for "every 8 hours" | |
| "Twice a day" is not accepted as morning and afternoon | |
| One spoon is never accepted for 5 ml | |
| One month is counted as 30 days | |

## 2. The medicine list

`dohrao/medicines.py` has 29 generic medicines with usual strengths, and two marked once a week (methotrexate, alendronate). Is any strength wrong or missing? Which other medicines should be stopped when the timing looks unusual?

## 3. Limits that trigger a stop

More than 4 tablets or 20 ml at one time. More than 6 doses in a day.

## 4. The answers

`data/sayback.csv` has 234 sentences labelled right, slip or unclear. `data/questions.csv` has 106 questions labelled card, chemist or urgent. Two empty columns are there for "agree" and a note.

Please also read the danger-sign and helpline messages at the end of `dohrao/ask.py`.

## 5. The Hindi

A second Hindi speaker should read the sentences in `dohrao/speak.py` and `dohrao/app.py`. Would an older person understand each one the first time?
