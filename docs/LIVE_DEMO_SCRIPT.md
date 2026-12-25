# TrustDB — Live Prototype Demo Script

**Time:** ~3.5–4 minutes  
**URL:** `http://localhost:5173` (Backend on `http://localhost:8000`)

## Pre-Demo Setup (5 sec)
1. Open `http://localhost:5173`.
2. Click the **Reset** icon (`↺`) on the bottom **Guided Demo Bar** so all 5 assets are **Healthy**.
3. Set the top-right **Intended use** dropdown to **`Executive Financial Reporting`**.

---

## Opening Hook (15 sec)
> "Judges, imagine an upstream orders pipeline stops updating for **three and a half hours**. Normally, the Executive Finance Dashboard **still loads, stays green, and silently hides missing revenue**.
>
> This is **TrustDB** — a live, working prototype showing how one team goes from **detecting a failure** to a **human-approved decision** in five steps."

---

## Step 1 — Click `1. Discover` (25 sec)
- **Screen:** `/catalog` (5 assets, owners, types, search, filters)
- **Say:**
  > "First is **Discover**. Here is our 5-asset enterprise estate — from `Raw Orders Database` down to `Executive Finance Dashboard` and `ML Churn Features`. Every asset shows **who owns it**, its description, and its live trust badge. Teams can search, filter by owner or tag, or ingest a new asset with **Ingest**."

## Step 2 — Click `2. Connect` (30 sec)
- **Screen:** `/` Command Center lineage graph (`5 Healthy nodes`, `4 edges`), right panel on **`Trust`** (`0.97 Trusted` for `Executive Financial Reporting`)
- **Say:**
  > "Second is **Connect**. On the left is our live dependency graph backed by the lineage API — tracing `Raw Orders Database` through `Staged Order Events` and `Daily Revenue Fact Table` to Finance and ML consumers.
  >
  > On the right, `Executive Finance Dashboard` scores **`0.97 — Trusted`** for **Executive Financial Reporting**, explained across **Freshness, Quality, Lineage, and Governance**."

## Step 3 — Click `3. Inject Failure` (40 sec — ML spotlight #1)
- **Screen:** Live `upstream_staleness` injected on `raw_orders_db`, **`Observe`** tab + Estate-Wide Anomaly Feed
- **Say:**
  > "Now let's break it live. Clicking **`3. Inject Failure`** simulates a failed `ingest_orders_cdc` import through our real FastAPI backend.
  >
  > Our **`ML/` anomaly engine** checks four signals against baselines — **Freshness, Volume, Schema Drift (including column renames), and Null Rate**. It also layers **robust MAD z-scores** (≥3 records) and **Isolation Forest** (≥6 records) as history accumulates, while keeping cold-start checks safe on limited demo history."

## Step 4 — Click `4. Diagnose` (45 sec — ML spotlight #2)
- **Screen:** **`Diagnose`** tab (ranked root-cause hypotheses, evidence, uncertainty caveat, downstream blast radius)
- **Say:**
  > "Next, **`4. Diagnose`**. Instead of four isolated alerts, our engine walks **backward** on the lineage DAG (BFS) to rank likely root causes — weighing failed pipelines and signal anomalies.
  >
  > Every candidate **cites explicit evidence**, **caps confidence at 95%**, and displays an amber **uncertainty caveat** because observed signals are plausible clues, not proof. Below that, **Downstream Blast Radius** walks forward and escalates dashboards and reports to **critical**."

### Optional 15-sec WOW Moment
Click **`Trust`** tab → **`Compare across all 3 intended uses`**:
> "Watch **purpose-aware trust**: the exact same broken dashboard gets a strict score for **Executive Financial Reporting**, caution for **ML Model Training**, and a much higher score for **Internal Exploratory Analysis**."

## Step 5 — Click `5. Review` (35 sec)
- **Screen:** `/governance` pending review queue (`AI recommendation, pending human review`)
- **Say:**
  > "Finally, **`5. Review`**. **TrustDB recommends — a human decides.** Nothing is ever auto-approved. Reviewers must enter a name and non-empty note to **Approve, Reject, or Needs Review**. Every decision writes an immutable UTC audit entry and immediately updates the asset's **Governance** trust score."

---

## Close + Reset (15 sec)
Click **`Reset`** (`↺`) on the bottom bar.
> "One click on **Reset** restores the entire estate to healthy baseline so the scenario is completely reproducible. Everything you saw is live — React frontend, FastAPI backend, standalone **`ML/`** engine, and **55/55 passing tests**. Thank you — we're happy to take your questions!"
