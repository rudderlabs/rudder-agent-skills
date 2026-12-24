# rudder-lookout

Skills for setting up and operating RudderStack Lookout, the AI analytics and activation agent that lets marketing, growth, lifecycle, and demand-generation teams query warehouse data and activate audiences in plain English without writing SQL or filing analyst tickets.

## What is included

- `rudder-lookout-setup`: guides standalone or existing-organization workspace setup, least-privilege read-only warehouse roles (templates for Snowflake, BigQuery, and Databricks; a docs link for Redshift, PostgreSQL, and ClickHouse), Context Hub configuration (GitHub, dbt, LookML, Cube, and Databricks Unity Catalog Metric Views), and Lookout MCP access for Claude, ChatGPT, and other external AI tools.
- `rudder-lookout-audiences`: guides plain-English audience creation, AI Insights refinement, sizing, activation across all ten generally available destinations, mirror vs. upsert sync rules, the Reverse ETL sync-state schema (`_RUDDERSTACK`, `rudderstack_`, `_rudderstack`), PII/PHI column masking, and two-layer roles and permissions.

## Install

```text
/plugin marketplace add rudderlabs/rudder-agent-skills
/plugin install rudder-lookout@rudder-agent-skills
```

## Data handling

This plugin ships Markdown skills and SQL reference templates only. It stores no credentials and sends no data. Lookout connects directly to your warehouse using the service identity you provision. Chat, dashboards, and audience sizing only read. Activating an audience writes sync state to one dedicated schema. Lookout respects RudderStack Access Management roles, permissions, and PII/PHI column masking rules.

## Links

- Lookout overview: https://www.rudderstack.com/docs/activate/lookout/
- Quickstart: https://www.rudderstack.com/docs/activate/lookout/get-started/quickstart/
- Warehouses: https://www.rudderstack.com/docs/activate/lookout/integrations/warehouses/
- Audiences and activation: https://www.rudderstack.com/docs/activate/lookout/audiences/
- Lookout MCP: https://www.rudderstack.com/docs/activate/lookout/integrations/external-mcp/
- Repository: https://github.com/rudderlabs/rudder-agent-skills
- License: MIT
