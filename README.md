# ECO346-A4-FA24-BED-082

Assignment 4, ECO346 Data Visualization Techniques for Economists, Fall 2026, Section B.
Registration number: FA24-BED-082. Language: Python. All data is read directly from the course repository.

Run: `pip install -r code/requirements.txt`, then `python code/a4_analysis.py 82`.
Figures (SVG) are written to `figures/`. All maps use an Albers equal-area projection (lat1 24, lat2 36, lat0 30, lon0 69).

A household receives foreign remittances if `hh_inc_remit_for > 0`. The file has 19,556 households; 19 have a missing remittance value and are left out of every share (19,537 used).

Focus district: N = 82, k = ((82 - 1) mod 126) + 1 = 82, so the 82nd district in `pslm2019_district_codes.csv` is **Khairpur (dist_code 313)**.

---

## Question 1: District shares and the join

**1.1** Survey-weighted share of households receiving foreign remittances (weight `hhweight`) and the number of households in the file are computed for all **126** PSLM districts.

**1.2** After joining to the map on `dist_code`:
- Map units with a value: **126** (of 133 map units; the other 7 are Azad Jammu and Kashmir, Gilgit-Baltistan and the five unsurveyed Balochistan districts Panjgur, Jhal Magsi, Chagai, Zhob and Musakhel).
- Districts with fewer than 50 households: **7**.
- Districts with a share of exactly zero: **43**.

---

## Question 2: When quantiles break down

**2.1** Five-class quantile breaks (minimum, then the 20th, 40th, 60th, 80th percentile and maximum): **0, 0, 0.77, 3.62, 9.57, 37.68**.

What goes wrong: the minimum and the 20th percentile are both 0, so the first break is repeated and the first class has no width. The cause is ties: 43 of the 126 districts (34%) have a share of exactly 0, which is more than one fifth of the districts, so no break can split them. The classes are no longer equal in size (43, 8, 25, 25, 25 districts), and software that needs unique breaks (R's `cut`, for example) stops with an error.

**2.2** Two maps with the same palette, gray for the seven unsurveyed units (labeled "not surveyed"), and diagonal hatching for the seven districts with fewer than 50 households:

![Own classification and Fisher-Jenks](figures/q2_own_vs_fisher_jenks.svg)

Break values:

| Map | Classes (% of households) | Districts per class |
|---|---|---|
| Own design (zero as its own class) | 0 \| >0 to 2 \| >2 to 5 \| >5 to 10 \| >10 to 37.7 | 43, 21, 17, 20, 25 |
| Fisher-Jenks, 5 classes (upper bounds) | 0 to 2.75 \| to 8.39 \| to 15.84 \| to 25.89 \| to 37.68 | 71, 28, 16, 6, 5 |

**2.3** Defence of my classification: Zero is not a small number: 43 districts (34%) report no recipients, and my first class isolates them. Fisher-Jenks puts 71 districts (56%) into one class from 0 to 2.7, so zero and almost zero look identical, while its top two classes hold only six and five districts. My breaks (2, 5, 10) are round numbers that readers can remember and reuse in other years. Jenks minimises variance for this one sample, so it fits noise too.

---

## Question 3: Province against district

**3.1** Weighted provincial shares from the household file (Islamabad grouped with Punjab):

| Province | Share of households receiving foreign remittances |
|---|---|
| Khyber Pakhtunkhwa | 12.7% |
| Punjab (incl. Islamabad) | 5.6% |
| Sindh | 0.3% |
| Balochistan | 0.4% |

**3.2** Districts (left) and provinces (right) on one common color scale (0 to 38%):

![Province and district maps](figures/q3_province_vs_district.svg)

**3.3** What the province map hides: The province map hides how much districts differ inside a province. Punjab's 5.6% is an average: Gujrat reaches 29.1%, about five times the provincial figure, so Punjab's average misrepresents it. Khyber Pakhtunkhwa's 12.7% likewise hides Hangu at 37.7%. Sindh and Balochistan look uniformly near zero, but most of their districts record zero and the five unsurveyed Balochistan districts are missing from the average.

---

## Question 4: Your focus district (Khairpur)

**4.1** Khairpur: share **0.95%**, **232** households in the file, Fisher-Jenks class **1** (1 = lowest).

**4.2** Does zero mean no household gets money from abroad? No. A zero only says that none of the sampled households in that district reported foreign income; recipients may still exist, particularly where few households were interviewed (the smallest zero district has 26). Khairpur is not a zero district. Its share is 0.95%, based on just 2 recipient households among 232 interviewed (95% interval roughly 0.3% to 3.3%), so the estimate is imprecise and could be higher or lower.

---

## Question 5: Critique and redesign

Three weaknesses of my Fisher-Jenks map (Chapter 7 checklist):
1. **Classification:** 71 of 126 districts (56%) fall in one pale class (0 to 2.75%), so zero and small positive values look the same, while the top two classes hold only 6 and 5 districts.
2. **Sample sizes:** the map shows every share with the same certainty. Small districts (7 are hatched) and large ones get the same color, and no uncertainty is shown. The hatching is also hard to read next to the colors.
3. **Gaps in coverage:** seven units are gray, including five adjacent districts in Balochistan and two regions, so a reader may mistake missing data for low values, and the gray makes the south-west look empty.

The most serious weakness is the second, together with the first: shares are shown as exact when many are noisy. The redesign is an interval plot of all 126 districts:

![Redesign: shares with 95% intervals](figures/q5_redesign_intervals.svg)

**What the redesign shows and gives up:** Fisher-Jenks puts 71 of 126 districts in one pale class, so zero and small values look the same, and a district with 26 interviews looks as solid as one with 250. The redesign plots every district's share with a 95% interval and marks districts with fewer than 50 households. It shows that 22 of the 43 zero districts could have a true share above 5%, that 47 districts have an interval reaching above 10%, and that only the highest districts clearly stand apart from the rest. It gives up geography: you cannot see which districts neighbour each other or the regional pattern, and the interval is approximate because it uses an effective sample size rather than the full survey design.
