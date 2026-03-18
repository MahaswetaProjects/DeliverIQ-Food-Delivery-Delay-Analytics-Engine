# 🍔 Food Delivery Delay Decoder

> **Why does your Swiggy/Zomato order actually get late? — A Data Analytics Deep Dive**

[![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit)](https://streamlit.io)
[![Power BI](https://img.shields.io/badge/Power%20BI-Dashboard-F2C811?logo=powerbi)](https://powerbi.microsoft.com)

---

## Business Question

> *Which factors most strongly predict food delivery delays — and how can platforms use this to set more accurate ETAs and reduce customer churn?*

---

## Key Findings

| Finding | Insight |
|---|---|
| **Overall delay rate** | 52.8% of orders arrive later than promised |
| **Worst condition** | Heavy Rain → 91% delay rate |
| **Worst time slot** | 8–9 PM dinner rush (highest delay rate daily) |
| **Worst zone** | East zone → 13.1 mins avg delay vs 1.8 mins Central |
| **Rating correlation** | Every 10-min delay → ~0.3 star drop in customer rating |
| **Top delay cause** | Traffic (43%) followed by Weather (31%) |

---

## Analysis Layers

1. **EDA** — Dataset overview, distributions, class balance
2. **Time Patterns** — Hourly delay rates, day-of-week analysis, hour×day heatmap
3. **Weather & Traffic** — Impact analysis + statistical significance test
4. **Distance & Zone** — Scatter analysis, zone comparison, distance buckets
5. **Rating Impact** — Delay → customer satisfaction correlation
6. **Correlation Analysis** — Which features drive delay most?
7. **SQL-style Queries** — Real-world data warehouse logic using Pandas
8. **Business Recommendations** — 5 data-backed interventions with impact estimates

---

## Project Structure

```
📦 food-delivery-delay-decoder/
├── 📓 Food_Delivery_Delay_Decoder.ipynb  ← Full analysis notebook
├── 🖥️  app.py                             ← Streamlit dashboard
├── 📊 generate_data.py                  ← Dataset generator (5,000 orders)
├── 📄 README.md
└── 📋 requirements.txt
```

---

## Quick Start

```bash
pip install -r requirements.txt

# Step 1: Generate dataset
python generate_data.py

# Step 2: Run dashboard
streamlit run app.py

# Step 3: Run notebook
jupyter notebook Food_Delivery_Delay_Decoder.ipynb
```

---

## Dataset Features

| Feature | Description |
|---|---|
| `order_datetime` | Order timestamp |
| `zone` | City delivery zone (North/South/East/West/Central) |
| `restaurant_type` | Cloud Kitchen / Fast Food / Cafe / Casual / Fine Dining |
| `weather` | Clear / Light Rain / Foggy / Heavy Rain |
| `traffic_level` | Low / Medium / High / Very High |
| `distance_km` | Delivery distance |
| `estimated_time_mins` | ETA shown to customer |
| `actual_time_mins` | Real delivery time |
| `delay_mins` | Actual − Estimated (positive = late) |
| `is_delayed` | Binary flag (delay > 5 mins) |
| `delay_reason` | Root cause: Weather / Traffic / Restaurant / Partner |
| `customer_rating` | 1–5 star post-delivery rating |

---

## Business Recommendations

1. **Weather-Aware Dynamic ETA** — Add 15-20 min buffer during rain automatically
2. **Peak-Hour Surge Buffer** — Extra 10-min ETA at 7–9 PM every day
3. **East/West Zone Prioritisation** — Deploy more partners in distant zones
4. **Partner Rating Floor** — Route peak-hour orders to 4.0+ rated partners only
5. **Restaurant-Type Prep Buffer** — Fine Dining needs larger ETA padding

---
## Database Layer
- Data stored in a **MySQL database** (`deliveriq.orders`)
- Typed schema with `VARCHAR`, `DECIMAL`, `DATETIME`, `InnoDB` engine
- 7 performance indexes on analytical columns
- Queries use **CTEs, window functions, CASE WHEN, HAVING, subqueries**

## Tech Stack

`Python` · `Pandas` · `NumPy` · `Matplotlib` · `Seaborn` · `Scipy` · `Streamlit` · `Power BI`, `MySQL`


