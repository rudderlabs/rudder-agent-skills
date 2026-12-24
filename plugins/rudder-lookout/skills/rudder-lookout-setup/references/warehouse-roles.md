# Least-privilege warehouse roles for RudderStack Lookout

Use these minimal SQL and IAM templates to provision dedicated service identities for Lookout. These steps create users, service accounts, roles, and grants. Show the SQL, command, or console steps to the user and wait for a clear yes before running any of it, even when a warehouse or cloud connection is available. Start with the strictly read-only section for chat, dashboards, and audience sizing. Add the optional sync-state section only when activating audiences to downstream destinations through Reverse ETL.

Before testing any connection behind a firewall or IP allowlist, allow the Lookout IP addresses (current list: https://www.rudderstack.com/docs/activate/lookout/integrations/warehouses/#allow-lookout-to-reach-your-warehouse):

- `3.216.35.97`
- `34.198.90.241`
- `54.147.40.62`

If you activate audiences, also allow the regional RudderStack Reverse ETL IPs listed at https://www.rudderstack.com/docs/get-started/introduction/faq/#which-rudderstack-ips-should-i-allowlist.

---

## Snowflake

Run as `ACCOUNTADMIN` (or a delegated security and sysadmin role). Replace placeholder names before running.

### 1. Read-only role and isolated compute (chat, dashboards, audience sizing)

```sql
-- Dedicated auto-suspending virtual warehouse for bursty Lookout queries
CREATE WAREHOUSE IF NOT EXISTS LOOKOUT_WH
  WAREHOUSE_SIZE = 'XSMALL'
  AUTO_SUSPEND = 300
  AUTO_RESUME = TRUE
  INITIALLY_SUSPENDED = TRUE;

CREATE ROLE IF NOT EXISTS LOOKOUT_ROLE;

-- Prefer RSA key-pair authentication for service users
CREATE USER IF NOT EXISTS LOOKOUT_SVC
  TYPE = SERVICE
  DEFAULT_ROLE = LOOKOUT_ROLE
  DEFAULT_WAREHOUSE = LOOKOUT_WH
  RSA_PUBLIC_KEY = '<MIIBIjANBgkqhkiG9w0B...>';

GRANT ROLE LOOKOUT_ROLE TO USER LOOKOUT_SVC;

-- Scope USAGE and SELECT strictly to curated analytics schemas
GRANT USAGE ON WAREHOUSE LOOKOUT_WH TO ROLE LOOKOUT_ROLE;
GRANT USAGE ON DATABASE ANALYTICS_DB TO ROLE LOOKOUT_ROLE;
GRANT USAGE ON SCHEMA ANALYTICS_DB.MARTS TO ROLE LOOKOUT_ROLE;
GRANT SELECT ON ALL TABLES IN SCHEMA ANALYTICS_DB.MARTS TO ROLE LOOKOUT_ROLE;
GRANT SELECT ON FUTURE TABLES IN SCHEMA ANALYTICS_DB.MARTS TO ROLE LOOKOUT_ROLE;
GRANT SELECT ON ALL VIEWS IN SCHEMA ANALYTICS_DB.MARTS TO ROLE LOOKOUT_ROLE;
GRANT SELECT ON FUTURE VIEWS IN SCHEMA ANALYTICS_DB.MARTS TO ROLE LOOKOUT_ROLE;
```

### 2. Optional: Reverse ETL sync-state schema (required only for audience activation)

Lookout activations run on RudderStack Reverse ETL using the same Snowflake user. Reverse ETL writes sync state, snapshots, and failure tables into `_RUDDERSTACK`. Do not rename `_RUDDERSTACK`.

```sql
CREATE SCHEMA IF NOT EXISTS ANALYTICS_DB._RUDDERSTACK;
GRANT ALL PRIVILEGES ON SCHEMA ANALYTICS_DB._RUDDERSTACK TO ROLE LOOKOUT_ROLE;
```

Note on Snowflake network policies: attach both the Lookout IP addresses and your regional RudderStack Reverse ETL IPs to the network rule covering `LOOKOUT_SVC`.

---

## BigQuery

Replace `<PROJECT_ID>`, `<ANALYTICS_DATASET>`, and `<LOCATION>` (for example, `US` or `EU`).

### 1. Read-only service account (chat, dashboards, audience sizing)

Create a dedicated service account (for example, `lookout-readonly@<PROJECT_ID>.iam.gserviceaccount.com`) and grant:

- Project-level role: `roles/bigquery.jobUser` (allows running query jobs only).
- Dataset-level role on `<ANALYTICS_DATASET>` only: `roles/bigquery.dataViewer` (read-only access to tables and views inside the chosen analytics datasets, not the entire project).

### 2. Optional: Reverse ETL sync-state dataset (required only for audience activation)

Reverse ETL stores sync state in a dedicated BigQuery dataset named `rudderstack_` in the exact same BigQuery location as your source tables. Do not rename `rudderstack_`.

```sql
CREATE SCHEMA IF NOT EXISTS `<PROJECT_ID>.rudderstack_`
OPTIONS (location = '<LOCATION>');

-- Grant write access ONLY on the sync-state dataset
GRANT `roles/bigquery.dataEditor`
ON SCHEMA `<PROJECT_ID>.rudderstack_`
TO 'serviceAccount:lookout-readonly@<PROJECT_ID>.iam.gserviceaccount.com';
```

Verify the grants at the right level. On the project `<PROJECT_ID>`, the service account needs only `bigquery.jobs.create`, which `roles/bigquery.jobUser` gives. Audience activation also needs `bigquery.jobs.list`, which that role does not include: add it with a small custom role that holds only this permission, not with a wider predefined role. On `<ANALYTICS_DATASET>` only, it needs the read permissions: `bigquery.datasets.get`, `bigquery.tables.get`, `bigquery.tables.getData`, and `bigquery.tables.list`. Do not grant the read permissions on the project, because that opens every dataset to Lookout. Keep `bigquery.tables.create`, `bigquery.tables.update`, `bigquery.tables.updateData`, and `bigquery.tables.delete` to the `rudderstack_` dataset.

---

## Databricks Unity Catalog

Prefer **M2M OAuth** with a dedicated Databricks service principal over a Personal Access Token, and connect to a dedicated **SQL Warehouse** with auto-stop enabled. Replace `main`, `marketing_marts`, and `lookout-service-principal`.

### 1. Read-only catalog grants (chat, dashboards, audience sizing, and Metric Views)

```sql
GRANT USE CATALOG ON CATALOG main TO `lookout-service-principal`;
GRANT USE SCHEMA ON SCHEMA main.marketing_marts TO `lookout-service-principal`;
GRANT SELECT ON SCHEMA main.marketing_marts TO `lookout-service-principal`;
```

To use **Databricks Unity Catalog Metric Views** in Lookout:

- Set the **Catalog** field (`main`) explicitly on the Databricks warehouse connection in Lookout.
- Author Metric Views with `version: 1.1` YAML so Lookout reads governed `comment`, `display_name`, and `synonyms` (no additional privilege beyond `USE CATALOG`, `USE SCHEMA`, and `SELECT` is required).

### 2. Optional: Reverse ETL sync-state schema (required only for audience activation)

Reverse ETL writes sync state into `_rudderstack`. Do not rename `_rudderstack`.

```sql
CREATE SCHEMA IF NOT EXISTS main._rudderstack;
GRANT ALL PRIVILEGES ON SCHEMA main._rudderstack TO `lookout-service-principal`;
```

If Databricks IP access lists are enabled, allow both the Lookout IP addresses and your regional RudderStack Reverse ETL IPs.
