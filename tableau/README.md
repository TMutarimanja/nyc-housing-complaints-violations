# Tableau dashboard: build guide

These extracts are produced by the last section of [`notebooks/housing_analysis.ipynb`](../notebooks/housing_analysis.ipynb). They're small enough for Tableau Public.

| File | Grain | Use |
|---|---|---|
| `zip_year_summary.csv` | ZIP × year | Map + borough comparison |
| `monthly_complaints_by_category.csv` | month × complaint category | Seasonality line chart |
| `building_risk.csv` | building (3+ units) | Risk-tier bar chart, top-building table |

## Dashboard: "Where should HPD inspect first?"

1. **Map: Class C violations per 1,000 units by ZIP**
   - Data source `zip_year_summary.csv`; set `zip` → Geographic Role → ZIP Code/Postcode.
   - Color: `SUM(class_c) / MAX(housing_units) * 1000`, sequential blue. Filter: `year`.
2. **Risk tiers: complaints today → hazards next year**
   - Data source `building_risk.csv`. Calculated field `Complaints per unit` = `[complaints_2022_2023] / [units]`.
   - Calculated field `Tier`: `IF [complaints_2022_2023] = 0 THEN "None" ELSEIF [Complaints per unit] < 0.25 THEN "Low" ELSEIF [Complaints per unit] < 1 THEN "Medium" ELSEIF [Complaints per unit] < 3 THEN "High" ELSE "Very high" END`
   - Measure: `AVG(IIF([class_c_2024] > 0, 1, 0))`, formatted as a percentage. Expect roughly 4% → 75%.
3. **Seasonality: heat vs everything else**
   - Data source `monthly_complaints_by_category.csv`. Group `major_category` into *Heat/Hot Water* and *Other*; line chart by `date` (month).
4. **Borough filter** applied to all three sheets (Dashboard → Actions → Filter).

Publish: *File → Save to Tableau Public*, then add the link to this repo's README and to your portfolio.
