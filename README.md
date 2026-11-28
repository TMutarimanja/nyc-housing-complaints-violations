# NYC Housing: Do Tenant Complaints Predict Dangerous Conditions?

I used NYC Open Data to check whether buildings with many tenant complaints are more likely to have serious housing violations later.

**Tools:** SQL (SQLite), Python (pandas, matplotlib), Tableau

![Complaints predict violations](images/complaints-predict-violations.png)

## Why

NYC's housing department gets about 450,000 tenant complaints a year but has a limited number of inspectors. If complaints can predict where dangerous problems (like no heat, lead paint or rodents) will show up, inspectors can go there first.

## What I did

1. Downloaded about 5 million complaint and violation records (2022–2024) from the NYC Open Data API.
2. Loaded them into a SQLite database and joined complaints, violations and building information.
3. Wrote SQL queries to compare each building's complaints in 2022–2023 with its serious violations in 2024.
4. Made charts in Python and a dashboard in Tableau.

## What I found

- Buildings with the most complaints had a **75%** chance of a serious violation the next year. Buildings with no complaints had only **4%**.
- A small number of buildings cause most of the problems: the top 1% of buildings had about a third of all complaints.
- **The Bronx** had the highest rate of serious violations, about 4 times Manhattan's.
- **Heat and hot water** made up a third of all problems, almost all between October and March.

**Suggestion:** inspect the highest-complaint buildings before winter starts, instead of waiting for new complaints.

![Borough rates](images/borough-rates.png)

## Limitations

- This shows a connection, not proof that complaints cause violations. Complaints also lead to inspections, which find more violations.
- A small number of buildings with no unit count (about 2%) were left out.

## Files

- [`sql/`](sql/): database setup and analysis queries
- [`notebooks/housing_analysis.ipynb`](notebooks/housing_analysis.ipynb): analysis and charts
- [`scripts/`](scripts/): download and load the data
- [`tableau/`](tableau/): Tableau dashboard files

**How to run:** `pip install -r requirements.txt`, then run `scripts/01_extract.py` and `scripts/02_load.py`, then open the notebook.

**Data:** NYC Open Data, Housing Preservation and Development: [Complaints](https://data.cityofnewyork.us/d/ygpa-z7cr), [Violations](https://data.cityofnewyork.us/d/wvxf-dwi5), [Buildings](https://data.cityofnewyork.us/d/kj4p-ruqc)

---
*Class project, M.S. Data Analytics & Visualization, Yeshiva University (Spring 2025)*
