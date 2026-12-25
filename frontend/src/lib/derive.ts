import type {
  IncidentType,
  IntendedUse,
  LineageEdge,
  ReviewDecision,
  TrustDimensionScore,
} from '@/api/types';

export const INTENDED_USE_LABELS: Record<IntendedUse, string> = {
  executive_financial_reporting: 'Executive Financial Reporting',
  ml_model_training: 'ML Model Training',
  internal_exploratory_analysis: 'Internal Exploratory Analysis',
};

export const INTENDED_USE_SHORT_LABELS: Record<IntendedUse, string> = {
  executive_financial_reporting: 'Executive Finance',
  ml_model_training: 'ML Training',
  internal_exploratory_analysis: 'Exploratory',
};

export function formatIntendedUse(use: IntendedUse): string {
  return INTENDED_USE_LABELS[use] ?? use.replace(/_/g, ' ');
}

export type TrustTone = 'healthy' | 'warning' | 'critical';

export function getTrustTone(score: number): TrustTone {
  if (score >= 0.8) return 'healthy';
  if (score >= 0.5) return 'warning';
  return 'critical';
}

export function getTrustLabel(score: number): string {
  if (score >= 0.8) return 'Trusted';
  if (score >= 0.5) return 'Use with caution';
  return 'Not trusted';
}

export function clampConfidence(value: number): number {
  return Math.max(0, Math.min(0.95, value));
}

export function formatConfidence(value: number): string {
  return `${Math.round(clampConfidence(value) * 100)}%`;
}

export function formatRelativeTime(isoTimestamp: string | null | undefined): string {
  if (!isoTimestamp) return 'Unknown';
  const ts = Date.parse(isoTimestamp);
  if (Number.isNaN(ts)) return isoTimestamp;

  const diffSeconds = Math.round((Date.now() - ts) / 1000);
  if (diffSeconds < 0) return 'just now';
  if (diffSeconds < 60) return `${diffSeconds}s ago`;
  const diffMinutes = Math.round(diffSeconds / 60);
  if (diffMinutes < 60) return `${diffMinutes}m ago`;
  const diffHours = Math.round(diffMinutes / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.round(diffHours / 24);
  return `${diffDays}d ago`;
}

export function defaultIncidentTarget(incidentType: IncidentType): string {
  switch (incidentType) {
    case 'upstream_staleness':
      return 'raw_orders_db';
    case 'volume_drop':
      return 'stg_order_events';
    case 'schema_drift':
      return 'fact_daily_revenue';
    default:
      return 'raw_orders_db';
  }
}

export function computeDeviationPercent(
  baseline: number | null | undefined,
  observed: number | null | undefined,
): number | null {
  if (baseline == null || observed == null || baseline === 0) return null;
  return ((observed - baseline) / Math.abs(baseline)) * 100;
}

export function formatDeviationPercent(deviation: number | null | undefined): string {
  if (deviation == null || !Number.isFinite(deviation)) return 'N/A';
  const sign = deviation > 0 ? '+' : '';
  return `${sign}${deviation.toFixed(0)}%`;
}

export interface SchemaDiff {
  hasDrift: boolean;
  added: string[];
  missing: string[];
}

export function computeSchemaDiff(
  expectedColumns: string[],
  actualColumns: string[],
): SchemaDiff {
  if (expectedColumns.length === 0 && actualColumns.length === 0) {
    return { hasDrift: false, added: [], missing: [] };
  }
  const expectedSet = new Set(expectedColumns);
  const actualSet = new Set(actualColumns);
  const added = actualColumns.filter((c) => !expectedSet.has(c));
  const missing = expectedColumns.filter((c) => !actualSet.has(c));
  return {
    hasDrift: added.length > 0 || missing.length > 0,
    added,
    missing,
  };
}

export function edgeKey(fromAssetId: string, toAssetId: string): string {
  return `${fromAssetId}->${toAssetId}`;
}

export interface PropagationPath {
  nodeIds: Set<string>;
  edgeKeys: Set<string>;
}

export function computePropagationPath(
  edges: LineageEdge[],
  originAssetId: string | null,
  targetAssetIds: string[],
): PropagationPath {
  const nodeIds = new Set<string>();
  const edgeKeys = new Set<string>();
  if (!originAssetId || targetAssetIds.length === 0) {
    return { nodeIds, edgeKeys };
  }

  const adj = new Map<string, string[]>();
  for (const e of edges) {
    const list = adj.get(e.from_asset_id) ?? [];
    list.push(e.to_asset_id);
    adj.set(e.from_asset_id, list);
  }

  for (const target of targetAssetIds) {
    if (target === originAssetId) {
      nodeIds.add(originAssetId);
      continue;
    }
    const queue: string[] = [originAssetId];
    const parent = new Map<string, string | null>([[originAssetId, null]]);
    let found = false;

    while (queue.length > 0) {
      const curr = queue.shift()!;
      if (curr === target) {
        found = true;
        break;
      }
      for (const next of adj.get(curr) ?? []) {
        if (!parent.has(next)) {
          parent.set(next, curr);
          queue.push(next);
        }
      }
    }

    if (found) {
      let step: string | null = target;
      while (step !== null) {
        nodeIds.add(step);
        const prev: string | null = parent.get(step) ?? null;
        if (prev !== null) {
          edgeKeys.add(edgeKey(prev, step));
        }
        step = prev;
      }
    }
  }

  return { nodeIds, edgeKeys };
}

export function findLowestDimension(dimensions: TrustDimensionScore): keyof TrustDimensionScore {
  const entries: Array<[keyof TrustDimensionScore, number]> = [
    ['freshness', dimensions.freshness],
    ['quality', dimensions.quality],
    ['lineage_provenance', dimensions.lineage_provenance],
    ['governance_status', dimensions.governance_status],
  ];
  entries.sort((a, b) => a[1] - b[1]);
  return entries[0][0];
}

export function extractWeightsFromExplanation(explanation: string): string | null {
  const matches = [...explanation.matchAll(/(\w+)=[\d.]+\s*\(weight\s*(\d+%)\)/g)];
  if (matches.length === 0) return null;
  return matches.map((m) => `${m[1].replace(/_/g, ' ')} ${m[2]}`).join(' · ');
}

export interface ReviewFormErrors {
  decision?: string;
  reviewerName?: string;
  note?: string;
}

export function validateReviewForm(input: {
  decision: ReviewDecision | '' | null | undefined;
  reviewerName: string;
  note: string;
}): ReviewFormErrors {
  const errors: ReviewFormErrors = {};
  if (!input.decision) {
    errors.decision = 'Please choose Approve, Reject, or Needs Review.';
  }
  if (!input.reviewerName.trim()) {
    errors.reviewerName = 'Reviewer name is required.';
  }
  if (!input.note.trim()) {
    errors.note = 'A non-empty review note explaining your decision is required.';
  }
  return errors;
}
