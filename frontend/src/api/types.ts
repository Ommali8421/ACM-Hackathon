/**
 * Hand-typed API contract models matching `backend/app/schemas/*.py` and
 * `backend/docs/openapi.json` (plus untyped endpoints `/signals`, `/incidents/inject`,
 * `/incidents/reset`, `/health`).
 */

export type IntendedUse =
  | 'executive_financial_reporting'
  | 'ml_model_training'
  | 'internal_exploratory_analysis';

export type IncidentType = 'upstream_staleness' | 'volume_drop' | 'schema_drift';

export type FindingStatus = 'pending' | 'approved' | 'rejected' | 'needs_review';

export type ReviewDecision = 'approved' | 'rejected' | 'needs_review';

export type SeverityLevel = 'info' | 'warning' | 'critical';

export type ImpactSeverity = 'low' | 'medium' | 'high' | 'critical';

export type ImpactType = 'direct' | 'indirect_downstream';

export type SignalType = 'freshness' | 'volume' | 'schema' | 'quality';

export interface ColumnSchema {
  name: string;
  data_type: string;
  is_nullable: boolean;
  is_primary_key: boolean;
  description?: string | null;
}

export interface BusinessTerm {
  term: string;
  definition: string;
  steward?: string | null;
}

export interface GovernanceRule {
  rule_id: string;
  rule_type: string;
  description: string;
  is_compliant: boolean;
}

export interface AssetSummary {
  asset_id: string;
  asset_type: string;
  display_name: string;
  description?: string | null;
  owner?: string | null;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface AssetDetail extends AssetSummary {
  schema_columns: ColumnSchema[];
  business_terms: BusinessTerm[];
  governance_rules: GovernanceRule[];
  sensitivity_level?: string | null;
  last_accessed_at?: string | null;
}

export interface QualitySignalBaseline {
  asset_id: string;
  expected_refresh_interval_minutes?: number | null;
  expected_row_count_min?: number | null;
  expected_row_count_max?: number | null;
  expected_column_count?: number | null;
  expected_column_names: string[];
  expected_null_rate_max?: number | null;
  created_at: string;
  updated_at: string;
}

export interface QualitySignalObservation {
  asset_id: string;
  observed_at: string;
  freshness_lag_minutes?: number | null;
  row_count?: number | null;
  schema_drift: boolean;
  actual_column_count?: number | null;
  actual_column_names: string[];
  null_rate?: number | null;
}

/** UNTYPED backend response from GET /api/v1/assets/{id}/signals */
export interface AssetSignalsResponse {
  asset_id: string;
  baseline: QualitySignalBaseline | null;
  recent_observations: QualitySignalObservation[];
}

export interface MetadataIngestEdgeInput {
  from_asset_id: string;
  pipeline_name?: string | null;
  pipeline_schedule?: string | null;
  last_run_status?: string | null;
  last_run_at?: string | null;
}

export interface MetadataIngestRequest {
  asset: AssetDetail;
  upstream_edges: MetadataIngestEdgeInput[];
  baseline?: Omit<QualitySignalBaseline, 'asset_id'> | null;
}

export interface MetadataIngestResponse {
  asset_id: string;
  status: string;
  edges_added: number;
  baseline_saved: boolean;
  auto_generated_finding_ids: string[];
}

export interface LineageNode {
  asset_id: string;
  display_name: string;
  asset_type: string;
  owner?: string | null;
}

export interface LineageEdge {
  from_asset_id: string;
  to_asset_id: string;
  pipeline_name?: string | null;
  pipeline_schedule?: string | null;
  last_run_status?: string | null;
  last_run_at?: string | null;
}

export interface LineageGraphResponse {
  root_asset_id: string;
  nodes: LineageNode[];
  edges: LineageEdge[];
  depth_upstream: number;
  depth_downstream: number;
}

export interface AnomalyResult {
  asset_id: string;
  signal_type: SignalType | string;
  is_anomalous: boolean;
  severity: SeverityLevel | string;
  expected_value?: string | null;
  observed_value?: string | null;
  explanation: string;
  detected_at: string;
}

export interface InjectIncidentRequest {
  incident_type: IncidentType;
  target_asset_id: string;
  description: string;
}

export interface ActiveIncident {
  incident_id: string;
  incident_type: IncidentType;
  target_asset_id: string;
  description: string;
  injected_at: string;
  resolved_at?: string | null;
  is_active: boolean;
}

export interface RootCauseCandidate {
  asset_id: string;
  display_name: string;
  plausibility_rank: number;
  confidence_score: number;
  evidence: string[];
  uncertainty_note: string;
  reasoning: string;
}

export interface ImpactedAsset {
  asset_id: string;
  display_name: string;
  impact_type: ImpactType | string;
  severity: ImpactSeverity | string;
  explanation: string;
}

export interface DiagnosisResponse {
  incident_id: string;
  incident_type: IncidentType;
  target_asset_id: string;
  root_cause_candidates: RootCauseCandidate[];
  impacted_assets: ImpactedAsset[];
  diagnosed_at: string;
}

/** UNTYPED backend response from POST /api/v1/incidents/inject */
export interface InjectIncidentResponse {
  incident: ActiveIncident;
  diagnosis: DiagnosisResponse;
  created_finding_id: string;
}

/** UNTYPED backend response from POST /api/v1/incidents/reset */
export interface ResetEstateResponse {
  status: string;
  message: string;
  assets_count: number;
  active_incidents: number;
  pending_findings: number;
}

export interface TrustDimensionScore {
  freshness: number;
  quality: number;
  lineage_provenance: number;
  governance_status: number;
}

export interface TrustAssessmentResponse {
  asset_id: string;
  display_name: string;
  intended_use: IntendedUse;
  trust_score: number;
  dimensions: TrustDimensionScore;
  active_incidents_count: number;
  explanation: string;
  trust_score_before_incidents?: number | null;
}

export interface SuggestedFinding {
  finding_id: string;
  asset_id: string;
  finding_type: string;
  severity: SeverityLevel | string;
  title: string;
  description: string;
  suggested_action: string;
  status: FindingStatus;
  detected_at: string;
  reviewed_at?: string | null;
  reviewed_by?: string | null;
  review_note?: string | null;
}

export interface GovernanceReviewRequest {
  decision: ReviewDecision;
  reviewer_name: string;
  note: string;
}

export interface GovernanceReviewRecord {
  finding_id: string;
  asset_id: string;
  finding_type: string;
  title: string;
  status: FindingStatus;
  reviewed_at: string;
  reviewed_by: string;
  review_note: string;
}

export interface AuditLogEntry {
  entry_id: string;
  action: string;
  actor: string;
  asset_id?: string | null;
  finding_id?: string | null;
  details: string;
  timestamp: string;
}

/** UNTYPED backend response from GET /health at origin root */
export interface HealthResponse {
  status: string;
  timestamp: string;
  environment?: string;
  storage_backend?: string;
}

export interface AssetListParams {
  q?: string;
  asset_type?: string;
  owner?: string;
  tag?: string;
}

export interface AnomalyListParams {
  asset_id?: string;
  anomalous_only?: boolean;
}

export interface FindingListParams {
  asset_id?: string;
  status?: FindingStatus;
  finding_type?: string;
}

export interface AuditLogParams {
  asset_id?: string;
  action?: string;
  actor?: string;
  finding_id?: string;
  limit?: number;
}
