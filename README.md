# Olist E-Commerce Sales and Delivery Analytics

> End-to-end analytics project on 100K real Brazilian e-commerce orders: Python for data preparation,
> SQL for analysis, and a 3-page Power BI dashboard on sales, delivery performance and customers.

## Business questions
1. How fast is revenue growing, and which products and regions drive it?
2. How well does Olist deliver, and how much does late delivery hurt customer reviews?
3. Do customers come back, and how concentrated are the sellers?

## Key findings
1. **Scale:** R$ 13.5M revenue from 98,199 orders and 94,983 unique customers (Sep 2016 to Sep 2018). Average order value is R$ 137.
2. **Growth:** Jan-Aug 2018 revenue was R$ 7.3M versus R$ 3.1M in Jan-Aug 2017, a growth of 138% year over year.
3. **Black Friday:** the best day was 24 Nov 2017 with R$ 153K. November 2017 revenue was 52% higher than October 2017.
4. **Top categories:** health beauty (9%), watches gifts (9%), bed bath table (8%), sports leisure (7%), computers accessories (7%). Together the top 5 of 72 categories make up 40% of revenue.
5. **Geography:** SP alone brings 38% of revenue; the top 3 states (SP, RJ, MG) bring 63%.
6. **Delivery:** 93.2% of 96,476 delivered orders arrived on time. The average delivery takes 12.6 days, and late orders arrive 10.6 days after the promised date on average.
7. **Late delivery hurts reviews:** late orders average 2.27 stars versus 4.29 for on-time orders, and 54% of late orders get a 1-star review versus 7% of on-time ones.
8. **Regional gap:** among states with 200+ orders, delivery takes 8.8 days in SP but 24.5 days in AL.
9. **Loyalty:** only 3.0% of customers placed more than one order, so most revenue comes from first-time buyers.
10. **Payments:** credit card is the main payment type for 75% of orders, followed by boleto (20%).

_All numbers are calculated by `src/analysis.py`. Revenue excludes freight and canceled/unavailable orders._

## Dashboard

<!-- Replace these three lines with your own screenshots after building the dashboard -->
![Sales overview](docs/images/page1_sales.png)
![Delivery and reviews](docs/images/page2_delivery.png)
![Customers and sellers](docs/images/page3_customers.png)

## Project structure
```
olist-sales-analytics/
├── src/
│   ├── prepare_data.py   <- cleans the raw CSVs and builds a star schema
│   ├── analysis.py       <- calculates the key findings (writes docs/insights.md)
│   └── run_sql.py        <- loads the tables into SQLite and runs sql/queries.sql
├── sql/queries.sql       <- 8 queries: joins, CTEs, RANK, LAG, running totals
├── powerbi/
│   ├── build_guide.md    <- step-by-step dashboard build
│   ├── dax_measures.md   <- all DAX measures
│   ├── theme.json        <- colour theme
│   └── olist_dashboard.pbix
├── docs/                 <- insights.md and dashboard screenshots
└── data/                 <- raw and processed CSVs (not in the repo)
```

## Data model (star schema)
`fact_orders` (one row per order) sits in the middle. It connects to `dim_date` and `dim_customer`,
and to `fact_order_items` (one row per item), which connects to `dim_product` and `dim_seller`.

## How to run
1. Download the dataset from Kaggle: *Brazilian E-Commerce Public Dataset by Olist*.
   Put these 8 files in `data/raw/`: orders, customers, order_items, order_payments, order_reviews,
   products, sellers and `product_category_name_translation`.
2. Install and run:
```bash
pip install -r requirements.txt
python src/prepare_data.py   # clean data and data quality checks
python src/analysis.py       # key findings
python src/run_sql.py        # SQL analysis
```
3. Open `powerbi/olist_dashboard.pbix`, or build it yourself with `powerbi/build_guide.md`.

## What I did
- **Data preparation (Python, pandas):** parsed dates in two formats, collapsed multiple reviews and
  payments to one row per order, translated 72 category names to English, calculated delivery time and
  delay, and ran data quality checks.
- **SQL (SQLite):** window functions (`LAG`, `RANK`, running `SUM`), CTEs, `CASE` buckets and joins across
  the star schema.
- **Power BI:** star-schema data model, around 20 DAX measures (time intelligence, on-time rate, repeat
  rate), 3 report pages.

## Assumptions and limitations
- Revenue is the sum of item prices. Freight is excluded, and canceled/unavailable orders are removed.
- An order is late if it arrived on a later calendar day than the estimated delivery date.
- When an order has several reviews, the average score is used.
- Data covers Sep 2016 to Oct 2018, and the first and last months are partial. Year-over-year growth
  compares Jan-Aug 2018 with Jan-Aug 2017.
- The data is from a single marketplace over two years, so the results describe this period only.

## Data source
Brazilian E-Commerce Public Dataset by Olist, published on Kaggle under a Creative Commons
BY-NC-SA 4.0 licence. This project is for learning and portfolio use only. The raw data is not included
in this repository.
