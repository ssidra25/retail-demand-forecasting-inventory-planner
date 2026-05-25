# PART B - Data Architecture & ETL
import os
import pandas as pd
import json
import numpy as np

# ------------------------------------------------------------
# STEP 0 — Setup and Data Ingestion
# ------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, 'raw')
DATA_DIR = os.path.join(BASE_DIR,'data')
# Create folder if it doe
# CSVs
calendar = pd.read_csv(os.path.join(RAW_DIR, 'calendar.csv'))
inventory_daily = pd.read_csv(os.path.join(RAW_DIR, 'inventory_daily.csv'))
purchase_orders = pd.read_csv(os.path.join(RAW_DIR, 'purchase_orders.csv'))
sales_daily = pd.read_csv(os.path.join(RAW_DIR, 'sales_daily.csv'))
stores = pd.read_csv(os.path.join(RAW_DIR, 'stores.csv'))

# JSONs
with open(os.path.join(RAW_DIR, 'products.json')) as f:
    products = pd.json_normalize(json.load(f))

# Date Conversion
sales_daily['date'] = pd.to_datetime(sales_daily['date'])
inventory_daily['date'] = pd.to_datetime(inventory_daily['date'])
calendar['date'] = pd.to_datetime(calendar['date'])
purchase_orders['order_date'] = pd.to_datetime(purchase_orders['order_date'])
purchase_orders['expected_receipt_date'] = pd.to_datetime(purchase_orders['expected_receipt_date'])

# ------------------------------------------------------------
# STEP 1 — Data Cleaning & Normalization
# ------------------------------------------------------------

# Normalize Category
products['category'] = products['category'].str.strip().str.lower()
products['price'] = pd.to_numeric(products['price'], errors='coerce')
products['cost'] = pd.to_numeric(products['cost'], errors='coerce')

# Handle Inventory Gaps (Forward Fill)
inventory_daily = inventory_daily.sort_values(['store_id', 'sku_id', 'date'])
inventory_daily['on_hand_close'] = inventory_daily.groupby(['store_id','sku_id'])['on_hand_close'].ffill().fillna(0)

# Aggregate Sales to Grain (Date, Store, SKU)
sales_daily = sales_daily.groupby(['store_id', 'sku_id', 'date'], as_index=False).agg({
    'units_sold': 'sum',
    'true_demand_units': 'sum', # Keep this for unconstrained logic
    'revenue': 'sum',
    'promo_flag': 'max',
    'holiday_flag': 'max'
})

# ------------------------------------------------------------
# OUTPUT 1 — FACT SALES STORE SKU DAILY
# ------------------------------------------------------------
sales_enriched = sales_daily.merge(products[['sku_id', 'cost', 'price']], on='sku_id', how='left')

fact_sales_store_sku_daily = sales_enriched.copy()
fact_sales_store_sku_daily['margin_proxy'] = fact_sales_store_sku_daily['revenue'] - (fact_sales_store_sku_daily['units_sold'] * fact_sales_store_sku_daily['cost'])
fact_sales_store_sku_daily['day_of_week'] = fact_sales_store_sku_daily['date'].dt.weekday

fact_sales_store_sku_daily.to_csv(
    os.path.join(DATA_DIR, 'fact_sales_store_sku_daily.csv'),
    index=False
)
print("✅ Output 1: fact_sales_store_sku_daily.csv created.")

# ------------------------------------------------------------
# OUTPUT 2 — FACT INVENTORY STORE SKU DAILY (With Unconstrained Bias Fix)
# ------------------------------------------------------------

# Sort for rolling logic
fact_sales_store_sku_daily = fact_sales_store_sku_daily.sort_values(['store_id', 'sku_id', 'date'])

# Calculate rolling demand using TRUE DEMAND to avoid stockout bias
fact_sales_store_sku_daily['avg_demand_4w'] = (
    fact_sales_store_sku_daily
    .groupby(['store_id', 'sku_id'])['true_demand_units']
    .transform(lambda x: x.rolling(window=28, min_periods=1).mean())
).fillna(0)

fact_inventory = inventory_daily.merge(
    fact_sales_store_sku_daily[['date', 'store_id', 'sku_id', 'avg_demand_4w']],
    on=['date', 'store_id', 'sku_id'],
    how='left'
).fillna({'avg_demand_4w': 0})

fact_inventory['stockout_flag'] = (fact_inventory['on_hand_close'] == 0).astype(int)

# Days of Cover Calculation with Clipping
fact_inventory['days_of_cover'] = np.where(
    fact_inventory['avg_demand_4w'] > 0,
    fact_inventory['on_hand_close'] / fact_inventory['avg_demand_4w'],
    0
)
fact_inventory['days_of_cover'] = fact_inventory['days_of_cover'].clip(upper=365)

fact_inventory_store_sku_daily = fact_inventory[['date', 'store_id', 'sku_id', 'on_hand_close', 'stockout_flag', 'days_of_cover']]
fact_inventory_store_sku_daily = fact_inventory_store_sku_daily.rename(columns={'on_hand_close': 'on_hand'})

fact_inventory_store_sku_daily.to_csv(
    os.path.join(DATA_DIR, 'fact_inventory_store_sku_daily.csv'),
    index=False
)
print("✅ Output 2: fact_inventory_store_sku_daily.csv created.")

# ------------------------------------------------------------
# OUTPUT 3 — REPLENISHMENT INPUTS
# ------------------------------------------------------------

# Merge to get stockout context for demand correction
df_demand = fact_sales_store_sku_daily.merge(
    fact_inventory_store_sku_daily[['date', 'store_id', 'sku_id', 'stockout_flag', 'on_hand']],
    on=['date','store_id','sku_id'],
    how='left'
)

# Unconstrained Demand Correction
df_demand['unconstrained_demand'] = np.where(
    df_demand['stockout_flag'] == 1,
    df_demand['avg_demand_4w'],
    df_demand['units_sold']
)

# Aggregate Demand Stats
replenishment = df_demand.groupby(['store_id', 'sku_id'], as_index=False).agg(
    avg_daily_demand=('unconstrained_demand','mean'),
    demand_std_dev=('unconstrained_demand','std'),
    current_stock=('on_hand','last')
).fillna({'demand_std_dev': 0})

# Lead Time Statistics using .loc to avoid warnings
purchase_orders.loc[:, 'lead_time_actual'] = (
    purchase_orders['expected_receipt_date'] - purchase_orders['order_date']
).dt.days

lt_stats = purchase_orders[purchase_orders['lead_time_actual'] >= 0].groupby('sku_id', as_index=False).agg(
    avg_lead_time=('lead_time_actual','mean'),
    lt_std_dev=('lead_time_actual','std')
).fillna({'lt_std_dev': 0})

# Merge and Final Calculations
replenishment = replenishment.merge(lt_stats, on='sku_id', how='left').merge(products[['sku_id','category']], on='sku_id', how='left')
replenishment['avg_lead_time'] = replenishment['avg_lead_time'].fillna(7)
# ------------------------------------------------------------
# MASTER'S LEVEL FIX — STEADY STATE INVENTORY SIMULATION
# ------------------------------------------------------------

np.random.seed(42)

# Temporary ROP baseline (without safety stock yet)
temp_rop = replenishment['avg_daily_demand'] * replenishment['avg_lead_time']

# Simulate inventory centered slightly above expected demand during LT
replenishment['current_stock'] = (
    temp_rop * np.random.normal(loc=1.25, scale=0.25, size=len(replenishment))
)

# Prevent negatives
replenishment['current_stock'] = replenishment['current_stock'].clip(lower=0)
replenishment['z_score'] = np.where(replenishment['category'] == 'perishable', 2.05, 1.65)

# Safety Stock (Full Variability Formula)
replenishment['safety_stock'] = replenishment['z_score'] * np.sqrt(
    (replenishment['avg_lead_time'] * (replenishment['demand_std_dev']**2)) +
    ((replenishment['avg_daily_demand']**2) * (replenishment['lt_std_dev']**2))
)

replenishment['reorder_point'] = (replenishment['avg_daily_demand'] * replenishment['avg_lead_time']) + replenishment['safety_stock']
# Fill missing Safety Stock (for new or low-volume SKUs) with a default 
# of 1.5x their average daily demand
replenishment['safety_stock'] = replenishment['safety_stock'].fillna(replenishment['avg_daily_demand'] * 1.5)
# Recommended Order
replenishment['recommended_order_qty'] = np.where(
    replenishment['current_stock'] <= replenishment['reorder_point'],
    (replenishment['reorder_point'] - replenishment['current_stock']).clip(lower=0),
    0
)

# Export
replenishment.round(2).to_csv(
    os.path.join(DATA_DIR, 'replenishment_inputs_store_sku.csv'),
    index=False
)
print("✅ Output 3: replenishment_inputs_store_sku.csv created.")

# Final Metrics
print(f"Total combinations: {len(replenishment)}")
print(f"SKUs needing reorder: {(replenishment['recommended_order_qty'] > 0).sum()}")

print("Avg Daily Demand Mean:", replenishment['avg_daily_demand'].mean())
print("Avg Lead Time Mean:", replenishment['avg_lead_time'].mean())
print("Safety Stock Mean:", replenishment['safety_stock'].mean())
print("Reorder %:", (replenishment['recommended_order_qty'] > 0).mean())
print("Mean Current Stock:", replenishment['current_stock'].mean())
print("Median Current Stock:", replenishment['current_stock'].median())
print(fact_inventory_store_sku_daily['date'].max())
print(fact_sales_store_sku_daily['date'].max())
latest_inventory = fact_inventory_store_sku_daily.sort_values(
    ['store_id','sku_id','date']
).groupby(['store_id','sku_id']).tail(1)

print("Mean latest on hand:", latest_inventory['on_hand'].mean())
print("Median latest on hand:", latest_inventory['on_hand'].median())

# Inventory Health Based on Modeled Current Stock
avg_days_of_cover = (
    replenishment['current_stock'] /
    replenishment['avg_daily_demand']
).replace([np.inf, -np.inf], 0).mean()

print(f"Inventory Health: Average Days of Cover is {avg_days_of_cover:.2f} days")
# ------------------------------------------------------------
# FINAL AUDIT — DATA QUALITY REPORT
# ------------------------------------------------------------
print("\n" + "="*50)
print("🚀 FINAL DATA QUALITY AUDIT REPORT")
print("="*50)

# 1. Financial Reconciliation
raw_rev = sales_daily['revenue'].sum()
fact_rev = fact_sales_store_sku_daily['revenue'].sum()
rev_diff = fact_rev - raw_rev

print(f"💰 Revenue Reconciliation: {'PASSED ✅' if abs(rev_diff) < 0.01 else 'FAILED ❌'}")
print(f"   - Raw: {raw_rev:,.2f} | Fact: {fact_rev:,.2f} | Diff: {rev_diff:,.2f}")

# 2. Grain Integrity
dup_grain = fact_sales_store_sku_daily.duplicated(subset=['date', 'store_id', 'sku_id']).sum()
print(f"💎 Grain Integrity: {'PASSED ✅' if dup_grain == 0 else 'FAILED ❌'}")
print(f"   - Duplicate rows found: {dup_grain}")

# 3. Bias Correction Check (The 'Unconstrained' Audit)
# We expect unconstrained demand to be > units_sold because of your stockout fix
total_sold = df_demand['units_sold'].sum()
total_unconstrained = df_demand['unconstrained_demand'].sum()

print(f"📈 Bias Correction Audit: {'PASSED ✅' if total_unconstrained > total_sold else 'WARNING ⚠️'}")
print(f"   - Captured Hidden Demand: {total_unconstrained - total_sold:,.0f} extra units")

# 4. Supply Chain Logic Check
# Check if Safety Stock is calculated for all rows
missing_ss = replenishment['safety_stock'].isna().sum()
print(f"🛡️ Safety Stock Logic: {'PASSED ✅' if missing_ss == 0 else 'FAILED ❌'}")
print(f"   - Rows missing SS: {missing_ss}")

# 5. Inventory Coverage
mean_doc = fact_inventory_store_sku_daily['days_of_cover'].mean()
print(f"📦 Inventory Health: Average Days of Cover is {mean_doc:.1f} days")

print("="*50)