import type {
  ActiveIncident,
  AnomalyResult,
  AssetDetail,
  AuditLogEntry,
  DiagnosisResponse,
  LineageEdge,
  QualitySignalBaseline,
  QualitySignalObservation,
  SuggestedFinding,
} from '@/api/types';

const now = new Date('2026-12-23T10:00:00.000Z');
const minsAgo = (m: number) => new Date(now.getTime() - m * 60_000).toISOString();
const hoursAgo = (h: number) => new Date(now.getTime() - h * 3_600_000).toISOString();
const daysAgo = (d: number) => new Date(now.getTime() - d * 86_400_000).toISOString();

export function createSeedAssets(): AssetDetail[] {
  return [
    {
      asset_id: 'raw_orders_db',
      asset_type: 'table',
      display_name: 'Raw Orders Database',
      description: 'Transactional orders source from core commerce platform',
      owner: 'Core Commerce Engineering',
      tags: ['source', 'transactional', 'pii', 'critical'],
      schema_columns: [
        { name: 'order_id', data_type: 'VARCHAR(50)', is_nullable: false, is_primary_key: true, description: 'Unique order identifier' },
        { name: 'customer_email', data_type: 'VARCHAR(255)', is_nullable: false, is_primary_key: false, description: 'Customer email address (PII)' },
        { name: 'order_total_usd', data_type: 'DECIMAL(10,2)', is_nullable: false, is_primary_key: false, description: 'Order total in USD' },
        { name: 'order_status', data_type: 'VARCHAR(20)', is_nullable: false, is_primary_key: false, description: 'Order status: pending, completed, cancelled' },
        { name: 'created_at', data_type: 'TIMESTAMP', is_nullable: false, is_primary_key: false, description: 'Order creation timestamp' },
      ],
      business_terms: [
        { term: 'Order Total', definition: 'Total transaction value including tax and shipping', steward: 'Finance Data Governance' },
        { term: 'Customer PII', definition: 'Personally Identifiable Information requiring encryption and access controls', steward: 'Data Privacy Office' },
      ],
      governance_rules: [
        { rule_id: 'rule_pii_encryption', rule_type: 'encryption', description: 'PII columns must be encrypted at rest and in transit', is_compliant: true },
        { rule_id: 'rule_7yr_retention', rule_type: 'retention', description: 'Retain order records for 7 years per regulatory requirements', is_compliant: true },
      ],
      sensitivity_level: 'confidential',
      created_at: daysAgo(730),
      updated_at: daysAgo(1),
      last_accessed_at: minsAgo(10),
    },
    {
      asset_id: 'stg_order_events',
      asset_type: 'table',
      display_name: 'Staged Order Events',
      description: 'Cleaned and deduplicated order events with data quality rules applied',
      owner: 'Data Platform Team',
      tags: ['staging', 'curated', 'analytics-ready'],
      schema_columns: [
        { name: 'order_id', data_type: 'VARCHAR(50)', is_nullable: false, is_primary_key: true },
        { name: 'customer_id_hash', data_type: 'VARCHAR(64)', is_nullable: false, is_primary_key: false, description: 'Hashed customer identifier (PII removed)' },
        { name: 'order_total_usd', data_type: 'DECIMAL(10,2)', is_nullable: false, is_primary_key: false },
        { name: 'order_status', data_type: 'VARCHAR(20)', is_nullable: false, is_primary_key: false },
        { name: 'event_timestamp', data_type: 'TIMESTAMP', is_nullable: false, is_primary_key: false },
        { name: 'is_duplicate', data_type: 'BOOLEAN', is_nullable: false, is_primary_key: false, description: 'Duplicate detection flag' },
      ],
      business_terms: [
        { term: 'Data Quality', definition: 'Data passing validation rules for completeness, accuracy, and consistency', steward: 'Data Platform Team' },
      ],
      governance_rules: [
        { rule_id: 'rule_staging_retention', rule_type: 'retention', description: 'Staging tables retained for 90 days', is_compliant: true },
      ],
      sensitivity_level: 'internal',
      created_at: daysAgo(365),
      updated_at: hoursAgo(1),
      last_accessed_at: minsAgo(5),
    },
    {
      asset_id: 'fact_daily_revenue',
      asset_type: 'table',
      display_name: 'Daily Revenue Fact Table',
      description: 'Daily aggregated revenue metrics for executive reporting and analytics',
      owner: 'Revenue Analytics Team',
      tags: ['fact-table', 'aggregated', 'executive-reporting', 'certified'],
      schema_columns: [
        { name: 'revenue_date', data_type: 'DATE', is_nullable: false, is_primary_key: true },
        { name: 'total_orders', data_type: 'INTEGER', is_nullable: false, is_primary_key: false },
        { name: 'total_revenue_usd', data_type: 'DECIMAL(15,2)', is_nullable: false, is_primary_key: false },
        { name: 'avg_order_value_usd', data_type: 'DECIMAL(10,2)', is_nullable: false, is_primary_key: false },
        { name: 'unique_customers', data_type: 'INTEGER', is_nullable: false, is_primary_key: false },
      ],
      business_terms: [
        { term: 'Revenue', definition: 'Total dollar value of completed transactions in a given period', steward: 'Finance Data Governance' },
        { term: 'Average Order Value', definition: 'Total revenue divided by number of orders', steward: 'Revenue Analytics Team' },
      ],
      governance_rules: [
        { rule_id: 'rule_certified_analytics', rule_type: 'certification', description: 'Certified analytics table approved for executive reporting', is_compliant: true },
      ],
      sensitivity_level: 'internal',
      created_at: daysAgo(180),
      updated_at: hoursAgo(1),
      last_accessed_at: minsAgo(15),
    },
    {
      asset_id: 'exec_finance_dashboard',
      asset_type: 'dashboard',
      display_name: 'Executive Finance Dashboard',
      description: 'Board-level financial reporting dashboard with real-time revenue, margins, and KPIs',
      owner: 'VP Finance & BI Team',
      tags: ['executive', 'dashboard', 'board-reporting', 'critical'],
      schema_columns: [],
      business_terms: [
        { term: 'Executive KPI', definition: 'Key Performance Indicators tracked at board and C-suite level', steward: 'VP Finance & BI Team' },
      ],
      governance_rules: [
        { rule_id: 'rule_exec_access', rule_type: 'access-control', description: 'Executive dashboard access restricted to VP+ roles', is_compliant: true },
      ],
      sensitivity_level: 'restricted',
      created_at: daysAgo(90),
      updated_at: daysAgo(7),
      last_accessed_at: hoursAgo(2),
    },
    {
      asset_id: 'ml_churn_features',
      asset_type: 'feature_table',
      display_name: 'Customer Churn Prediction Features',
      description: 'Customer spend and recency features for ML churn prediction model',
      owner: 'Applied ML Team',
      tags: ['ml-features', 'production', 'churn-model'],
      schema_columns: [
        { name: 'customer_id_hash', data_type: 'VARCHAR(64)', is_nullable: false, is_primary_key: true },
        { name: 'total_spend_30d', data_type: 'DECIMAL(10,2)', is_nullable: false, is_primary_key: false },
        { name: 'total_spend_90d', data_type: 'DECIMAL(10,2)', is_nullable: false, is_primary_key: false },
        { name: 'days_since_last_order', data_type: 'INTEGER', is_nullable: false, is_primary_key: false },
        { name: 'order_frequency_30d', data_type: 'INTEGER', is_nullable: false, is_primary_key: false },
        { name: 'feature_timestamp', data_type: 'TIMESTAMP', is_nullable: false, is_primary_key: false },
      ],
      business_terms: [
        { term: 'Churn Risk', definition: 'Probability that a customer will stop purchasing within next 90 days', steward: 'Applied ML Team' },
      ],
      governance_rules: [
        { rule_id: 'rule_ml_monitoring', rule_type: 'monitoring', description: 'Production ML features require automated quality monitoring', is_compliant: true },
      ],
      sensitivity_level: 'internal',
      created_at: daysAgo(45),
      updated_at: hoursAgo(6),
      last_accessed_at: hoursAgo(1),
    },
  ];
}

export function createSeedEdges(): LineageEdge[] {
  return [
    {
      from_asset_id: 'raw_orders_db',
      to_asset_id: 'stg_order_events',
      pipeline_name: 'ingest_orders_cdc',
      pipeline_schedule: '*/15 * * * *',
      last_run_status: 'success',
      last_run_at: minsAgo(12),
    },
    {
      from_asset_id: 'stg_order_events',
      to_asset_id: 'fact_daily_revenue',
      pipeline_name: 'dbt_fact_daily_revenue',
      pipeline_schedule: '0 * * * *',
      last_run_status: 'success',
      last_run_at: minsAgo(45),
    },
    {
      from_asset_id: 'fact_daily_revenue',
      to_asset_id: 'exec_finance_dashboard',
      pipeline_name: 'bi_exec_finance_refresh',
      pipeline_schedule: '0 * * * *',
      last_run_status: 'success',
      last_run_at: minsAgo(30),
    },
    {
      from_asset_id: 'fact_daily_revenue',
      to_asset_id: 'ml_churn_features',
      pipeline_name: 'feast_churn_feature_pipeline',
      pipeline_schedule: '0 */6 * * *',
      last_run_status: 'success',
      last_run_at: hoursAgo(4),
    },
  ];
}

export function createSeedBaselines(): Record<string, QualitySignalBaseline> {
  return {
    raw_orders_db: {
      asset_id: 'raw_orders_db',
      expected_refresh_interval_minutes: 15,
      expected_row_count_min: 50000,
      expected_row_count_max: 150000,
      expected_column_count: 5,
      expected_column_names: ['order_id', 'customer_email', 'order_total_usd', 'order_status', 'created_at'],
      expected_null_rate_max: 0.01,
      created_at: daysAgo(30),
      updated_at: daysAgo(1),
    },
    stg_order_events: {
      asset_id: 'stg_order_events',
      expected_refresh_interval_minutes: 15,
      expected_row_count_min: 48000,
      expected_row_count_max: 145000,
      expected_column_count: 6,
      expected_column_names: ['order_id', 'customer_id_hash', 'order_total_usd', 'order_status', 'event_timestamp', 'is_duplicate'],
      expected_null_rate_max: 0.005,
      created_at: daysAgo(30),
      updated_at: daysAgo(1),
    },
    fact_daily_revenue: {
      asset_id: 'fact_daily_revenue',
      expected_refresh_interval_minutes: 60,
      expected_row_count_min: 365,
      expected_row_count_max: 1095,
      expected_column_count: 5,
      expected_column_names: ['revenue_date', 'total_orders', 'total_revenue_usd', 'avg_order_value_usd', 'unique_customers'],
      expected_null_rate_max: 0.0,
      created_at: daysAgo(30),
      updated_at: daysAgo(1),
    },
    exec_finance_dashboard: {
      asset_id: 'exec_finance_dashboard',
      expected_refresh_interval_minutes: 60,
      expected_row_count_min: null,
      expected_row_count_max: null,
      expected_column_count: 0,
      expected_column_names: [],
      expected_null_rate_max: null,
      created_at: daysAgo(30),
      updated_at: daysAgo(1),
    },
    ml_churn_features: {
      asset_id: 'ml_churn_features',
      expected_refresh_interval_minutes: 360,
      expected_row_count_min: 10000,
      expected_row_count_max: 50000,
      expected_column_count: 6,
      expected_column_names: ['customer_id_hash', 'total_spend_30d', 'total_spend_90d', 'days_since_last_order', 'order_frequency_30d', 'feature_timestamp'],
      expected_null_rate_max: 0.0,
      created_at: daysAgo(30),
      updated_at: daysAgo(1),
    },
  };
}

export function createSeedObservations(): Record<string, QualitySignalObservation[]> {
  return {
    raw_orders_db: [
      {
        asset_id: 'raw_orders_db',
        observed_at: minsAgo(10),
        freshness_lag_minutes: 10,
        row_count: 98500,
        schema_drift: false,
        actual_column_count: 5,
        actual_column_names: ['order_id', 'customer_email', 'order_total_usd', 'order_status', 'created_at'],
        null_rate: 0.005,
      },
      {
        asset_id: 'raw_orders_db',
        observed_at: minsAgo(25),
        freshness_lag_minutes: 12,
        row_count: 98200,
        schema_drift: false,
        actual_column_count: 5,
        actual_column_names: ['order_id', 'customer_email', 'order_total_usd', 'order_status', 'created_at'],
        null_rate: 0.006,
      },
    ],
    stg_order_events: [
      {
        asset_id: 'stg_order_events',
        observed_at: minsAgo(5),
        freshness_lag_minutes: 5,
        row_count: 97800,
        schema_drift: false,
        actual_column_count: 6,
        actual_column_names: ['order_id', 'customer_id_hash', 'order_total_usd', 'order_status', 'event_timestamp', 'is_duplicate'],
        null_rate: 0.002,
      },
      {
        asset_id: 'stg_order_events',
        observed_at: minsAgo(20),
        freshness_lag_minutes: 8,
        row_count: 97500,
        schema_drift: false,
        actual_column_count: 6,
        actual_column_names: ['order_id', 'customer_id_hash', 'order_total_usd', 'order_status', 'event_timestamp', 'is_duplicate'],
        null_rate: 0.003,
      },
    ],
    fact_daily_revenue: [
      {
        asset_id: 'fact_daily_revenue',
        observed_at: minsAgo(15),
        freshness_lag_minutes: 45,
        row_count: 548,
        schema_drift: false,
        actual_column_count: 5,
        actual_column_names: ['revenue_date', 'total_orders', 'total_revenue_usd', 'avg_order_value_usd', 'unique_customers'],
        null_rate: 0.0,
      },
      {
        asset_id: 'fact_daily_revenue',
        observed_at: minsAgo(75),
        freshness_lag_minutes: 50,
        row_count: 548,
        schema_drift: false,
        actual_column_count: 5,
        actual_column_names: ['revenue_date', 'total_orders', 'total_revenue_usd', 'avg_order_value_usd', 'unique_customers'],
        null_rate: 0.0,
      },
    ],
    exec_finance_dashboard: [
      {
        asset_id: 'exec_finance_dashboard',
        observed_at: minsAgo(30),
        freshness_lag_minutes: 30,
        row_count: null,
        schema_drift: false,
        actual_column_count: 0,
        actual_column_names: [],
        null_rate: null,
      },
      {
        asset_id: 'exec_finance_dashboard',
        observed_at: minsAgo(90),
        freshness_lag_minutes: 35,
        row_count: null,
        schema_drift: false,
        actual_column_count: 0,
        actual_column_names: [],
        null_rate: null,
      },
    ],
    ml_churn_features: [
      {
        asset_id: 'ml_churn_features',
        observed_at: hoursAgo(1),
        freshness_lag_minutes: 240,
        row_count: 23400,
        schema_drift: false,
        actual_column_count: 6,
        actual_column_names: ['customer_id_hash', 'total_spend_30d', 'total_spend_90d', 'days_since_last_order', 'order_frequency_30d', 'feature_timestamp'],
        null_rate: 0.0,
      },
      {
        asset_id: 'ml_churn_features',
        observed_at: hoursAgo(7),
        freshness_lag_minutes: 300,
        row_count: 23350,
        schema_drift: false,
        actual_column_count: 6,
        actual_column_names: ['customer_id_hash', 'total_spend_30d', 'total_spend_90d', 'days_since_last_order', 'order_frequency_30d', 'feature_timestamp'],
        null_rate: 0.0,
      },
    ],
  };
}

export function createSeedFindings(): SuggestedFinding[] {
  return [
    {
      finding_id: 'finding_pii_001',
      asset_id: 'raw_orders_db',
      finding_type: 'pii_classification',
      severity: 'critical',
      title: 'PII Column Detected: customer_email requires masking policy',
      description:
        "Column 'customer_email' in raw_orders_db contains email addresses (PII). Current governance rules enforce encryption at rest, but column-level masking policy for non-privileged access is not configured.",
      suggested_action:
        'Apply column-level masking policy to customer_email for roles outside Data Privacy Office and Core Commerce Engineering.',
      status: 'pending',
      detected_at: hoursAgo(12),
      reviewed_at: null,
      reviewed_by: null,
      review_note: null,
    },
    {
      finding_id: 'finding_ownership_002',
      asset_id: 'ml_churn_features',
      finding_type: 'ownership_gap',
      severity: 'warning',
      title: 'Missing Backup Data Steward for Production ML Feature Table',
      description:
        "ml_churn_features is a production ML feature table with no designated backup data steward. Current owner is 'Applied ML Team' (team, not individual).",
      suggested_action:
        'Designate a backup data steward from Applied ML Team or Data Platform Team with on-call escalation path.',
      status: 'pending',
      detected_at: hoursAgo(6),
      reviewed_at: null,
      reviewed_by: null,
      review_note: null,
    },
  ];
}

export interface MockState {
  assets: AssetDetail[];
  edges: LineageEdge[];
  baselines: Record<string, QualitySignalBaseline>;
  observations: Record<string, QualitySignalObservation[]>;
  findings: SuggestedFinding[];
  incidents: ActiveIncident[];
  diagnoses: Record<string, DiagnosisResponse>;
  auditLog: AuditLogEntry[];
  anomalies: AnomalyResult[];
}

export function createInitialMockState(): MockState {
  return {
    assets: createSeedAssets(),
    edges: createSeedEdges(),
    baselines: createSeedBaselines(),
    observations: createSeedObservations(),
    findings: createSeedFindings(),
    incidents: [],
    diagnoses: {},
    auditLog: [],
    anomalies: [],
  };
}
