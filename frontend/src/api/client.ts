import type {
  ActiveIncident,
  AnomalyListParams,
  AnomalyResult,
  AssetDetail,
  AssetListParams,
  AssetSignalsResponse,
  AssetSummary,
  AuditLogEntry,
  AuditLogParams,
  DiagnosisResponse,
  FindingListParams,
  GovernanceReviewRecord,
  GovernanceReviewRequest,
  HealthResponse,
  InjectIncidentRequest,
  InjectIncidentResponse,
  IntendedUse,
  LineageGraphResponse,
  MetadataIngestRequest,
  MetadataIngestResponse,
  ResetEstateResponse,
  SuggestedFinding,
  TrustAssessmentResponse,
} from './types';

export interface ValidationDetailItem {
  loc?: Array<string | number>;
  msg?: string;
  type?: string;
}

interface FastApiErrorBody {
  detail?: string | ValidationDetailItem[];
}

export class ApiError extends Error {
  readonly status: number;
  readonly detail: string;
  readonly fieldErrors: Array<{ field: string; message: string }>;

  constructor(status: number, body: unknown, fallbackMessage?: string) {
    const normalized = normalizeFastApiError(body, fallbackMessage ?? `HTTP ${status}`);
    super(normalized.detail);
    this.name = 'ApiError';
    this.status = status;
    this.detail = normalized.detail;
    this.fieldErrors = normalized.fieldErrors;
  }
}

export function normalizeFastApiError(
  body: unknown,
  fallback = 'Unexpected API error',
): { detail: string; fieldErrors: Array<{ field: string; message: string }> } {
  if (typeof body === 'string' && body.trim()) {
    return { detail: body.trim(), fieldErrors: [] };
  }

  if (body && typeof body === 'object' && 'detail' in body) {
    const rawDetail = (body as FastApiErrorBody).detail;

    if (typeof rawDetail === 'string' && rawDetail.trim()) {
      return { detail: rawDetail.trim(), fieldErrors: [] };
    }

    if (Array.isArray(rawDetail) && rawDetail.length > 0) {
      const fieldErrors = rawDetail.map((item) => {
        const loc = Array.isArray(item.loc)
          ? item.loc.filter((part) => part !== 'body').join('.')
          : 'request';
        const message = typeof item.msg === 'string' ? item.msg : 'Invalid value';
        return { field: loc || 'request', message };
      });
      const detail = fieldErrors.map((e) => `${e.field}: ${e.message}`).join('; ');
      return { detail, fieldErrors };
    }
  }

  return { detail: fallback, fieldErrors: [] };
}

const RAW_API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim() ||
  'http://localhost:8000/api/v1';

export const API_BASE_URL = RAW_API_BASE.replace(/\/+$/, '');
export const API_ORIGIN = API_BASE_URL.replace(/\/api\/v1$/, '');

function buildQuery(params: Record<string, string | number | boolean | undefined | null>): string {
  const sp = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      sp.set(key, String(value));
    }
  }
  const qs = sp.toString();
  return qs ? `?${qs}` : '';
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
        ...init?.headers,
      },
    });
  } catch (err) {
    const message = err instanceof Error ? err.message : 'Network error';
    throw new ApiError(0, { detail: `Unable to reach backend: ${message}` });
  }

  const contentType = response.headers.get('content-type') ?? '';
  const isJson = contentType.includes('application/json');
  const payload: unknown = isJson
    ? await response.json().catch(() => null)
    : await response.text().catch(() => '');

  if (!response.ok) {
    throw new ApiError(response.status, payload, `Request failed with status ${response.status}`);
  }

  return payload as T;
}

export const api = {
  getHealth: (): Promise<HealthResponse> => request<HealthResponse>(`${API_ORIGIN}/health`),

  listAssets: (params: AssetListParams = {}): Promise<AssetSummary[]> =>
    request<AssetSummary[]>(
      `${API_BASE_URL}/assets${buildQuery({
        q: params.q,
        asset_type: params.asset_type,
        owner: params.owner,
        tag: params.tag,
      })}`,
    ),

  getAsset: (assetId: string): Promise<AssetDetail> =>
    request<AssetDetail>(`${API_BASE_URL}/assets/${encodeURIComponent(assetId)}`),

  getAssetSignals: (assetId: string): Promise<AssetSignalsResponse> =>
    request<AssetSignalsResponse>(`${API_BASE_URL}/assets/${encodeURIComponent(assetId)}/signals`),

  ingestAsset: (payload: MetadataIngestRequest): Promise<MetadataIngestResponse> =>
    request<MetadataIngestResponse>(`${API_BASE_URL}/assets/ingest`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getFullLineage: (): Promise<LineageGraphResponse> =>
    request<LineageGraphResponse>(`${API_BASE_URL}/lineage`),

  getAssetLineage: (
    assetId: string,
    depthUpstream = 2,
    depthDownstream = 2,
  ): Promise<LineageGraphResponse> =>
    request<LineageGraphResponse>(
      `${API_BASE_URL}/lineage/${encodeURIComponent(assetId)}${buildQuery({
        depth_upstream: depthUpstream,
        depth_downstream: depthDownstream,
      })}`,
    ),

  getAnomalies: (params: AnomalyListParams = {}): Promise<AnomalyResult[]> =>
    request<AnomalyResult[]>(
      `${API_BASE_URL}/observability/anomalies${buildQuery({
        asset_id: params.asset_id,
        anomalous_only: params.anomalous_only,
      })}`,
    ),

  injectIncident: (payload: InjectIncidentRequest): Promise<InjectIncidentResponse> =>
    request<InjectIncidentResponse>(`${API_BASE_URL}/incidents/inject`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  listIncidents: (): Promise<ActiveIncident[]> =>
    request<ActiveIncident[]>(`${API_BASE_URL}/incidents`),

  getDiagnosis: (incidentId: string): Promise<DiagnosisResponse> =>
    request<DiagnosisResponse>(
      `${API_BASE_URL}/incidents/${encodeURIComponent(incidentId)}/diagnosis`,
    ),

  resetEstate: (): Promise<ResetEstateResponse> =>
    request<ResetEstateResponse>(`${API_BASE_URL}/incidents/reset`, {
      method: 'POST',
    }),

  getTrust: (assetId: string, intendedUse: IntendedUse): Promise<TrustAssessmentResponse> =>
    request<TrustAssessmentResponse>(
      `${API_BASE_URL}/trust/${encodeURIComponent(assetId)}${buildQuery({
        intended_use: intendedUse,
      })}`,
    ),

  compareTrust: (assetId: string): Promise<TrustAssessmentResponse[]> =>
    request<TrustAssessmentResponse[]>(
      `${API_BASE_URL}/trust/${encodeURIComponent(assetId)}/compare`,
    ),

  listFindings: (params: FindingListParams = {}): Promise<SuggestedFinding[]> =>
    request<SuggestedFinding[]>(
      `${API_BASE_URL}/governance/findings${buildQuery({
        asset_id: params.asset_id,
        status: params.status,
        finding_type: params.finding_type,
      })}`,
    ),

  getFinding: (findingId: string): Promise<SuggestedFinding> =>
    request<SuggestedFinding>(
      `${API_BASE_URL}/governance/findings/${encodeURIComponent(findingId)}`,
    ),

  reviewFinding: (
    findingId: string,
    payload: GovernanceReviewRequest,
  ): Promise<GovernanceReviewRecord> =>
    request<GovernanceReviewRecord>(
      `${API_BASE_URL}/governance/findings/${encodeURIComponent(findingId)}/review`,
      {
        method: 'POST',
        body: JSON.stringify(payload),
      },
    ),

  getAuditLog: (params: AuditLogParams = {}): Promise<AuditLogEntry[]> =>
    request<AuditLogEntry[]>(
      `${API_BASE_URL}/governance/audit-log${buildQuery({
        asset_id: params.asset_id,
        action: params.action,
        actor: params.actor,
        finding_id: params.finding_id,
        limit: params.limit,
      })}`,
    ),
};
