# Gaps and bugs found in quiet-line-printable-planner v0.3

Found while building the 198-page 2027 planner. "Did" says what this build chose.

## Bugs (the rules cannot be met as written)

1. **Colouring page coverage is impossible.** Section 7 asks for 80 to 90% of the content area with a 10 mm clear border inside the body. The bordered body is 160 x 213 mm, which is 70% of the 180 x 269 mm content area even if filled completely. Did: a 4 x 5 pattern that fills 46 to 86% of the bordered area. Suggest: state the percentage against the bordered area and lower it to about 60 to 75%.
2. **Twelve tab positions cannot hold a full-year planner.** Twelve months already use all twelve positions, so front matter and extra sections can never get a tab, and grouping small sections under "More" still leaves 14. Did: tabs for the months only; everything else is reached from the index. Suggest: allow untabbed sections, or a second bank of tabs on the other pages.
3. **Month cover ring does not fit.** A ring of motifs around a 54 pt centred title at 40 to 50% coverage needs five motifs of about 65 mm each on a 180 mm wide page, which leaves no room for the title inside the ring. Did: title above, motifs in a U shape below it, 40.5 to 42.9%.
4. **Header title alignment conflicts.** Section 5 says page titles are left aligned; section 6 says the title sits on the binding-side edge, which is the right edge on even pages. Did: followed section 6 (right aligned on even pages).
5. **Accent note limit versus user text.** Month quotes are user content that must not be shortened, but an accent note may have at most 6 words. Four of the twelve quotes are longer. Did: Caveat for quotes of 6 words or fewer, body style for the rest, which looks inconsistent across months.
6. **Month review boxes versus user prompts.** Section 6 fixes three boxes (WENT WELL, TO IMPROVE, NEXT MONTH) but the content has eight review prompts. Did: kept the three boxes and sorted the prompts into them.

## Gaps (the skill does not say)

7. **No page count in the content.** The skill says to ask. The content source said "198 pages", so that was used. Suggest: say where a page count may be inferred from.
8. **Content that is an app, not text.** Nothing covers interactive content: charts, pickers, 46 selectable trackers, UI help text, emoji. Did: one blank printable page per feature plus the list of options; dropped UI-only wording.
9. **No table component.** Section 9 maps "items with amounts or several fields" to a table list, but section 6 has no table spec (header row, column rules, row height, line weights). Did: 0.75 pt box, 0.5 pt header rule and column rules, writing lines at 7 mm.
10. **No full-width weekly tracker, challenge grid, bingo grid, card or field-line component.** Did: reused the half-width weekly tracker six to a page; quarter-width tiles for 30-day challenges; calendar-style 0.5 pt grids for bingo, doodles and savings.
11. **No cover title size or layout,** and no rule on whether covers and colouring pages keep the header band, footer or page number. Did: 54 pt on two lines, no header on covers, footer kept except on the planner cover.
12. **No leading for body text lists** and no rule for text that is too long for its place. Did: dropped to the 7 pt micro size, then wrapped.
13. **"Bounding shapes" is undefined** for coverage. Did: sum of each motif's axis-aligned bounding box over the content area. Rotating a long motif to 45 degrees inflates this number, so the rule is easy to game.
14. **Stems, handles and rays.** "Every shape is closed" and "at least 4 mm across" rule out a stem or a kite tail. Did: treated them as open inner detail strokes at 0.5 pt, three at most per shape.
15. **Minimum colourable size at header scale.** Header art lives in 40 x 22 mm, so a three-motif cluster leaves parts under 4 mm for almost any multi-part motif. Did: one larger motif plus two single-shape motifs. Suggest: allow a single motif in headers.
16. **Leftover colouring pages.** Rule 4 reserves 19 for 198 pages and gives 12 to months; it does not say where the other 7 go. Did: a neutral "Colouring Pages" section. The neutral motif set (leaves, pebbles, sparks, dots) is thin for seven pages and for mandalas.
17. **Filler split.** "Lined notes, dot notes" does not say how to divide. Did: half and half, lined first.
18. **Weekly items test.** The content has a weekly layout but no dated weekly items, so it is unclear whether undated weekly spreads count as allowed filler. Did: one undated spread, no weekly fillers.
19. **Overlaps.** With no fills allowed, overlapping shapes show through each other. Did: white fill to hide what is behind. Suggest: say white (paper) fill is allowed.
20. **Theme naming clash.** The content has its own monthly themes and holiday items; the skill's motif table wins for art but the skill does not say so. "No alcohol" also does not say whether user text such as an "Alcohol-Free" tracker name is fine. Did: kept user text, drew only skill motifs.
21. **Export tooling is unspecified.** The skill says SVG paths but not how to reach a PDF with embedded fonts, links and greyscale only. Did: paths in Python, drawn with ReportLab. The A5 and Letter copies lose internal links and are over three times larger, because they are made by scaling pages.
22. **Font sourcing.** No pointer to font files. Did: took OFL builds from the Fontsource npm packages. The Nunito file reports its family as "Nunito ExtraLight" inside the PDF although the weights are Regular and Bold.
23. **Checklist item 11** asks to look at every rendered page. At 198 pages that was sampled (about 60 pages); the rest relies on the automated checks.

## Feedback after the first build

24. **The Quiet Line art style reads as too simple.** The first build followed section 7 (single contour, at most three detail strokes, odd clusters of five, sparse coverage) and the owner's reaction was that it is "not a full colouring planner" and "very simple". The second build breaks those rules on purpose: inner colouring bands in every large motif, dense multi-size packing on colouring pages and covers, true symmetric mandalas, motifs in empty calendar cells. Suggest: add a "full colouring" density level to the skill, with its own coverage ranges (covers about 60 to 70%), permission for symmetry on mandala pages, and a smaller minimum area for filler shapes.
25. **The neutral set cannot make a mandala.** Leaves, pebbles, sparks and dots do not give radial petals. Did: generated petal, scallop and bead rings in code.
