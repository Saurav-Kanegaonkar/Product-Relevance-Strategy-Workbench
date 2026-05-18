# Data Dictionary

## Product Catalog

- `product_id`: Synthetic product key used across datasets.
- `brand`, `category`, `collection`, `region`: Product hierarchy and commercial reporting dimensions.
- `primary_touchpoint`: Main customer touchpoint for the product.
- `launch_month`: Launch cohort used for relevance and freshness context.
- `price_tier`, `margin_band`: Commercial attributes used in scoring.
- `inventory_readiness`: Modeled readiness score from 0 to 100.
- `target_segment`, `merchant_owner`: Business ownership and customer segment fields.

## Sales Daily

- `revenue`, `orders`, `sample_requests`, `site_views`, `showroom_quotes`, `trade_account_visits`: Modeled daily demand and conversion signals.
- `conversion_rate`: Orders divided by site views.
- `gross_margin_rate`: Product-level margin input.
- `return_rate`: Modeled return or issue rate used as a score penalty.

## Model Outputs

- `relevance_score`: Weighted score combining commercial traction, engagement, readiness, actionability, and quality risk.
- `trust_score`: Product reporting trust after open data quality penalties.
- `decision_lane`: Recommended operating lane for the product.
