# DAX measures

Create a blank table called `_Measures` (Home > Enter data, then delete the dummy column) and
add every measure below to it. Names are exact so the guide and visuals match.

**Before you start:** the model must have these relationships (see `build_guide.md`, step 4) and
`dim_date` must be marked as a date table. Every measure uses `fact_orders[is_valid_sale] = 1`,
which removes canceled and unavailable orders.

## Sales

```dax
Revenue =
CALCULATE ( SUM ( fact_order_items[price] ), fact_orders[is_valid_sale] = 1 )

Freight =
CALCULATE ( SUM ( fact_order_items[freight_value] ), fact_orders[is_valid_sale] = 1 )

Orders =
CALCULATE ( DISTINCTCOUNT ( fact_order_items[order_id] ), fact_orders[is_valid_sale] = 1 )

Avg Order Value =
DIVIDE ( [Revenue], [Orders] )

Customers =
CALCULATE (
    DISTINCTCOUNT ( fact_orders[customer_unique_id] ),
    fact_orders[is_valid_sale] = 1,
    fact_orders[item_count] > 0
)
```

## Time intelligence

```dax
Revenue LY =
CALCULATE ( [Revenue], SAMEPERIODLASTYEAR ( dim_date[date] ) )

Revenue YoY % =
DIVIDE ( [Revenue] - [Revenue LY], [Revenue LY] )

Revenue Prev Month =
CALCULATE ( [Revenue], DATEADD ( dim_date[date], -1, MONTH ) )

Revenue MoM % =
DIVIDE ( [Revenue] - [Revenue Prev Month], [Revenue Prev Month] )

Revenue Share % =
DIVIDE ( [Revenue], CALCULATE ( [Revenue], ALLSELECTED () ) )
```

## Delivery and reviews (order level, from `fact_orders`)

```dax
Delivered Orders =
CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[is_late] IN { 0, 1 } )

Late Orders =
CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[is_late] = 1 )

On-Time % =
DIVIDE ( [Delivered Orders] - [Late Orders], [Delivered Orders] )

Avg Delivery Days =
CALCULATE ( AVERAGE ( fact_orders[delivery_days] ), fact_orders[is_delivered] = 1 )

Avg Delay When Late =
CALCULATE ( AVERAGE ( fact_orders[delay_days] ), fact_orders[is_late] = 1 )

Avg Review =
AVERAGE ( fact_orders[review_score] )

1-Star Review % =
DIVIDE (
    CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[review_score] <= 1.5 ),
    CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[review_score] <> BLANK () )
)
```

## Customers

```dax
Repeat Customers =
COUNTROWS (
    FILTER (
        VALUES ( fact_orders[customer_unique_id] ),
        CALCULATE (
            DISTINCTCOUNT ( fact_orders[order_id] ),
            fact_orders[is_valid_sale] = 1
        ) > 1
    )
)

Repeat Rate % =
DIVIDE ( [Repeat Customers], [Customers] )
```

## Calculated column (add it to `fact_orders`)

Used for the "reviews vs delivery time" chart.

```dax
Arrival Bucket =
SWITCH (
    TRUE (),
    ISBLANK ( fact_orders[delay_days] ), BLANK (),
    fact_orders[delay_days] <= -10, "1) 10+ days early",
    fact_orders[delay_days] <= -1,  "2) 1-9 days early",
    fact_orders[delay_days] = 0,    "3) on the day",
    fact_orders[delay_days] <= 5,   "4) 1-5 days late",
    "5) 6+ days late"
)
```

## How to check your measures

With no filters applied, your cards must match `docs/insights.md`:

| Measure | Expected value |
|---|---|
| Revenue | about R$ 13.5M |
| Orders | 98,199 |
| Avg Order Value | about R$ 137 |
| Customers | 94,983 |
| On-Time % | 93.2% (delivered orders only) |
| Avg Delivery Days | 12.6 |
| Repeat Rate % | about 3% |

If a number is different, the usual cause is a missing relationship or a wrong column type.

## Things to know for the interview

- `Orders` counts from `fact_order_items`, so it still works when you slice by product category
  (a product filter flows to items but not to `fact_orders`).
- `Customers` and the delivery measures read `fact_orders`, so a category slicer does not filter them.
- `DIVIDE` returns blank instead of an error when the denominator is zero.
- `ALLSELECTED()` keeps the filters from slicers but ignores the filters from the visual itself,
  which is why `Revenue Share %` adds up to 100% inside a chart.
