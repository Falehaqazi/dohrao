# How the code works

Follow one line of a prescription through the files, in this order.

`1 tab 0-0-1 after food x 5 days`

## 1. `dohrao/words.py`: words become tags

`tag()` looks up every word in one table that holds English, Hindi and Hinglish together.

| Words | Tags |
|---|---|
| din mein do baar | DAY IN N(2) TIMES |
| दिन में दो बार | DAY IN N(2) TIMES |
| 1 tab 0-0-1 | N(1) U(tablet) GRID(0,0,1) |

`fold()` makes Hinglish spellings match: raat and rat, roz and roj. `_numbers()` joins number words, so "saadhe teen" becomes 3.5.

After this file, the code does not know or care which language it was.

## 2. `dohrao/card.py`: the dose card

`Card` is a list of plain fields: amount, unit, slots, times, every_days, food, days and so on.

`compare(written, said)` returns every way two cards differ. `verdict()` turns that into one word:

- **right**: everything written was said, and it matches
- **slip**: something said contradicts the paper
- **unclear**: something is missing, or it cannot tell

## 3. `dohrao/listen.py`: tags become a card

`listen()` tries one rule at a time. Each rule looks for a shape, fills a field and removes the tags it used.

The order is the important part. `N DAY IN N TIMES` (do din mein ek baar) is tried before `DAY IN N TIMES` (din mein do baar). The other way round, "once in two days" would be read as "once a day".

At the end, look at what is left. A number that no rule used, a "maybe", or a word one letter away from a dose word goes into `card.problems`. A card with problems can never be "right".

## 4. `dohrao/speak.py`: the card becomes a sentence

`sentence()` builds the words. `say()` is the gate: it passes its own sentence through `listen()` and compares. If the card does not come back the same, `say()` returns nothing.

## 5. `dohrao/read.py`: the photo becomes cards

`find_items()` splits the page into medicines. `check()` returns the reasons to stay silent. An empty list means it may speak.

| Reason | Example |
|---|---|
| leftover | a word on the line was not understood |
| sum | 1 tablet for 5 days, but quantity 15 |
| weekly | methotrexate written as daily |
| two_lines | the Hindi line and the English line differ |
| missing | no amount, unit or timing |
| name, strength, range, grammar | not in the list, unusual, or does not fit together |

`agree()` reads the photo three times and needs two readings to match.

None of these use the text reader's confidence score.

## 6. `dohrao/ask.py`: questions

`route()` looks for danger signs first, then for anything that would change the prescription, then for things the paper answers. Everything else goes to the chemist. An answer from the paper only repeats sentences that passed `say()`.

## 7. `dohrao/app.py` and `web/`

`app.py` has the messages in three languages. `web/app.js` runs these same Python files inside the browser (with Pyodide) and finds the words on the photo with tesseract.js. There is no server.

## Common questions

**Why not let a language model explain the prescription?**
It could write the sentence. The gate in `say()` would still have to pass it. The model may choose the words, and the rules decide whether they are spoken. That is the next experiment.

**Why not trust the confidence score?**
Measured on 696 medicines: at the same number spoken, confidence let 16 wrong lines through and the rules let through none. A text reader can be very sure of a wrong digit. It cannot make the tablets add up.

**Why does reading the photo several times not solve it?**
Agreement alone still spoke 34 wrong lines. The readings make the same mistake together.

**What was the worst bug?**
A photo lost the "ml" in "7.5 ml", and the code assumed tablets. It showed up in the locked test. Now a missing unit is a reason to stay silent, and a test covers it.

**What is weak?**
Its own test sentences were written by its author. It needs sentences from other people, and a pharmacist's review.
