# NYC Housing: Do Tenant Complaints Predict Hazardous Conditions?

**SQL analysis of 5 million+ NYC housing complaint and violation records (2022–2024) to help the city decide where housing inspectors should go first.**

`SQL (SQLite: CTEs, window functions)` · `Python (pandas, matplotlib)` · `Tableau` · `NYC Open Data API`

![Complaints predict violations](images/complaints-predict-violations.png)

## Business question

NYC's Department of Housing Preservation and Development (HPD) receives about 450,000 tenant complaints a year and has a limited number of inspectors. **Can a building's complaint history tell HPD where "immediately hazardous" (Class C) conditions such as no heat, lead paint, or rodents are likely to be found next?**

## Key findings

| | Finding |
|---|---|
| **Complaints are a strong early warning** | Buildings with 3+ complaints per unit in 2022–23 had a **75%** chance of a Class C violation in 2024, vs **4%** for buildings with no complaints: **21× the risk**. Risk rises steadily with every complaint tier. |
| **A few buildings drive most of the problem** | The top **1%** of buildings account for **35%** of all complaints and **35%** of Class C violations; the top 10% account for **83%** and **88%**. |
| **The Bronx stands out** | **176** Class C violations per 1,000 units per year, **4.1×** Manhattan's rate (43). 11 of the 15 worst neighborhoods are in the Bronx (Fordham Heights, Belmont and Tremont lead). |
| **Heat is a third of the workload** | Heat/hot water accounts for **33%** of problems, almost all of them between October and March. Heat complaints close in a median of **3 days**; other complaints take **14 days**, and 10% of them take **85+ days**. |

**Recommendation:** rank buildings by complaints per unit and send proactive inspections to the top tier, about 2,800 buildings, before winter. That targets the 1% of buildings that generate a third of hazardous conditions, rather than inspecting only after each new complaint.

![Borough rates](images/borough-rates.png)
![Heat season](images/heat-season.png)

## Approach

1. **Extract** (`scripts/01_extract.py`): paginated, parallel pulls from the NYC Open Data (Socrata) API: 2.30M complaint-problem records, 2.74M violations, 380k buildings.
2. **Model** (`sql/01_model.sql`): the complaint feed has one row per *problem*, so it's rolled up to 1.40M complaints. A `building_year` fact table joins complaints, violations and unit counts.
3. **Analyze** (`sql/02_analysis.sql`): eight named queries, run from the [notebook](notebooks/housing_analysis.ipynb):
   - rates **per 1,000 units**, so large buildings aren't unfairly flagged
   - a **forward-looking test**: complaints from 2022–23 vs violations in 2024, so the outcome comes after the predictor
   - concentration with `PERCENT_RANK()`, and medians and 90th percentiles of resolution time with window functions
4. **Visualize**: matplotlib charts here, plus Tableau extracts and a [dashboard build guide](tableau/README.md).

Example: the forward-looking risk query.

```sql
WITH history AS (
    SELECT building_id, MAX(units) AS units, SUM(complaints) AS complaints_22_23
    FROM building_year WHERE year IN (2022, 2023) AND units >= 3
    GROUP BY building_id
), outcome AS (
    SELECT building_id, SUM(class_c) AS class_c_2024
    FROM building_year WHERE year = 2024 GROUP BY building_id
)
SELECT CASE WHEN COALESCE(h.complaints_22_23, 0) = 0     THEN '0 none'
            WHEN 1.0 * h.complaints_22_23 / b.units < 1   THEN '1 low/medium'
            ELSE                                               '2 high' END AS tier,
       COUNT(*)                                                       AS buildings,
       ROUND(100.0 * AVG(COALESCE(o.class_c_2024, 0) > 0), 1)         AS pct_with_class_c_2024
FROM building b
LEFT JOIN history h USING (building_id)
LEFT JOIN outcome o USING (building_id)
WHERE b.is_active AND b.units >= 3
GROUP BY tier ORDER BY tier;
```

(The full five-tier version is `complaints_predict_violations` in [`sql/02_analysis.sql`](sql/02_analysis.sql).)

## Run it

```bash
pip install -r requirements.txt
python3 scripts/01_extract.py      # ~10 min, ~750 MB into data/raw/
python3 scripts/02_load.py         # builds data/housing.db (~1 min)
jupyter notebook notebooks/housing_analysis.ipynb
```

## Limitations

- **Correlation, not causation.** Complaints also *trigger* inspections, so some of the link is mechanical. The forward-looking design (2022–23 → 2024) reduces this but doesn't remove it.
- Unit counts come from HPD's building registry; building-years with no unit count (1.8%) are excluded from rates.
- Neighborhood rates use units in buildings that have at least one complaint or violation, which slightly overstates them.
- "Still open" violation shares reflect the status on the download date.

## Data

NYC Open Data, HPD: [Complaints and Problems](https://data.cityofnewyork.us/d/ygpa-z7cr) · [Violations](https://data.cityofnewyork.us/d/wvxf-dwi5) · [Buildings](https://data.cityofnewyork.us/d/kj4p-ruqc)

---
*Tapiwa Mutarimanja · M.S. Data Analytics & Visualization, Yeshiva University*
