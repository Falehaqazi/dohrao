# दोहराओ (Dohrao): say your prescription back

A phone page that reads a printed prescription, says it in Hindi, Hinglish or English, and then asks the person to say it back. If something does not match, it tells them what. If it is not sure, it stays silent and sends them to the chemist.

"Dohrao" means "repeat it". Nurses and pharmacists call this teach-back.

**This is a research demo, not medical advice.** All prescriptions here are made up. A pharmacist has not reviewed it yet.

## Why

"Din mein do baar" is twice a day. "Do din mein ek baar" is once in two days. Same words, a fourfold difference in dose. "Dedh" is one and a half, "dhai" is two and a half. An app that explains a prescription well can still leave someone taking it wrongly, and nothing checks.

## Try it

The demo is at https://falehaqazi.github.io/dohrao/. Open it on a phone or a laptop and pick a sample.

To run it yourself:

```
python -m http.server 8000
```

Then open http://localhost:8000. It needs the internet the first time, to load the text reader. The photo is read on the phone and is not uploaded. The Speak button uses the browser's own speech service, which may send the voice out.

## How it stays safe

One small program, the listener, turns a sentence in any of the three languages into a dose card: how much, how often, which time of day, food, how many days. It is used three times.

1. **On the paper.** Every word on a medicine's line must be understood. The number of tablets must add up. A once-a-week medicine written as daily is stopped.
2. **On its own sentence.** Before anything is spoken, the sentence is listened to and must give back the same card.
3. **On the person.** What they say becomes a card too. The two cards are compared, field by field.

It never suggests a dose, a change or a diagnosis. Questions the paper does not answer go to the chemist. Danger signs get "see a doctor now".

## Results

Printed, made-up prescriptions, spoiled like phone photos. 240 fresh photos, 696 medicines.

| How it decides what to say aloud | Spoken | Wrong |
|---|---|---|
| Say everything it can read | 629 | 52 |
| Trust the text reader's own confidence | 512 | 16 |
| Speak only if readings agree | 596 | 34 |
| **Dohrao's checks** | **512** | **0** |

The confidence cut-off in row two was set so that it speaks the same number as Dohrao. With 0 wrong in 512, the true rate could still be as high as 0.7% (95% interval).

An earlier locked set of 240 photos gave 1 wrong in 558, against 25 for confidence. That one mistake was a lost "ml", which the tool filled in as "tablet". It is fixed, and the table above is a new set drawn after the fix.

| Say-back and questions | Result |
|---|---|
| Wrong or incomplete repeats accepted as right | 0 of 108 |
| Right repeats accepted | 54 of 54 |
| Same test, comparing how alike the sentences look | 24 of 108 wrong ones accepted |
| Danger-sign questions sent to a doctor | 24 of 24 |
| Phrases copied from public Hindi pages | 41 of 46 understood, 5 "not sure", 0 misread |

**Read these with care.** The say-back sentences and questions were written by the same person who built the checker, just before building it, so those scores show that it does what was intended. They do not show how it does with real people. The 46 copied phrases are the only independent ones, and there are few of them.

## What it cannot do

- Handwriting. It reads printed paper only.
- Medicines outside a short list of 29. It holds the rest back.
- Very poor photos. On the worst quarter it spoke 36 of 174 lines and held back the others.
- Tapering doses ("2 for five days, then 1").
- Notice a missing medicine by itself. That is why the page asks how many are on the paper.

## Run the tests

```
pip install -r requirements.txt
python -m pytest -q
python -m evals.sayback test
python -m evals.questions test
python -m evals.found
python -m evals.stress
python -m evals.photos read fresh 0 20     (then 20 20, then 40 20: about a minute each)
python -m evals.photos score fresh
```

The photo test needs the Tesseract program with Hindi, and the Noto, DejaVu and Liberation fonts.

To test a chat model on the same questions, see the top of `evals/models.py`. No chat model has been scored yet.

## More

- [How the code works, step by step](docs/WALKTHROUGH.md)
- [What a pharmacist has to check](docs/PHARMACIST_REVIEW.md)

Faleha Qazi. MIT licence.
