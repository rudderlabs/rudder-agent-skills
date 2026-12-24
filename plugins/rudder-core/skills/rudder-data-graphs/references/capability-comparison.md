# RETL Audiences vs. Data Graph vs. Lookout Capability Comparison

Use this to frame the architecture choice and upgrade conversation with customers.

## Comparison table

| Capability | RETL Audiences (today) | Data Graph (upgrade) | Lookout (agentic marketer self-serve) |
|------------|------------------------|----------------------|---------------------------------------|
| **Primary user** | Data engineer writing SQL models | Data engineer modeling YAML + marketer clicking Audience Builder | Marketing, lifecycle, and growth teams asking in plain English |
| **Entity sources** | Single table/model per audience | Multiple entities with relationships | Reads warehouse tables, views, and Unity Catalog Metric Views directly |
| **Joins** | Manual SQL in model source | Declarative relationships in YAML | Agent infers joins from schema, Context Hub, and linked GitHub/dbt/LookML/Cube repos |
| **Events** | Not supported | First-class event models with timestamps | Queries event and fact tables directly with natural-language intent |
| **Time windows** | Manual SQL | Built-in recency and window filters | Described in plain language and tuned with AI Insights sliders |
| **Cross-entity filters** | Requires custom model | "Customers whose Account is in tier X" | Plain-English multi-table filters with inspectable generated SQL |
| **Relationship traversal** | Not supported | Navigate entity→entity and entity→event | Dynamic multi-table traversal grounded in Context Hub docs and notes |
| **Schema visibility** | Hidden in SQL | Visual entity map in Audience Builder | Conversational discovery, Context Hub, and PII/PHI column masking |
| **Maintenance** | Edit SQL per audience | Edit graph once, all audiences update | Refresh Context Hub docs automatically on GitHub default-branch pushes |
| **Version control** | Per-audience | Single YAML spec in git | Reads versioned dbt/LookML/Cube repos and saves durable audiences and dashboards |
| **Validation** | Runtime errors | CLI validation before deploy | Live warehouse sizing required before save plus human approval before activation |
| **Activation sync mode** | Mirror only for audience destinations | Mirror only | Mirror mode across 10 GA ad and messaging destinations (writes sync state to `_RUDDERSTACK` on Snowflake, `rudderstack_` on BigQuery, `_rudderstack` on Databricks, Redshift, and PostgreSQL) |

## Decision rule: Data Graph vs. Lookout

Route to the right RudderStack capability instead of forcing every request through Data Graph YAML or `mcp.rudderstack.com`:

- **Choose Lookout (`rudder-lookout-setup` and `rudder-lookout-audiences`)** when the user wants marketing, lifecycle, growth, or demand-generation teams to answer warehouse questions in plain English, build live dashboards, or draft and activate audiences without filing SQL tickets or waiting on a pre-modeled Data Graph.
- **Choose Data Graph (`rudder-data-graphs`)** when data engineering wants a strictly governed, Git-versioned YAML entity-relationship model validated in CI via `rudder-cli` to power the visual point-and-click Audience Builder.
- **Choose a standard Reverse ETL connection to a non-audience destination** when a sync needs **upsert** mode. Audience destinations (such as Braze Audience) support **mirror** mode only, whether the audience comes from Reverse ETL, Data Graph, or Lookout.
- **Use both together** when a company wants a governed Data Graph for core lifecycle campaigns alongside Lookout for ad-hoc plain-English exploration, live dashboards, and rapid campaign segmentation on the same warehouse.

## Talking points by row

### Entity sources

**Today:** Each audience is built on exactly one table or model. To combine customer + account data, you must create a model that joins them upstream.

**Upgrade:** Define customers and accounts as separate entities with a relationship. The Audience Builder lets marketers filter on both without touching SQL.

**Example pitch:** "Instead of maintaining a `customer_with_account_info` model, you define the relationship once and the builder handles the join."

---

### Joins

**Today:** Joins live in SQL inside model sources. Changes require editing SQL and revalidating.

**Upgrade:** Relationships are declared in YAML with explicit join keys. The system generates correct joins.

**Example pitch:** "Your SQL models stay simple. Join logic is declarative and auditable in version control."

---

### Events

**Today:** No concept of events. To filter by "ordered in last 30 days," you must pre-compute a flag or aggregate in a model.

**Upgrade:** Event models have a timestamp field. Time-window filters are native: "Customers who placed an order in the last 30 days."

**Example pitch:** "You have `fact_orders` already. With Data Graph, 'active customers' becomes a click, not a SQL change."

---

### Time windows

**Today:** Manual. You write `WHERE ordered_at > DATEADD(day, -30, CURRENT_DATE)` in a model.

**Upgrade:** Built-in. Select the event, pick the window, done.

**Example pitch:** "Marketing can change '30 days' to '7 days' without a deploy cycle."

---

### Cross-entity filters

**Today:** Requires a model that flattens the relationship. "Customers whose Account is Enterprise" means a model with account tier denormalized onto customers.

**Upgrade:** Traverse relationships in the builder. "Customers → belongs to Account → where tier = 'Enterprise'."

**Example pitch:** "Your dim_customer stays normalized. Account-level filters work without duplication."

---

### Relationship traversal

**Today:** Not supported. Each audience is a single flat table.

**Upgrade:** Navigate from entity to entity or entity to event. "Branches → that have Contacts → who received Leads in the last 14 days."

**Example pitch:** "You can finally answer 'which branches are struggling?' by combining branch, contact, and lead data."

---

### Schema visibility

**Today:** Marketers see a list of raw warehouse columns (`EMAIL_ADDRESS`, `CREATED_TS`). Relationships are invisible and column names are cryptic.

**Upgrade:** Visual entity map shows how entities connect, and per-column **aliases** (`display_name`) and **descriptions** replace cryptic warehouse names with marketer-friendly labels right in the builder — and sensitive columns can be flagged **PII** (`pii_mask`) so their values are masked in the Data Graph preview. Marketers understand the data model, and PII stays protected.

**Example pitch:** "Less 'what column do I use?' tickets. The graph is self-documenting — `EMAIL_ADDRESS` shows up as 'Email' with a description, no warehouse spelunking."

---

### Maintenance

**Today:** Each audience has its own SQL. A schema change means editing every affected audience.

**Upgrade:** Edit the Data Graph once. All audiences using that entity update automatically.

**Example pitch:** "When you rename a column, you fix it in one place."

---

### Version control

**Today:** Audiences are configured in the UI or scattered across model SQL files.

**Upgrade:** Single YAML spec. PR reviews, git history, rollbacks.

**Example pitch:** "Your data model is code. Treat it like code."

---

### Validation

**Today:** Errors surface at runtime when the audience query fails.

**Upgrade:** `rudder-cli validate` catches spec errors offline, such as a missing primary key or a bad cardinality. `rudder-cli data-graphs validate` checks the tables, columns and join keys against the warehouse before deploy.

**Example pitch:** "Catch mistakes in CI, not in production."

---

## Framing the conversation

1. **Start with their pain.** What are they trying to do today that's hard? Multi-entity filters? Time windows? Denormalized models?

2. **Map pain to capability.** "You mentioned maintaining that joined model is tedious. With Data Graph, you define the relationship once."

3. **Show their data.** Use the Source Inventory and Untapped Segments from the skill output. "You already have `fact_orders`. Here's the audience you could build in 5 minutes."

4. **Quantify the unlock.** "You have 3 audience sources today. With your current entities and events, you could support 12+ segment combinations."

5. **Propose next steps.** Hand them the draft YAML. Offer to walk through validation. Schedule a builder demo.
