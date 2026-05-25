### Part A — Problem Framing
Retail Demand Forecasting & Inventory Replenishment
 ## Executive Summary
This project develops a store-SKU level demand forecasting and inventory replenishment framework designed to reduce stockouts while maintaining disciplined working capital management. Using a 28-day rolling forecasting horizon, the system translates predicted demand into replenishment decisions that optimize service levels and inventory efficiency. The selected North Star metric is Weighted Fill Rate, which measures the proportion of revenue-weighted demand fulfilled from available stock. Supporting KPIs evaluate forecast reliability, operational performance, and financial impact to ensure balanced and sustainable decision-making.

1. Business Objective:

The primary objective of this initiative is to reduce stockouts while controlling inventory holding costs across store-SKU combinations.
This objective is structured around three strategic pillars:
> Service Level Optimization
Maintain high product availability to prevent lost sales and protect customer satisfaction.
> Working Capital Efficiency
Minimize excess inventory to reduce holding costs, markdown exposure, and capital lock-up.
> Operational Discipline
Design a data-driven replenishment system that systematically balances service performance with capital efficiency.

2. North Star Metric — Weighted Fill Rate

> Definition
Weighted Fill Rate measures the percentage of revenue-weighted customer demand fulfilled immediately from available inventory.

> Formula: Weighted Fill Rate = Σ(Revenue fulfilled) / Σ(Revenue Demand)
Where: Revenue Fulfilled = Actual Sales * Unit Price 
Revenue Demand = unconstrain Demand * Unit Price 

> Estimating Unconstrained Demand
Because true demand is partially hidden during stockout periods, unconstrained demand is estimated as: Unconstrained Demand = Actual sales + Estimated Lost Sales

> Justification
Weighted Fill Rate is selected as the North Star metric because it directly captures the financial and operational objective of retail: fulfilling customer demand while prioritizing high-revenue SKUs. Unlike pure forecast accuracy metrics, it reflects realized business impact rather than statistical deviation alone. By revenue-weighting the metric, the framework ensures capital allocation aligns with profitability.

3. Supporting KPIs
To ensure balanced performance monitoring, KPIs are grouped into four categories.

3.1 Forecast Accuracy Metrics
Weighted Absolute Percentage Error (WAPE)

> Formula: WAPE = Σ |Actual - Forecast|/ Σ Actual

> Business Relevance
Provides volume-weighted accuracy and prevents low-volume SKUs from disproportionately influencing results.

Mean Absolute Percentage Error (MAPE)

> Formula: MAPE = 1/n Σ|Actual-Forecast/Actual|*100

> Business Relevance
Evaluates SKU-level forecast precision and supports model diagnostics.

3.2 Service & Availability Metrics

Stockout Rate
> Formula: Stockout Rate = Stockout Days / Total Days
Measures frequency of unmet demand due to zero inventory.

Lost Sales (Revenue Proxy)
> Formula = Lost Sales Value = (Unconstrained Demand - Actual sales) * Unit price
Quantifies revenue leakage due to stockouts.

3.3 Inventory Efficiency Metrics

> Formula: Inventory Turns = Cost of Goods Sold/ Average Inventory Value
Indicates how efficiently inventory is cycled through operations.

Days of Inventory on Hand (DOH)
> Formula: DOH = Average Inventory / Average Daily Demand 
Measures how long current inventory can support forecasted demand.

Overstock Rate
> Formula: Overstock Rate = SKUS With DOH above Threshold / Total SKUs

Thresholds:
 Perishables: DOH > Shelf Life
 Non-perishables: DOH > 30 days
Identifies excess capital tied up in slow-moving items.

3.4 Financial & Operational Metrics
Holding Cost Proxy

> Formula: Holding Cost = Ending Inventory Value * Daily Holding Rate  
Translates excess inventory into monetary impact.

Lead Time Variability
> Formula: Lead Time Variability = Standard Deviation of Actual Lead Time 
Evaluates supplier reliability and operational risk exposure.

4. Integrated Metric Logic

The KPI system is intentionally structured to enforce trade-off discipline:
 a.Forecast accuracy metrics ensure statistical reliability.
 b.Service metrics (Weighted Fill Rate, Stockout Rate) measure customer impact.
 c.Inventory efficiency metrics (DOH, Inventory Turns, Overstock Rate) protect capital productivity.
 d.Financial proxies convert operational outcomes into economic terms.

Together, these metrics prevent unilateral optimization. Improving service at the expense of excessive inventory or reducing inventory at the cost of lost sales is systematically visible and measurable.

5. Scope & Granularity

Forecasting Horizon

 28-day rolling forecast.

 This horizon aligns with typical retail replenishment cycles and purchase order lead times, while remaining operationally actionable.

Granularity
 Store-SKU-Daily level.
 This granularity captures location-specific demand variability and prevents aggregation bias that can mask stockout patterns.

6. Assumptions & Constraints
Assumptions
 a.Historical sales adjusted for stockouts are a valid proxy for demand.
 b.Lead times are relatively stable within the forecast horizon.
 c.Lost sales can be reasonably estimated during stockout periods.

Constraints
 a.The model does not explicitly incorporate external demand shocks (weather, macroeconomic events).
 b.No real-time warehouse-to-store logistics integration.
 c.Promotional uplift modeling is treated separately from baseline demand forecasting.

7. Stakeholder Questions
Capital Allocation
 "How much working capital is tied up in SKUs exceeding optimal DOH thresholds?"

Revenue Opportunity
 "Which 10% of SKUs contribute disproportionately to lost sales value?"

Forecast vs. Vendor Accountability
 "Are stockouts primarily driven by forecast error or supplier lead time variability?"

Promotion Economics
 "Does promotional demand uplift justify incremental holding costs and stockout risk?"

Policy Optimization
 "What safety stock policy is required to achieve a 98% Weighted Fill Rate for high-margin categories without materially increasing holding cost?"

## Define the Grain:
  Grain: 1 Row = 1 Store * 1 SKU * 1 date
  Data Layer Structure:
- raw/: original extracted source files (read-only)
- data/: curated outputs generated by ETL
- etl/: transformation logic

# Final Deck
"Historical stockouts were high (~92%), but only 7–8% of SKUs currently fall below the reorder point due to realistic stock simulation. This demonstrates that the pipeline correctly balances safety stock with current inventory.”

## Project Structure

Capstone Project/
│
├── Analysis/
│   └── analysis.ipynb  
│   Exploratory data analysis and demand pattern investigation.
│
├── Dashboard/
│   └── Dashboard.twbx  
        Dashboard_screenshot.pdf 
│   Tableau dashboard used to visualize inventory health, stockout risk, and replenishment signals.
│
├── Data/
│   ├── fact_inventory_store_sku_daily.csv  
│   ├── fact_sales_store_sku_daily.csv  
│   └── replenishment_inputs_store_sku.csv  
│   Curated datasets generated from the ETL pipeline and used for forecasting and dashboard visualization.
│
├── ETL/
│   └── etl_pipeline.py  
│   Python script that transforms raw source data into analytical datasets used for forecasting and replenishment planning.
│
├── Raw/
│   Original datasets provided for the project before transformation.
│
├── Final Story/
│   └── retail_demand_story.pdf  
│   Final business presentation explaining insights, forecasting strategy, and inventory optimization results.
│
└── README.md  
    Project documentation and instructions.

## How to Run the ETL Pipeline

1. Place the raw datasets inside the **Raw/** folder.

2. Navigate to the ETL directory.

3. Run the pipeline:

python etl/etl_pipeline.py

4. The ETL process performs the following tasks:

- Data cleaning and validation
- Aggregation at Store–SKU–Daily level
- Demand feature engineering
- Safety stock calculation
- Reorder point generation
- Recommended order quantity calculation

5. The processed datasets will be saved in the **Data/** directory.

## Curated Outputs

The ETL pipeline generates three analytical datasets used for forecasting and inventory monitoring.

### 1. fact_inventory_store_sku_daily.csv

Contains daily inventory information.

Key fields:
- date
- store_id
- sku_id
- on_hand
- stockout_flag
- days_of_cover

Used for:
- Stockout rate calculation
- Inventory coverage analysis
- Dashboard inventory monitoring### 2. fact_sales_store_sku_daily.csv

Contains daily sales and demand information.

Key fields:
- date
- store_id
- sku_id
- units_sold
- true_demand_units
- revenue
- promo_flag
- holiday_flag
- cost
- price
- margin_proxy
- day_of_week

Used for:
- Forecasting demand
- Revenue analysis
- Lost sales estimation### 3. replenishment_inputs_store_sku.csv

Contains inventory policy parameters.

Key fields:
- avg_daily_demand
- demand_std_dev
- current_stock
- avg_lead_time
- lt_std_dev
- category
- z_score
- safety_stock
- reorder_point
- recommended_order_qty

Used for:
- Inventory replenishment planning
- Safety stock calculations
- Purchase order recommendations

### 2. fact_sales_store_sku_daily.csv

Contains daily sales and demand information.

Key fields:
- date
- store_id
- sku_id
- units_sold
- true_demand_units
- revenue
- promo_flag
- holiday_flag
- cost
- price
- margin_proxy
- day_of_week

Used for:
- Forecasting demand
- Revenue analysis
- Lost sales estimation

### 3. replenishment_inputs_store_sku.csv

Contains inventory policy parameters.

Key fields:
- avg_daily_demand
- demand_std_dev
- current_stock
- avg_lead_time
- lt_std_dev
- category
- z_score
- safety_stock
- reorder_point
- recommended_order_qty

Used for:
- Inventory replenishment planning
- Safety stock calculations
- Purchase order recommendations

## Dashboard

Visualization is implemented using **Tableau**.

The dashboard provides an interactive monitoring system for:

- Weighted Fill Rate
- Forecast Accuracy
- Stockout Risk
- Overstock Risk
- Actual vs Forecast demand
- Replenishment planning

This allows operational teams to quickly identify inventory risks and prioritize purchase orders.

## How to Open the Dashboard

1. Install **Tableau Desktop** if not already installed.

2. Navigate to the Dashboard folder:

Dashboard/dashboard.twbx

3. Open the file using Tableau Desktop.

4. If prompted, reconnect the data source to the datasets inside the **Data/** folder.

The dashboard will automatically populate all visualizations and KPIs.#   r e t a i l - d e m a n d - f o r e c a s t i n g - i n v e n t o r y - p l a n n e r  
 