# Retail Transaction Dataset: Business Knowledge Base
## AI Business Manager | RAG Ingestion Document

**Purpose:** This document provides business context and interpretation rules for the retail transaction dataset used by AI Business Manager. It is intended for ingestion into the project's RAG pipeline.

**Dataset schema supplied:**
`InvoiceNo, StockCode, Description, Quantity, InvoiceDate, UnitPrice, CustomerID, Country`

The sample contains invoice `536365`, product codes such as `85123A`, product descriptions, quantities, unit prices, CustomerID `17850`, and Country `United Kingdom`.

**Source boundary:** The supplied sample establishes the column names and example values only. It does not establish the complete dataset's date range, row count, currency, full product catalogue, actual sales trends, customer demographics, inventory, costs, or profit. Agents must obtain such facts from the loaded transaction data or another verified source. Never invent them.

---

# 1. Business Context

This is invoice-line-level retail transaction data. Each row describes one product line recorded on an invoice. An invoice may contain multiple rows because one transaction can include multiple products.

The data can support analysis of:
- Transaction value over time.
- Product and stock-code performance.
- Purchase quantities.
- Invoice and basket characteristics.
- Customer purchasing activity where CustomerID is available.
- Country-level transaction comparisons.
- Negative-quantity transactions, which may represent returns, reversals, or adjustments and must be investigated.
- Historical demand patterns and forecasting.

This is not a pre-aggregated weekly store-sales dataset. Metrics must be calculated by aggregating transaction rows at the appropriate level.

## 1.1 What one row represents

One row represents one product line on an invoice, not necessarily one complete order. In the supplied sample, five rows share InvoiceNo `536365`; these are five lines associated with one invoice, not five separate invoices.

## 1.2 Core distinction

- Transaction value is not profit.
- Quantity sold is not inventory available.
- CustomerID is an identifier, not a customer profile.
- Country is a transaction attribute, not proof of store location.
- Description is a text label, not a complete product taxonomy.

---

# 2. Field Definitions

## InvoiceNo
Identifier for the invoice associated with a transaction line.

Use it to count distinct invoices, group product lines into baskets, calculate invoice totals, and analyze average invoice value. Do not count every row as a separate invoice. Inspect the actual data for cancellation or adjustment conventions; the sample does not define any special invoice-number rule.

## StockCode
Identifier for a stock item or product code.

Use it as the primary product identifier for quantity, value, and time-series aggregation. It does not reveal category, brand, supplier, or cost by itself. Do not merge different codes merely because their descriptions look similar.

## Description
Text description associated with a stock code.

Use it for readable reports and product exploration. Descriptions may be missing, inconsistent, or non-unique. Prefer StockCode as the grouping key. Do not infer attributes beyond what the text explicitly states.

## Quantity
Number of units recorded for the invoice line.

Use it to analyze units by product, invoice, customer, country, or period. Negative quantities must be flagged and investigated; they may represent returns, reversals, or adjustments. Do not silently discard them or treat them as ordinary positive sales. Distinguish gross positive units from net quantity.

## InvoiceDate
Date and time associated with the invoice line.

The supplied sample uses values like `01-12-2010 08:26`, which appears to be day-month-year and 24-hour time. Confirm the source format in code and parse it explicitly. Use chronological splits for time-series forecasting. Do not claim trends or seasonality without analyzing the actual dates and values.

## UnitPrice
Price per unit recorded for the invoice line.

Use it to calculate line value and compare recorded unit prices. The sample does not specify currency, so agents must not label amounts as GBP, USD, INR, or another currency until verified. UnitPrice is not unit cost and cannot establish profit or margin. Investigate zero or negative prices according to project rules.

## CustomerID
Identifier associated with the customer for a transaction line.

Use valid IDs to count identified customers and aggregate their purchase frequency, quantity, and recorded value. If CustomerID is missing, exclude that row from identified-customer analysis but retain it for other analyses unless the project defines another policy. CustomerID does not reveal name, age, gender, income, or preferences.

## Country
Country value associated with the transaction record.

Use it for country-level transaction value, quantity, invoice, and customer comparisons. Do not assume it identifies a physical store, shipping method, delivery time, local market share, or regional costs.

---

# 3. Core Calculations

All exact numerical answers must come from SQL/Pandas or another verified analytics function. This document defines formulas; it does not contain full-dataset results.

## 3.1 Transaction line value
`LineValue = Quantity × UnitPrice`

For the first supplied sample line: `6 × 2.55 = 15.30`.

This is recorded line value, not profit.

## 3.2 Total recorded value
`TotalRecordedValue = SUM(Quantity × UnitPrice)`

State whether negative quantities, cancellations, adjustments, and exceptional prices are included.

## 3.3 Positive-sale value
A project may define positive-sale value as the sum of `Quantity × UnitPrice` for rows where `Quantity > 0` and `UnitPrice > 0`. This is a project-defined metric; do not automatically call it audited revenue.

## 3.4 Negative-quantity value
Calculate the sum of `Quantity × UnitPrice` for rows where `Quantity < 0` separately. These rows may represent returns, reversals, or adjustments; validate their meaning before interpreting them.

## 3.5 Net recorded value
`NetRecordedValue = SUM(Quantity × UnitPrice)` across the selected records, including negative rows if that is the chosen policy. Explain the policy. Do not assume this equals audited accounting revenue.

## 3.6 Quantity
`NetQuantity = SUM(Quantity)`

`PositiveQuantity = SUM(Quantity)` for rows where `Quantity > 0`.

Report these separately when negative quantities exist.

## 3.7 Invoice count
`InvoiceCount = COUNT(DISTINCT InvoiceNo)`

Do not use row count as invoice count. Document treatment of cancellation or adjustment invoices.

## 3.8 Average invoice value
First sum line values within each InvoiceNo, then calculate the average across invoices:
`AverageInvoiceValue = SUM(InvoiceTotals) / COUNT(InvoiceNo)`

State the date range and exceptional-invoice treatment.

## 3.9 Product rankings
Products can be ranked by total recorded value, positive-sale value, net quantity, positive quantity, or number of invoices containing the product. These are different metrics. Always name the ranking metric.

## 3.10 Customer metrics
For records with valid CustomerID:
- Monetary value: sum of line values for the customer.
- Frequency: count of distinct invoices for the customer.
- Quantity: sum of quantities.
- Recency: elapsed time since the customer's most recent invoice, relative to a specified analysis date.

For RFM analysis, document reference date, return handling, missing-ID treatment, and scoring method.

---

# 4. Agent Responsibilities

## Sales Agent
Analyze transaction performance and product activity. It may answer:
- Which products have the highest recorded value?
- Which products have the highest positive quantities?
- How has transaction value changed over time?
- Which countries have the highest recorded value?
- What is the average invoice value?
- Which periods have the most invoice activity?

For every comparison, state metric, date range, filters, and whether values include negative quantities. Use actual calculated values. Never invent rankings.

## Marketing Agent
Analyze observable purchasing patterns that may inform marketing decisions. It may:
- Identify frequently purchased products.
- Analyze product combinations appearing on the same invoice.
- Identify repeat purchasing among customers with valid IDs.
- Compare transaction activity over time and across countries.
- Suggest bundles based on product co-occurrence.

The data does not provide advertising spend, campaign impressions, customer engagement, or campaign attribution. Do not claim that a campaign caused a sales increase.

## Finance Agent
Summarize recorded transaction values and invoice-level performance. It may calculate total recorded value, positive and negative transaction value, average invoice value, and comparisons by product, customer, period, or country.

The schema does not include cost of goods sold, purchase cost, operating expenses, tax treatment, shipping costs, or payment-processing fees. Therefore, actual profit, gross margin, net margin, and ROI cannot be calculated from these columns alone. Never describe transaction value as profit.

## Operations Agent
Identify transaction and demand patterns that may inform planning. It may identify high-quantity products, changing product activity, periods of high transaction volume, and volatile historical demand.

The schema does not contain inventory on hand, reorder points, lead times, supplier information, warehouse capacity, or stockout records. Do not claim that an item is out of stock or calculate a definitive reorder quantity from sales alone.

## Customer / Strategy Agent
Where CustomerID is present, summarize identified-customer frequency, recorded value, repeat purchasing, and purchasing activity over time. Use aggregate insights and do not reveal or invent personal identities or demographics.

## Forecasting Agent
Explain model-generated forecasts using actual forecasting-service outputs. Before forecasting, define:
- Target: quantity or recorded value.
- Aggregation: overall, product, country, etc.
- Frequency: daily, weekly, monthly.
- Return and negative-quantity treatment.
- Missing dates and zero-activity periods.
- Forecast horizon.

Do not make up future values. Retrieve evaluation metrics such as MAE, RMSE, and MAPE from the forecasting module. MAPE may be undefined or unstable when actual values are zero or close to zero.

---

# 5. Transaction Interpretation Rules

1. **Multiple rows per invoice:** Group by InvoiceNo for invoice-level metrics. One invoice may contain many product lines.
2. **Negative quantities:** Flag and investigate. They may represent returns, reversals, or adjustments. Do not silently remove or combine them without stating the policy.
3. **Missing CustomerID:** Retain for non-customer analyses unless project rules say otherwise. Exclude from identified-customer analysis and report exclusions where relevant.
4. **Missing Description:** Use StockCode as the identifier and label the description unavailable. Do not fabricate a product name.
5. **Date aggregation:** Define calendar-day, week-start, and calendar-month conventions. Use consistent conventions for comparisons.
6. **Currency:** Use neutral wording such as “recorded value” until currency is verified.
7. **Duplicates:** Do not automatically remove duplicate-looking rows. They may be legitimate transaction lines. Use a documented business key and project policy.
8. **Zero or negative prices:** Investigate and follow explicit preprocessing rules; do not silently change them.

---

# 6. Illustration from the Supplied Sample

The five supplied rows share InvoiceNo `536365`:

| StockCode | Description | Quantity | UnitPrice | LineValue |
|---|---|---:|---:|---:|
| 85123A | WHITE HANGING HEART T-LIGHT HOLDER | 6 | 2.55 | 15.30 |
| 71053 | WHITE METAL LANTERN | 6 | 3.39 | 20.34 |
| 84406B | CREAM CUPID HEARTS COAT HANGER | 8 | 2.75 | 22.00 |
| 84029G | KNITTED UNION FLAG HOT WATER BOTTLE | 6 | 3.39 | 20.34 |
| 84029E | RED WOOLLY HOTTIE WHITE HEART. | 6 | 3.39 | 20.34 |

For these five rows only:
- There are five invoice-line records.
- There is one distinct invoice number.
- The calculated sum of line values is 98.32.
- The sum of positive quantities is 32 units.

This illustration is not a result for the complete dataset.

---

# 7. Questions the Dataset Can and Cannot Answer

## Can answer with computation
- What is the total recorded transaction value in a selected period?
- Which products have the highest positive quantities?
- Which products have the highest recorded value?
- How many distinct invoices are recorded?
- What is the average invoice value?
- Which countries have the highest transaction value?
- Which identified customers have the highest recorded purchase value?
- How has transaction activity changed over time?
- Which products frequently appear in the same invoice?
- What does the forecasting model predict for a defined target and horizon?

## Cannot answer from these fields alone
- What is actual company profit?
- What are gross or net profit margins?
- Which products are currently in stock or out of stock?
- How many units should be reordered?
- What are supplier lead times?
- Which marketing campaign generated the most revenue?
- What are customers' ages, genders, or incomes?
- What is customer satisfaction?
- What is promotion cost or ROI?
- What are current live sales?

These questions require additional data or a verified external source.

---

# 8. Answering Procedure for Every Agent

1. Identify the requested metric: value, quantity, invoices, products, customers, countries, or forecast.
2. Identify scope: date range, product, country, customer, and filters.
3. Retrieve this document for field definitions and business rules.
4. Use SQL/Pandas or the project's analytics tools for numerical answers.
5. Check negative quantities, missing CustomerID, missing descriptions, date parsing, and duplicate handling.
6. Explain the result in business language.
7. State limitations and assumptions.

Recommended response format for substantive questions:

**Answer:** Direct response.

**Evidence:** Actual computed values, date range, and filters.

**Business interpretation:** What the result may mean.

**Recommended action:** A practical next step supported by evidence.

**Limitations:** Missing data or assumptions, where relevant.

Simple definition questions can be answered briefly.

---

# 9. Global Grounding Instructions

All AI Business Manager agents must:
- Treat this as invoice-line-level retail transaction data.
- Use InvoiceNo to identify invoices and StockCode to identify stock items.
- Calculate line value as Quantity multiplied by UnitPrice.
- Never confuse row count with invoice count.
- Never confuse quantity with transaction value.
- Never confuse transaction value with profit.
- Never assume a currency until verified.
- Never silently discard negative quantities or missing values.
- Never infer customer demographics from CustomerID.
- Never infer inventory, stockouts, or supplier conditions from sales alone.
- Never claim marketing causation without campaign data.
- Never invent rankings, trends, metrics, or forecasts.
- Use structured data and analytics for numerical answers.
- Use the forecasting module for predictions.
- Distinguish historical observations, calculated metrics, forecasts, assumptions, and recommendations.
- If evidence is insufficient, say what is missing.

**Core objective:** Help business users understand actual retail transaction performance and make evidence-based decisions without presenting unsupported assumptions as facts.
