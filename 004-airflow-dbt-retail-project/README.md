# Retail Analytics: Airflow + dbt + Soda

An end-to-end analytics pipeline on the [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) dataset: raw invoices land in BigQuery, dbt (via [Cosmos](https://astronomer.github.io/astronomer-cosmos/)) builds a star schema on top, and [Soda](https://www.soda.io/) gates every stage on data-quality checks — so a bad transform fails the DAG instead of quietly reaching a report.

![Architecture](metadata/data_pipeline.png)

## How it works

```
CSV → GCS → raw_invoices (BigQuery)
                  │
                  ▼
            Soda check: source
                  │
                  ▼
   dbt (Cosmos task group): dim_customer, dim_product,
   dim_datetime, fct_invoices
                  │
                  ▼
           Soda check: transform
                  │
                  ▼
   dbt (Cosmos task group): report_customer_invoices,
   report_product_invoices, report_year_invoices
                  │
                  ▼
            Soda check: report
```

![Airflow DAG](metadata/airflow_dag.png)

1. **Load** — `LocalFilesystemToGCSOperator` uploads `include/dataset/online_retail.csv` to GCS; `astro.sql.load_file` loads it into `retail.raw_invoices`.
2. **Check** — a Soda scan validates the raw table against `include/soda/checks/sources/raw_invoices.yml` before anything downstream runs.
3. **Transform** — dbt loads the `country` seed (ISO codes, `include/dbt/seeds/`) and builds a star schema: `dim_customer`, `dim_product`, `dim_datetime`, and `fct_invoices` (see `include/dbt/models/transform/`), run as a native Airflow task group via Cosmos rather than a single opaque `dbt run` step. Sales without a `CustomerID` are kept under one "unknown" customer per country.
4. **Check** — another Soda scan validates the star schema.
5. **Report** — dbt builds three reporting marts: revenue by country, top products by quantity sold, and monthly revenue trend (`include/dbt/models/report/`).
6. **Check** — a final Soda scan validates the reports before the DAG completes.

Each Soda check is a real DAG dependency (`chain(...)` in `dags/retail.py`) — a failed check stops the pipeline instead of just logging a warning.

## Running it

Requires the [Astro CLI](https://www.astronomer.io/docs/astro/cli/overview).

The dataset (~43 MB) is not committed. Download [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) from UCI, export it to CSV and save it as `include/dataset/online_retail.csv`.

```bash
astro dev start
```

Then in the Airflow UI, set a `gcp` connection (Google Cloud service account) and trigger the `retail` DAG. Set your own GCP project ID in `include/dbt/profiles.yml` and `include/dbt/models/sources/sources.yml`, and save the service account key as `include/gcp/service_account.json` (git-ignored).

`include/soda/configuration.yml` is git-ignored too, so create it yourself. Soda Cloud credentials come from the `SODA_API_KEY_ID` / `SODA_API_KEY_SECRET` environment variables (put them in `.env`, which the Astro CLI loads):

```yaml
data_source retail:
  type: bigquery
  connection:
    account_info_json_path: /usr/local/airflow/include/gcp/service_account.json
    auth_scopes:
      - https://www.googleapis.com/auth/bigquery
      - https://www.googleapis.com/auth/cloud-platform
    project_id: your-gcp-project-id
    dataset: retail

soda_cloud:
  host: cloud.soda.io  # US region: cloud.us.soda.io
  api_key_id: ${SODA_API_KEY_ID}
  api_key_secret: ${SODA_API_KEY_SECRET}
```

## Stack

Airflow (Astro Runtime) · Cosmos · dbt (BigQuery) · Soda Core / Soda Cloud · Google Cloud Storage · BigQuery
