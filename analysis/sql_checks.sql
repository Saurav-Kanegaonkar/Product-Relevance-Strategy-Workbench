-- Product relevance model foundation.
-- These checks are written in warehouse-style SQL so the analysis can be translated to Snowflake, Postgres, or SQL Server.

with product_sales as (
  select
    product_id,
    sum(revenue) as revenue_120d,
    sum(orders) as orders_120d,
    sum(sample_requests) as sample_requests_120d,
    avg(conversion_rate) as avg_conversion_rate,
    avg(return_rate) as avg_return_rate
  from sales_daily
  group by product_id
),

quality_risk as (
  select
    product_id,
    count(*) as incident_count,
    sum(case when status <> 'Resolved' then 1 else 0 end) as open_incident_count,
    sum(case when status <> 'Resolved' and severity = 'High' then 1 else 0 end) as high_open_count,
    sum(case when status <> 'Resolved' then affected_rows else 0 end) as affected_rows_open
  from data_quality_incidents
  group by product_id
)

select
  p.product_id,
  p.brand,
  p.category,
  p.region,
  p.primary_touchpoint,
  s.revenue_120d,
  s.orders_120d,
  s.sample_requests_120d,
  q.open_incident_count,
  q.high_open_count
from product_catalog p
left join product_sales s
  on p.product_id = s.product_id
left join quality_risk q
  on p.product_id = q.product_id
order by s.revenue_120d desc;

-- Dashboard grain audit.
select
  product_id,
  count(*) as daily_rows
from sales_daily
group by product_id
having count(*) <> 120;
