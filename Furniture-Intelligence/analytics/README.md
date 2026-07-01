# Analytics Service

Aggregates sales, product, and AI pipeline analytics data.

## Responsibilities
- Nightly batch job that writes to `sales_summary` table
- Real-time event ingestion from `analytics_events` Kafka topic
- Dashboard API endpoints (served via Backend API `/api/v1/analytics`)

## Key Jobs
| Job | Schedule | Description |
|---|---|---|
| `daily_sales_rollup.ts` | `0 1 * * *` (1 AM) | Aggregates yesterday's orders into `sales_summary` |
| `ai_confidence_report.ts` | `0 2 * * *` (2 AM) | Summarises AI confidence score distributions |
| `low_stock_alert.ts` | `*/30 * * * *` | Every 30 min — checks inventory against reorder_point |
| `sitemap_generator.ts` | `0 3 * * *` | Regenerates XML sitemap from all ACTIVE products |
