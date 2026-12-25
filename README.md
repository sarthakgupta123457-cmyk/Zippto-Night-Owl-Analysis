# Zippto Night Owl – Business & Unit Economics Analysis

## Project summary
Analysis of the midnight–4 AM grocery delivery pilot launched on 28 September 2026 in four cities. This project uses the supplied raw dataset and cost sheet; it does not use fabricated metrics.

## Headline findings
- Clean delivered orders (all 16 weeks): **316,981**
- Night share since launch: **16.89%**
- Night contribution margin/order: **₹-24.36**
- Day contribution margin/order: **₹94.88**
- Night repeat rate: **85.72%**
- Free-delivery night-order lift: **14.85%** (95% bootstrap CI 10.2% to 19.9%)
- CFO recommendation: do not broadly scale until night economics improve.

## Files
- `data/` – supplied raw CSV/JSON files plus cleaned delivered-order extracts.
- `prepare_data.py` – reproducible timestamp normalization, deduplication, city mapping, refund linkage and margin calculation.
- `Zippto_Night_Owl_Analysis.ipynb` – end-to-end notebook.
- `sql_queries.sql` – SQL for the 12 business questions.
- `app.py` – Streamlit dashboard.
- `Zippto_Night_Owl_Analysis_Report.pdf` – full report.
- `CFO_memo.txt` and `CFO_memo.pdf` – decision memo.
- `answer_table.csv` – 12 answers with query logic.
- `data_quality_log.csv` – data-quality before/after log.

## Run locally
```bash
pip install -r requirements.txt
python prepare_data.py
streamlit run app.py
```

## Methodology
- Night = 00:00–03:59 IST.
- Since launch = 28 September 2026 00:00 IST onward.
- Legacy POS `Z` timestamps are UTC; app timestamps without an offset are interpreted as IST.
- Deduplication uses `order_id`, after checking duplicate records normalize to the same IST instant and match on core order fields.
- Refund rows are negative GMV records ending in `-R`; linked to their parent order and assigned to the parent's city and hour band.
- Net revenue = 22% × (GMV − discount − refund GMV) + delivery fee.
- Contribution margin subtracts rider cost by hour, packaging and night store fixed costs. Store-night fixed cost includes all enabled store-nights in the launch period, including zero-order nights; city fixed costs are allocated over that city's night orders.
- Experiment conversion = at least one delivered order since launch. Frequency uses all assigned users, including zero-order users.

## Important caveats
The supplied cost sheet excludes other overheads (payment fees, support, shrinkage, marketing, taxes). The daytime/nighttime customer comparison is descriptive, not causal. The four-week forecast is a linear-trend baseline from eight weekly observations. Treatment frequency lift does not imply profitability.
