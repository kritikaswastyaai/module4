# Module 4: fake month data and QA table

Made-up data for one lab (30 patients, October and November 2026), and a QA table that checks the 8 calculators from module 1 against it. All names, phone numbers and values are invented.

| File | What it is |
|---|---|
| `fake_month.json` | The data: patients, messages, reports, delivery rows and handovers, in the same shapes the calculators take. It also lists the traps it contains (`traps_included`). |
| `QA_table.md` | The QA table: Test case, Input, Expected output, Actual output, plus how each Expected value was worked out by hand. |
| `run_qa.py` | Runs the calculators over the data, fills in "Actual" and rewrites `QA_table.md`. |
| `make_fake_month.py` | Rebuilds `fake_month.json` from a readable list of patients and messages. |

## Run it

This needs the module 1 calculators. By default `run_qa.py` looks for them in a folder called `module1` next to this one:

```
Desktop/
  module1/   <- the calculators
  module4/   <- this folder
```

If they are somewhere else, point `CALC_DIR` at them first:

```powershell
$env:CALC_DIR = "C:\path\to\module1"
```

Then, from this folder:

```powershell
python run_qa.py
```

It prints a summary such as `38 of 38 rows match.` and lists any row where Expected and Actual differ. To regenerate the data (this overwrites `fake_month.json`), run `python make_fake_month.py`.

## What the data covers

- A family sharing one phone number under two names (two patients, not a retest)
- A Sunday 6 PM message (after hours), and other after-hours edge cases
- A patient who comes back after 20 quiet days, and gaps of exactly 14 and 13 days
- A patient who never replies
- A test with only 9 retest pairs (vitamin D), so the result is hidden
- Failed report deliveries, including one that failed and then delivered on retry
- A report sent twice
- A test number (919999...) that must not be counted anywhere

## Where the traps are handled

The calculators only see patient IDs and clean lists, so the rules about test numbers, shared numbers and repeated reports live in the data-preparation code at the top of `run_qa.py`:

- Any phone starting with `919999` is dropped before the calculators run.
- People are identified by patient ID, never by phone number.
- A report ID that appears twice is one report, so a re-send never becomes a retest pair.

Whatever feeds the calculators in the real service needs the same rules.

## Notes

- Handovers are in the data, but there is no calculator for them yet, so no QA row covers them.
- "Expected" values were worked out by hand from the data before the calculators were run.
