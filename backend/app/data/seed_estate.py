"""Synthetic enterprise data estate seed data."""
from datetime import datetime, timezone, timedelta
from app.schemas.asset import AssetDetail, ColumnSchema, BusinessTerm, GovernanceRule
from app.schemas.lineage import LineageEdge
from app.schemas.observability import QualitySignalBaseline, QualitySignalObservation
from app.schemas.governance import SuggestedFinding, FindingStatus


def build_assets() -> list[AssetDetail]:
    """Build realistic 5-asset enterprise data pipeline."""
    now = datetime.now(timezone.utc)
    
    return [
        # 1. raw_orders_db - Transactional source
        AssetDetail(
            asset_id="raw_orders_db",
            asset_type="table",
            display_name="Raw Orders Database",
            description="Transactional orders source from core commerce platform",
            owner="Core Commerce Engineering",
            tags=["source", "transactional", "pii", "critical"],
            schema_columns=[
                ColumnSchema(name="order_id", data_type="VARCHAR(50)", is_nullable=False, is_primary_key=True, description="Unique order identifier"),
                ColumnSchema(name="customer_email", data_type="VARCHAR(255)", is_nullable=False, description="Customer email address (PII)"),
                ColumnSchema(name="order_total_usd", data_type="DECIMAL(10,2)", is_nullable=False, description="Order total in USD"),
                ColumnSchema(name="order_status", data_type="VARCHAR(20)", is_nullable=False, description="Order status: pending, completed, cancelled"),
                ColumnSchema(name="created_at", data_type="TIMESTAMP", is_nullable=False, description="Order creation timestamp"),
            ],
            business_terms=[
                BusinessTerm(term="Order Total", definition="Total transaction value including tax and shipping", steward="Finance Data Governance"),
                BusinessTerm(term="Customer PII", definition="Personally Identifiable Information requiring encryption and access controls", steward="Data Privacy Office"),
            ],
            governance_rules=[
                GovernanceRule(rule_id="rule_pii_encryption", rule_type="encryption", description="PII columns must be encrypted at rest and in transit", is_compliant=True),
                GovernanceRule(rule_id="rule_7yr_retention", rule_type="retention", description="Retain order records for 7 years per regulatory requirements", is_compliant=True),
            ],
            sensitivity_level="confidential",
            created_at=now - timedelta(days=730),
            updated_at=now - timedelta(days=1),
            last_accessed_at=now - timedelta(minutes=10),
        ),
        
        # 2. stg_order_events - Cleaned staging layer
        AssetDetail(
            asset_id="stg_order_events",
            asset_type="table",
            display_name="Staged Order Events",
            description="Cleaned and deduplicated order events with data quality rules applied",
            owner="Data Platform Team",
            tags=["staging", "curated", "analytics-ready"],
            schema_columns=[
                ColumnSchema(name="order_id", data_type="VARCHAR(50)", is_nullable=False, is_primary_key=True),
                ColumnSchema(name="customer_id_hash", data_type="VARCHAR(64)", is_nullable=False, description="Hashed customer identifier (PII removed)"),
                ColumnSchema(name="order_total_usd", data_type="DECIMAL(10,2)", is_nullable=False),
                ColumnSchema(name="order_status", data_type="VARCHAR(20)", is_nullable=False),
                ColumnSchema(name="event_timestamp", data_type="TIMESTAMP", is_nullable=False),
                ColumnSchema(name="is_duplicate", data_type="BOOLEAN", is_nullable=False, description="Duplicate detection flag"),
            ],
            business_terms=[
                BusinessTerm(term="Data Quality", definition="Data passing validation rules for completeness, accuracy, and consistency", steward="Data Platform Team"),
            ],
            governance_rules=[
                GovernanceRule(rule_id="rule_staging_retention", rule_type="retention", description="Staging tables retained for 90 days", is_compliant=True),
            ],
            sensitivity_level="internal",
            created_at=now - timedelta(days=365),
            updated_at=now - timedelta(hours=1),
            last_accessed_at=now - timedelta(minutes=5),
        ),
        
        # 3. fact_daily_revenue - Aggregated analytics table
        AssetDetail(
            asset_id="fact_daily_revenue",
            asset_type="table",
            display_name="Daily Revenue Fact Table",
            description="Daily aggregated revenue metrics for executive reporting and analytics",
            owner="Revenue Analytics Team",
            tags=["fact-table", "aggregated", "executive-reporting", "certified"],
            schema_columns=[
                ColumnSchema(name="revenue_date", data_type="DATE", is_nullable=False, is_primary_key=True),
                ColumnSchema(name="total_orders", data_type="INTEGER", is_nullable=False),
                ColumnSchema(name="total_revenue_usd", data_type="DECIMAL(15,2)", is_nullable=False),
                ColumnSchema(name="avg_order_value_usd", data_type="DECIMAL(10,2)", is_nullable=False),
                ColumnSchema(name="unique_customers", data_type="INTEGER", is_nullable=False),
            ],
            business_terms=[
                BusinessTerm(term="Revenue", definition="Total dollar value of completed transactions in a given period", steward="Finance Data Governance"),
                BusinessTerm(term="Average Order Value", definition="Total revenue divided by number of orders", steward="Revenue Analytics Team"),
            ],
            governance_rules=[
                GovernanceRule(rule_id="rule_certified_analytics", rule_type="certification", description="Certified analytics table approved for executive reporting", is_compliant=True),
            ],
            sensitivity_level="internal",
            created_at=now - timedelta(days=180),
            updated_at=now - timedelta(hours=1),
            last_accessed_at=now - timedelta(minutes=15),
        ),
        
        # 4. exec_finance_dashboard - Executive BI dashboard
        AssetDetail(
            asset_id="exec_finance_dashboard",
            asset_type="dashboard",
            display_name="Executive Finance Dashboard",
            description="Board-level financial reporting dashboard with real-time revenue, margins, and KPIs",
            owner="VP Finance & BI Team",
            tags=["executive", "dashboard", "board-reporting", "critical"],
            schema_columns=[],  # Dashboards don't have columns
            business_terms=[
                BusinessTerm(term="Executive KPI", definition="Key Performance Indicators tracked at board and C-suite level", steward="VP Finance & BI Team"),
            ],
            governance_rules=[
                GovernanceRule(rule_id="rule_exec_access", rule_type="access-control", description="Executive dashboard access restricted to VP+ roles", is_compliant=True),
            ],
            sensitivity_level="restricted",
            created_at=now - timedelta(days=90),
            updated_at=now - timedelta(days=7),
            last_accessed_at=now - timedelta(hours=2),
        ),
        
        # 5. ml_churn_features - ML feature table
        AssetDetail(
            asset_id="ml_churn_features",
            asset_type="feature_table",
            display_name="Customer Churn Prediction Features",
            description="Customer spend and recency features for ML churn prediction model",
            owner="Applied ML Team",
            tags=["ml-features", "production", "churn-model"],
            schema_columns=[
                ColumnSchema(name="customer_id_hash", data_type="VARCHAR(64)", is_nullable=False, is_primary_key=True),
                ColumnSchema(name="total_spend_30d", data_type="DECIMAL(10,2)", is_nullable=False),
                ColumnSchema(name="total_spend_90d", data_type="DECIMAL(10,2)", is_nullable=False),
                ColumnSchema(name="days_since_last_order", data_type="INTEGER", is_nullable=False),
                ColumnSchema(name="order_frequency_30d", data_type="INTEGER", is_nullable=False),
                ColumnSchema(name="feature_timestamp", data_type="TIMESTAMP", is_nullable=False),
            ],
            business_terms=[
                BusinessTerm(term="Churn Risk", definition="Probability that a customer will stop purchasing within next 90 days", steward="Applied ML Team"),
            ],
            governance_rules=[
                GovernanceRule(rule_id="rule_ml_monitoring", rule_type="monitoring", description="Production ML features require automated quality monitoring", is_compliant=True),
            ],
            sensitivity_level="internal",
            created_at=now - timedelta(days=45),
            updated_at=now - timedelta(hours=6),
            last_accessed_at=now - timedelta(hours=1),
        ),
    ]


def build_lineage_edges() -> list[LineageEdge]:
    """Build realistic lineage DAG with pipeline metadata."""
    now = datetime.now(timezone.utc)
    
    return [
        # raw_orders_db -> stg_order_events (CDC every 15 mins)
        LineageEdge(
            from_asset_id="raw_orders_db",
            to_asset_id="stg_order_events",
            pipeline_name="ingest_orders_cdc",
            pipeline_schedule="*/15 * * * *",  # Every 15 minutes
            last_run_status="success",
            last_run_at=now - timedelta(minutes=12),
        ),
        
        # stg_order_events -> fact_daily_revenue (dbt hourly)
        LineageEdge(
            from_asset_id="stg_order_events",
            to_asset_id="fact_daily_revenue",
            pipeline_name="dbt_fact_daily_revenue",
            pipeline_schedule="0 * * * *",  # Every hour
            last_run_status="success",
            last_run_at=now - timedelta(minutes=45),
        ),
        
        # fact_daily_revenue -> exec_finance_dashboard (BI refresh hourly)
        LineageEdge(
            from_asset_id="fact_daily_revenue",
            to_asset_id="exec_finance_dashboard",
            pipeline_name="bi_exec_finance_refresh",
            pipeline_schedule="0 * * * *",  # Every hour
            last_run_status="success",
            last_run_at=now - timedelta(minutes=30),
        ),
        
        # fact_daily_revenue -> ml_churn_features (Feast every 6 hours)
        LineageEdge(
            from_asset_id="fact_daily_revenue",
            to_asset_id="ml_churn_features",
            pipeline_name="feast_churn_feature_pipeline",
            pipeline_schedule="0 */6 * * *",  # Every 6 hours
            last_run_status="success",
            last_run_at=now - timedelta(hours=4),
        ),
    ]


def build_baselines() -> dict[str, QualitySignalBaseline]:
    """Build healthy quality baselines for all assets."""
    now = datetime.now(timezone.utc)
    
    return {
        "raw_orders_db": QualitySignalBaseline(
            asset_id="raw_orders_db",
            expected_refresh_interval_minutes=15,  # CDC every 15 mins
            expected_row_count_min=50000,
            expected_row_count_max=150000,
            expected_column_count=5,
            expected_column_names=["order_id", "customer_email", "order_total_usd", "order_status", "created_at"],
            expected_null_rate_max=0.01,  # Max 1% nulls
            created_at=now - timedelta(days=30),
            updated_at=now - timedelta(days=1),
        ),
        
        "stg_order_events": QualitySignalBaseline(
            asset_id="stg_order_events",
            expected_refresh_interval_minutes=15,
            expected_row_count_min=48000,  # Slightly lower due to deduplication
            expected_row_count_max=145000,
            expected_column_count=6,
            expected_column_names=["order_id", "customer_id_hash", "order_total_usd", "order_status", "event_timestamp", "is_duplicate"],
            expected_null_rate_max=0.005,  # Max 0.5% nulls (cleaned)
            created_at=now - timedelta(days=30),
            updated_at=now - timedelta(days=1),
        ),
        
        "fact_daily_revenue": QualitySignalBaseline(
            asset_id="fact_daily_revenue",
            expected_refresh_interval_minutes=60,  # Hourly
            expected_row_count_min=365,  # At least 1 year of daily data
            expected_row_count_max=1095,  # Max 3 years
            expected_column_count=5,
            expected_column_names=["revenue_date", "total_orders", "total_revenue_usd", "avg_order_value_usd", "unique_customers"],
            expected_null_rate_max=0.0,  # No nulls allowed in fact table
            created_at=now - timedelta(days=30),
            updated_at=now - timedelta(days=1),
        ),
        
        "exec_finance_dashboard": QualitySignalBaseline(
            asset_id="exec_finance_dashboard",
            expected_refresh_interval_minutes=60,  # Hourly
            expected_row_count_min=None,  # Dashboards don't have row counts
            expected_row_count_max=None,
            expected_column_count=0,
            expected_column_names=[],
            expected_null_rate_max=None,
            created_at=now - timedelta(days=30),
            updated_at=now - timedelta(days=1),
        ),
        
        "ml_churn_features": QualitySignalBaseline(
            asset_id="ml_churn_features",
            expected_refresh_interval_minutes=360,  # Every 6 hours
            expected_row_count_min=10000,  # Active customer base
            expected_row_count_max=50000,
            expected_column_count=6,
            expected_column_names=["customer_id_hash", "total_spend_30d", "total_spend_90d", "days_since_last_order", "order_frequency_30d", "feature_timestamp"],
            expected_null_rate_max=0.0,  # No nulls in ML features
            created_at=now - timedelta(days=30),
            updated_at=now - timedelta(days=1),
        ),
    }


def build_observations() -> dict[str, list[QualitySignalObservation]]:
    """Build 2 recent healthy observations per asset."""
    now = datetime.now(timezone.utc)
    
    return {
        "raw_orders_db": [
            QualitySignalObservation(
                asset_id="raw_orders_db",
                observed_at=now - timedelta(minutes=10),
                freshness_lag_minutes=10,
                row_count=98500,
                schema_drift=False,
                actual_column_count=5,
                actual_column_names=["order_id", "customer_email", "order_total_usd", "order_status", "created_at"],
                null_rate=0.005,
            ),
            QualitySignalObservation(
                asset_id="raw_orders_db",
                observed_at=now - timedelta(minutes=25),
                freshness_lag_minutes=12,
                row_count=98200,
                schema_drift=False,
                actual_column_count=5,
                actual_column_names=["order_id", "customer_email", "order_total_usd", "order_status", "created_at"],
                null_rate=0.006,
            ),
        ],
        
        "stg_order_events": [
            QualitySignalObservation(
                asset_id="stg_order_events",
                observed_at=now - timedelta(minutes=5),
                freshness_lag_minutes=5,
                row_count=97800,
                schema_drift=False,
                actual_column_count=6,
                actual_column_names=["order_id", "customer_id_hash", "order_total_usd", "order_status", "event_timestamp", "is_duplicate"],
                null_rate=0.002,
            ),
            QualitySignalObservation(
                asset_id="stg_order_events",
                observed_at=now - timedelta(minutes=20),
                freshness_lag_minutes=8,
                row_count=97500,
                schema_drift=False,
                actual_column_count=6,
                actual_column_names=["order_id", "customer_id_hash", "order_total_usd", "order_status", "event_timestamp", "is_duplicate"],
                null_rate=0.003,
            ),
        ],
        
        "fact_daily_revenue": [
            QualitySignalObservation(
                asset_id="fact_daily_revenue",
                observed_at=now - timedelta(minutes=15),
                freshness_lag_minutes=45,
                row_count=548,  # ~18 months of daily data
                schema_drift=False,
                actual_column_count=5,
                actual_column_names=["revenue_date", "total_orders", "total_revenue_usd", "avg_order_value_usd", "unique_customers"],
                null_rate=0.0,
            ),
            QualitySignalObservation(
                asset_id="fact_daily_revenue",
                observed_at=now - timedelta(hours=1, minutes=15),
                freshness_lag_minutes=50,
                row_count=548,
                schema_drift=False,
                actual_column_count=5,
                actual_column_names=["revenue_date", "total_orders", "total_revenue_usd", "avg_order_value_usd", "unique_customers"],
                null_rate=0.0,
            ),
        ],
        
        "exec_finance_dashboard": [
            QualitySignalObservation(
                asset_id="exec_finance_dashboard",
                observed_at=now - timedelta(minutes=30),
                freshness_lag_minutes=30,
                row_count=None,  # Dashboards don't have row counts
                schema_drift=False,
                actual_column_count=0,
                actual_column_names=[],
                null_rate=None,
            ),
            QualitySignalObservation(
                asset_id="exec_finance_dashboard",
                observed_at=now - timedelta(hours=1, minutes=30),
                freshness_lag_minutes=35,
                row_count=None,
                schema_drift=False,
                actual_column_count=0,
                actual_column_names=[],
                null_rate=None,
            ),
        ],
        
        "ml_churn_features": [
            QualitySignalObservation(
                asset_id="ml_churn_features",
                observed_at=now - timedelta(hours=1),
                freshness_lag_minutes=240,  # 4 hours (within 6-hour SLA)
                row_count=23400,
                schema_drift=False,
                actual_column_count=6,
                actual_column_names=["customer_id_hash", "total_spend_30d", "total_spend_90d", "days_since_last_order", "order_frequency_30d", "feature_timestamp"],
                null_rate=0.0,
            ),
            QualitySignalObservation(
                asset_id="ml_churn_features",
                observed_at=now - timedelta(hours=7),
                freshness_lag_minutes=300,  # 5 hours
                row_count=23350,
                schema_drift=False,
                actual_column_count=6,
                actual_column_names=["customer_id_hash", "total_spend_30d", "total_spend_90d", "days_since_last_order", "order_frequency_30d", "feature_timestamp"],
                null_rate=0.0,
            ),
        ],
    }


def build_initial_findings() -> list[SuggestedFinding]:
    """Build 2 initial pending governance findings (NEVER auto-approved)."""
    now = datetime.now(timezone.utc)
    
    return [
        # PII classification finding
        SuggestedFinding(
            finding_id="finding_pii_001",
            asset_id="raw_orders_db",
            finding_type="pii_classification",
            severity="critical",
            title="PII Column Detected: customer_email requires masking policy",
            description="Column 'customer_email' in raw_orders_db contains email addresses (PII). Current governance rules enforce encryption at rest, but column-level masking policy for non-privileged access is not configured.",
            suggested_action="Apply column-level masking policy to customer_email for roles outside Data Privacy Office and Core Commerce Engineering.",
            status=FindingStatus.pending,  # Always starts pending
            detected_at=now - timedelta(hours=12),
            reviewed_at=None,
            reviewed_by=None,
            review_note=None,
        ),
        
        # Ownership gap finding
        SuggestedFinding(
            finding_id="finding_ownership_002",
            asset_id="ml_churn_features",
            finding_type="ownership_gap",
            severity="warning",
            title="Missing Backup Data Steward for Production ML Feature Table",
            description="ml_churn_features is a production ML feature table with no designated backup data steward. Current owner is 'Applied ML Team' (team, not individual). Single point of failure for data quality incidents and governance approvals.",
            suggested_action="Designate a backup data steward from Applied ML Team or Data Platform Team with on-call escalation path.",
            status=FindingStatus.pending,  # Always starts pending
            detected_at=now - timedelta(hours=6),
            reviewed_at=None,
            reviewed_by=None,
            review_note=None,
        ),
    ]
