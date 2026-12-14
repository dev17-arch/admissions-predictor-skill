# 🎓 Admissions Predictor — a Claude Skill

> Honest university-admissions odds, a balanced **reach / match / safety** list, and a gap analysis — for students applying anywhere in the world.

![skill](https://img.shields.io/badge/Claude-Skill-d97757) ![license](https://img.shields.io/badge/license-MIT-blue) ![countries](https://img.shields.io/badge/systems-US%20%7C%20UK%20%7C%20CA%20%7C%20AU%20%7C%20EU%20%7C%20Asia%20%7C%20UAE-green)

Give Claude your grades, test scores and activities, and this skill turns it into the calibrated, school-by-school advice a good counselor would give — including how a reader at a highly selective college would **rate** you on the Harvard-style 1–6 scale made public in *SFFA v. Harvard*.

## What it does

| | |
|---|---|
| 📋 **Collects your profile** | GPA/grades, curriculum & grading scale, SAT/ACT, IELTS/TOEFL, admissions tests, extracurriculars, awards, majors, countries, budget — asking only what changes the answer |
| 🔄 **Normalizes grades** | IB, A-levels, CBSE/ISC, US GPA, ATAR, Ontario averages, Abitur, French bac, HKDSE, UAE/MOE and more |
| 🔎 **Looks up the real bar** | Current admit rates, middle-50% scores, typical offers and test policies, with the year of each figure |
| 🎯 **Tiers every school** | Reach / match / safety with a rough chance band and the specific numbers behind it; separate logic for holistic (US) and grade-based (UK, Canada, Australia, Europe) systems |
| 🧑‍⚖️ **Reader ratings** | Academic · Extracurricular · Athletic · Personal · School Support → estimated Overall, on the Harvard 1–6 scale |
| 🕳️ **Finds gaps** | Missing requirements first (subjects, UCAT/TMUA/LNAT, English minimums, deadlines), then weak areas, then the 3–6 highest-impact fixes, with dates |
| ⚖️ **Balances your list** | Flags lists with no real safety (likely admit + affordable + you'd attend) or too many reaches |

## Example

> *"IB predicted 40 (Maths AA HL, Physics HL, Chem HL), SAT 1490, robotics captain (regional finalist), MUN, tutoring. Applying for CS. International student from Dubai, need some aid. Thinking MIT, Cornell, Georgia Tech, Waterloo, Imperial, Edinburgh. Chances?"*

The skill responds with something like this (illustrative, trimmed; real answers use freshly looked-up figures):

```
How a selective-college reader would rate you
| Academic | Extracurricular | Athletic | Personal | Support | Est. Overall |
| 2        | 2-              | 4        | 3+ to 2- | 3+      | 2- / 3+      |

School-by-school
| School / program        | Tier  | Rough chance | Why |
| MIT                     | Reach | under 5%     | <5% admit, intl + need-aware... |
| Imperial — Computing    | Reach | 15–30%       | typical IB 40–42 w/ 7 Maths HL + TMUA... |
| Waterloo — CS           | Reach | 15–30%       | capped program, AIF weighs heavily... |
| Edinburgh — CS          | Match | 55–75%       | predicted 40 vs typical 37–38... |
...
Gaps & how to fix them
Missing: TMUA (Imperial requires it) — next sitting ...
```

## Install

**Claude apps (claude.ai / desktop):** download [`admissions-predictor.skill`](https://github.com/dev17-arch/admissions-predictor-skill/raw/main/dist/admissions-predictor.skill) from `dist/`, then add it under *Settings → Capabilities → Skills* (if your plan/organization allows custom skills).

**Claude Code:**
```bash
git clone https://github.com/dev17-arch/admissions-predictor-skill
cp -r admissions-predictor-skill/admissions-predictor ~/.claude/skills/
```

Then just ask: *"chance me for…"*, *"build me a college list"*, *"how would Harvard rate my profile?"*

## Use the scripts on their own

```bash
cd admissions-predictor/scripts

# Reach/match/safety from school data
python tier_calculator.py ../../examples/tier_input.json

# Harvard-style Overall estimate
python reader_ratings.py --academic 2+ --extracurricular 2 --athletic 4 \
    --personal 3+ --support 2 3+ 3+ --admit-rate 0.04
# Estimated Overall: 2-   Rough chance: 5-12%
# Weakest core rating is personal (3+) ...
```

## Layout

```
admissions-predictor/
├── SKILL.md                      # workflow Claude follows
├── references/
│   ├── intake-checklist.md       # what to ask and why
│   ├── grade-conversion.md       # IB ↔ A-level ↔ CBSE ↔ GPA ↔ ATAR ↔ Abitur …
│   ├── tiering-rubric.md         # reach/match/safety rules + chance bands
│   ├── reader-ratings.md         # Harvard-style 1–6 rubric
│   ├── country-systems.md        # US, UK, Canada, AU/NZ, Europe, Asia, UAE/ME
│   └── gap-analysis.md           # blockers, weaknesses, strengthening moves
└── scripts/
    ├── tier_calculator.py
    └── reader_ratings.py
```

## Honest limits

- Admissions — especially holistic ones — are uncertain. The skill gives **chance bands**, never fake-precise percentages, and says when data is unverified or out of date.
- The reader-rating rubric comes from Harvard's mid-2010s reading procedures released as a court exhibit; current practice may differ, and race is no longer a permitted factor after the 2023 Supreme Court ruling.
- It helps you present yourself well; it won't fabricate activities or write essays for you to submit as your own.

## Contributing

PRs welcome — especially updated typical offers, more national curricula, and corrections to grade conversions (please cite an official university source). If this helped you, a ⭐ helps others find it.

## License

MIT
