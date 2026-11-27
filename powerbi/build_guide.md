# Power BI build guide (about 2 hours)

Power BI Desktop is free and runs on Windows. Install it from the Microsoft Store.
Do the steps in order and keep the `.pbix` file inside the `powerbi/` folder.

## 1. Prepare the data
```
python src/prepare_data.py
```
This creates six clean CSV files in `data/processed/`.

## 2. Load the six tables
Home > Get data > Text/CSV, then load all six files from `data/processed/`:
`fact_orders`, `fact_order_items`, `dim_customer`, `dim_product`, `dim_seller`, `dim_date`.

Click **Transform data** and check the column types:

| Table | Column | Type |
|---|---|---|
| fact_orders | purchase_date | Date |
| fact_orders | purchase_ts, approved_ts, carrier_ts, delivered_ts, estimated_ts | Date/Time |
| fact_orders | is_delivered, is_late, is_valid_sale, item_count | Whole number |
| fact_orders | delivery_days, delay_days, review_score, payment_total | Decimal number |
| fact_order_items | price, freight_value | Fixed decimal number |
| dim_date | date | Date |

Click **Close & Apply**.

## 3. Mark the date table
Select `dim_date`, then Table tools > **Mark as date table**, and choose the `date` column.
Time intelligence measures (year over year, month over month) need this.

## 4. Build the data model (Model view)
Create these relationships by dragging the key column from one table to the other.
All are many-to-one with a **single** filter direction (arrow pointing at the "many" side).

| From (one side) | To (many side) |
|---|---|
| dim_date[date] | fact_orders[purchase_date] |
| dim_customer[customer_id] | fact_orders[customer_id] |
| fact_orders[order_id] | fact_order_items[order_id] |
| dim_product[product_id] | fact_order_items[product_id] |
| dim_seller[seller_id] | fact_order_items[seller_id] |

Arrange the tables so the model looks like a star: `fact_orders` in the middle.

## 5. Add the measures
Follow `dax_measures.md`. Then check the numbers against the table at the bottom of that file.

## 6. Apply the theme
View > Themes > Browse for themes > choose `powerbi/theme.json`.

## 7. Build the three pages
Use a 16:9 canvas. Keep the same slicers and layout on each page. Give every chart a clear
title that states the question it answers.

### Page 1: Sales Overview
| Visual | Fields |
|---|---|
| 4 cards | Revenue, Orders, Avg Order Value, Customers |
| Card | Revenue YoY % (set the year slicer to 2018 and note that 2018 is partial) |
| Line chart | X: dim_date[year_month]. Y: Revenue |
| Bar chart (top 10) | Y: dim_product[category]. X: Revenue. Filter: Top N = 10 by Revenue |
| Filled map or bar chart | dim_customer[state], Revenue |
| Slicers | dim_date[year], dim_customer[state] |

### Page 2: Delivery and Reviews
| Visual | Fields |
|---|---|
| 4 cards | On-Time %, Avg Delivery Days, Avg Review, 1-Star Review % |
| Column chart | X: fact_orders[Arrival Bucket]. Y: Avg Review |
| Bar chart | Y: dim_customer[state]. X: Avg Delivery Days (sort descending) |
| Line chart | X: dim_date[year_month]. Y: On-Time % |
| Slicers | dim_date[year], dim_customer[state] |

### Page 3: Customers and Sellers
| Visual | Fields |
|---|---|
| Cards | Customers, Repeat Rate % |
| Donut chart | Legend: fact_orders[payment_type]. Values: Orders |
| Bar chart (top 10) | Y: dim_seller[seller_id]. X: Revenue. Filter: Top N = 10 |
| Bar chart | Y: dim_seller[state]. X: Revenue |
| Slicer | dim_date[year] |

### Add a takeaway on every page
Put one text box on each page with the main insight, taken from `docs/insights.md`. Examples:
- Page 1: "Revenue grew 138% year over year (Jan-Aug), with a peak on Black Friday 2017."
- Page 2: "Late orders average 2.27 stars versus 4.29 for on-time orders."
- Page 3: "Only 3% of customers order twice, and 18% of sellers bring 80% of revenue."

## 8. Finish
1. File > Save as `powerbi/olist_dashboard.pbix`.
2. Take a screenshot of each page and save them in `docs/images/` as `page1_sales.png`,
   `page2_delivery.png`, `page3_customers.png`.
3. Export a PDF: File > Export > Export to PDF.
4. Add the screenshots to the README (the placeholders are marked there).
5. If you move the project, Home > Transform data > Data source settings, and update the file path.
