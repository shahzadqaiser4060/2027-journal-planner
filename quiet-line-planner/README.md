# 2027 Journal Planner · Quiet Line print edition

A 198-page, A4, black-ink, colour-in printable planner built from the content in `../bujo.html`
with the **quiet-line-printable-planner** skill (draft v0.3).

| File | What it is |
|---|---|
| `out/2027-quiet-line-planner-A4.pdf` | The A4 master (vector, fonts embedded, greyscale only, internal links) |
| `out/2027-quiet-line-planner-A5.pdf` | Straight 70.7% reduction. Text and cells are about 30% smaller. No internal links. |
| `out/2027-quiet-line-planner-Letter.pdf` | 94% reduction centred on US Letter. No internal links. |
| `out/qa-report.json` | Machine checks from the build plus the full page plan (page, type, section, theme) |
| `src/extract_content.js` | Reads page titles, prompts, lists, holidays and bingo squares out of `bujo.html` into `src/content.json` |
| `src/motifs.py` | The line art: 51 motifs written by hand as vector paths (12 monthly themes plus a neutral set) |
| `src/build.py` | Layout and PDF export |
| `SKILL-NOTES.md` | Gaps and bugs found in the v0.3 skill while building this |

## Rebuild

```
node src/extract_content.js      # only when bujo.html changes
pip install reportlab pypdf
python3 src/build.py
```

## Page plan

| Pages | Section | Contents | Art theme |
|---|---|---|---|
| 1 to 7 | Getting Started | Cover, belongs to / how to use / colour key, index, 2027 at a glance, yearly goals, word of the year, year in review | Neutral |
| 8 to 127 | January to December, 10 pages each | Month cover, monthly planner, focus and trackers, mood tracker, bingo, doodle of the day, gratitude and highlights, budget, review, colouring page | Citrus, Seeds and pods, Wind, Rain walk, Bees, Shoreline, Fruit stand, Sky, Desk, Forest floor, Evening light, Knit and snow |
| 128 to 134 | Colouring Pages | Six mandala pages, colour your cover | Neutral |
| 135 to 140 | Daily & Weekly | Daily planner, weekly spread (136 and 137), morning routine, evening routine, to-do lists | Neutral |
| 141 to 144 | Trackers | Year in pixels, block trackers, birthdays, countdowns | Neutral |
| 145 to 151 | Health & Self-Care | Exercise log, weight tracker, self-care bingo and tracker, two 30-day challenges, water and sleep log | Neutral |
| 152 to 158 | Reading & Study | Reading log, book list, reviews, reading challenge, study plan, study tracker, exams | Neutral |
| 159 to 167 | Budget & Finance | Yearly budget, expense, income and spending logs, bills, subscriptions, two savings challenges, debt | Neutral |
| 168 to 172 | Meals & Cleaning | Meal plan, grocery list, cleaning schedule, deep clean, declutter challenge | Neutral |
| 173 to 178 | Travel & Outings | Travel plans, trip countdown, packing, bucket list, activities, places | Neutral |
| 179 to 184 | Habits & Goals | Habit tracker, goal setting, vision board, goal mapping, brain dump, positive notes | Neutral |
| 185 to 194 | Seasonal & Holidays | Four seasonal bucket lists, Christmas journal, wishlist, gifts, countdown, cards, menu | Neutral |
| 195 to 198 | Notes | Two lined pages, two dot-grid pages (fillers to reach 198) | Neutral |

The page count of 198 comes from `START-HERE.html` ("198 pages"). Nineteen pages are colouring pages
(one per ten pages, as the skill asks): one per month, six mandalas and the cover page.

**Fuller colouring style.** After review the art was made much denser than skill v0.3 allows: every large motif has inner bands to colour, colouring pages and covers are packed with motifs of several sizes, the mandala pages are real radial mandalas, and every empty calendar cell holds a motif. This breaks the skill's "nothing crowded", cluster-of-five, coverage and no-symmetry rules on purpose.

## Quality checklist result (skill section 10)

| # | Check | Result |
|---|---|---|
| 1 | A4, content inside 180 x 269 mm, nothing within 5 mm of the edge | Pass. Every drawn element is checked in the build. |
| 2 | Binding margin on the correct side | Pass. Odd pages 18 mm left, even pages 18 mm right. |
| 3 | Header 24, body 233, footer 4 with 5 and 3 mm gaps | Pass on standard pages. Covers have no header band. |
| 4 | Boxes on the 12-column grid, 4 mm and 3 mm gaps | Pass for boxes. Grids, trackers and tables use their own cells. |
| 5 | Only four line weights | Pass: 0.3, 0.5, 0.75, 1.0 pt. |
| 6 | Only three fonts and the listed sizes, one accent at most | Pass. |
| 7 | Theme motifs only, coverage limits, 3 mm clearance | Theme motifs and clearance pass. Coverage is deliberately above the skill's limits on covers (about 59 to 65%) after the owner asked for a fuller colouring planner. Colouring pages are packed edge to edge inside the 10 mm border. |
| 8 | Shapes closed, unfilled, at least 4 mm (3 mm on colouring pages) | Pass for outlines. Inner colouring bands, mandala petals and the small bead and spark fillers can be narrower than 3 mm. Stems and handles are open detail strokes. |
| 9 | All content present, nothing invented, exact page count | Pass with the notes below. 198 pages. |
| 10 | Footer, tabs and index numbers match | Pass. Tabs exist for the 12 months only (see SKILL-NOTES). |
| 11 | Rendered pages looked at, fonts embedded | Pass. Contact sheets of about 60 pages were reviewed, not every page one by one. |
| 12 | Does not resemble a specific seller's design | No seller design was looked at or used. |

Content notes:

- App-only wording (tap, crayon picker, backup) was left out. The how-to text on page 2 is new and written for paper.
- Emoji and the app's colour themes ("Winter Frost" and so on) are not printed. The month quotes are.
- Holiday names print as text in the calendar cells. No holiday symbols are drawn.
- The 46 year-in-pixels trackers and 20 block trackers appear as one blank tracker page each with the full list of ideas beside it.
- The weight chart and yearly budget chart are replaced by tables. Savings challenges print the multiplier (x 1 to x 52) and a base-amount line instead of currency amounts.
- Bingo squares use the same seeded shuffle as the app, so they match what the app shows by default.

Fonts are DM Serif Display, Nunito and Caveat (SIL OFL 1.1, licence files in `fonts/`). Confirm the licences before commercial release.
