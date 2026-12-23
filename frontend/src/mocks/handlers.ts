import { http, HttpResponse } from 'msw';
import type {
  ActiveIncident,
  AnomalyResult,
  AssetSummary,
  DiagnosisResponse,
  GovernanceReviewRequest,
  InjectIncidentRequest,
  IntendedUse,
  MetadataIngestRequest,
  SuggestedFinding,
  TrustAssessmentResponse,
} from '@/api/types';
import { createInitialMockState, type MockState } from './fixtures/seed';

export const mockState: MockState = createInitialMockState();

export function resetMockState(): void {
  const fresh = createInitialMockState();
  mockState.assets = fresh.assets;
  mockState.edges = fresh.edges;
  mockState.baselines = fresh.baselines;
  mockState.observations = fresh.observations;
  mockState.findings = fresh.findings;
  mockState.incidents = fresh.incidents;
  mockState.diagnoses = fresh.diagnoses;
  mockState.auditLog = fresh.auditLog;
  mockState.anomalies = fresh.anomalies;
}

const API = 'http://localhost:8000/api/v1';

function computeTrustMock(assetId: string, intendedUse: IntendedUse): TrustAssessmentResponse | null {
  const asset = mockState.assets.find((a) => a.asset_id === assetId);
  if (!asset) return null;

  let governance = 1.0;
  for (const f of mockState.findings.filter((item) => item.asset_id === assetId)) {
    if (f.status === 'pending') governance -= 0.2;
    else if (f.status === 'needs_review') governance -= 0.1;
  }
  governance = Math.max(0, Math.min(1, governance));

  const activeCount = mockState.incidents.length;
  const obs = mockState.observations[assetId]?.[0];
  const base = mockState.baselines[assetId];

  const isFresh =
    !obs ||
    obs.freshness_lag_minutes == null ||
    !base?.expected_refresh_interval_minutes ||
    obs.freshness_lag_minutes <= base.expected_refresh_interval_minutes * 1.5;

  const freshness = isFresh ? 0.95 : 0.35;
  const quality = activeCount > 0 && obs?.row_count && base?.expected_row_count_min && obs.row_count < base.expected_row_count_min ? 0.45 : 0.95;
  const lineage = activeCount > 0 ? 0.65 : 0.98;

  const weights: Record<IntendedUse, { f: number; q: number; l: number; g: number; mult: number }> = {
    executive_financial_reporting: { f: 0.35, q: 0.2, l: 0.15, g: 0.3, mult: 0.48 },
    ml_model_training: { f: 0.2, q: 0.4, l: 0.25, g: 0.15, mult: 0.63 },
    internal_exploratory_analysis: { f: 0.25, q: 0.3, l: 0.25, g: 0.2, mult: 0.93 },
  };
  const w = weights[intendedUse];
  const beforeScore = Math.min(1, 0.95 * w.f + 0.95 * w.q + 0.98 * w.l + governance * w.g);
  const raw = freshness * w.f + quality * w.q + lineage * w.l + governance * w.g;
  const score = activeCount > 0 ? raw * w.mult : raw;

  return {
    asset_id: asset.asset_id,
    display_name: asset.display_name,
    intended_use: intendedUse,
    trust_score: Number(score.toFixed(3)),
    dimensions: {
      freshness: Number(freshness.toFixed(3)),
      quality: Number(quality.toFixed(3)),
      lineage_provenance: Number(lineage.toFixed(3)),
      governance_status: Number(governance.toFixed(3)),
    },
    active_incidents_count: activeCount,
    explanation:
      activeCount > 0
        ? `Trust degraded by ${activeCount} active incident(s) for ${intendedUse.replace(/_/g, ' ')}. Weights: freshness ${Math.round(w.f * 100)}%, quality ${Math.round(w.q * 100)}%, lineage ${Math.round(w.l * 100)}%, governance ${Math.round(w.g * 100)}%.`
        : `Healthy baseline for ${intendedUse.replace(/_/g, ' ')}. Weights: freshness ${Math.round(w.f * 100)}%, quality ${Math.round(w.q * 100)}%, lineage ${Math.round(w.l * 100)}%, governance ${Math.round(w.g * 100)}%.`,
    trust_score_before_incidents: Number(beforeScore.toFixed(3)),
  };
}

export const handlers = [
  http.get('http://localhost:8000/health', () =>
    HttpResponse.json({
      status: 'healthy',
      timestamp: new Date().toISOString(),
      environment: 'development',
      storage_backend: 'memory',
    }),
  ),

  http.get(`${API}/assets`, ({ request }) => {
    const url = new URL(request.url);
    const q = url.searchParams.get('q')?.toLowerCase() ?? '';
    const assetType = url.searchParams.get('asset_type') ?? '';
    const owner = url.searchParams.get('owner')?.toLowerCase() ?? '';
    const tag = url.searchParams.get('tag')?.toLowerCase() ?? '';

    const filtered: AssetSummary[] = mockState.assets
      .filter((a) => (!assetType ? true : a.asset_type === assetType))
      .filter((a) => (!owner ? true : (a.owner ?? '').toLowerCase().includes(owner)))
      .filter((a) => (!tag ? true : a.tags.some((t) => t.toLowerCase() === tag)))
      .filter((a) => {
        if (!q) return true;
        return (
          a.display_name.toLowerCase().includes(q) ||
          (a.description ?? '').toLowerCase().includes(q) ||
          a.tags.some((t) => t.toLowerCase().includes(q)) ||
          a.business_terms.some(
            (bt) => bt.term.toLowerCase().includes(q) || bt.definition.toLowerCase().includes(q),
          )
        );
      })
      .map(({ schema_columns: _s, business_terms: _b, governance_rules: _g, sensitivity_level: _sl, last_accessed_at: _la, ...summary }) => summary);

    return HttpResponse.json(filtered);
  }),

  http.get(`${API}/assets/:assetId`, ({ params }) => {
    const found = mockState.assets.find((a) => a.asset_id === params.assetId);
    if (!found) {
      return HttpResponse.json({ detail: `Asset '${String(params.assetId)}' not found` }, { status: 404 });
    }
    return HttpResponse.json(found);
  }),

  http.get(`${API}/assets/:assetId/signals`, ({ params }) => {
    const assetId = String(params.assetId);
    const found = mockState.assets.find((a) => a.asset_id === assetId);
    if (!found) {
      return HttpResponse.json({ detail: `Asset '${assetId}' not found` }, { status: 404 });
    }
    return HttpResponse.json({
      asset_id: assetId,
      baseline: mockState.baselines[assetId] ?? null,
      recent_observations: mockState.observations[assetId] ?? [],
    });
  }),

  http.post(`${API}/assets/ingest`, async ({ request }) => {
    const body = (await request.json()) as MetadataIngestRequest;
    const exists = mockState.assets.some((a) => a.asset_id === body.asset.asset_id);
    if (exists) {
      mockState.assets = mockState.assets.map((a) =>
        a.asset_id === body.asset.asset_id ? body.asset : a,
      );
    } else {
      mockState.assets.push(body.asset);
    }
    for (const edge of body.upstream_edges) {
      mockState.edges.push({
        from_asset_id: edge.from_asset_id,
        to_asset_id: body.asset.asset_id,
        pipeline_name: edge.pipeline_name ?? null,
        pipeline_schedule: edge.pipeline_schedule ?? null,
        last_run_status: edge.last_run_status ?? 'success',
        last_run_at: edge.last_run_at ?? new Date().toISOString(),
      });
    }
    const autoIds: string[] = [];
    if (
      body.asset.schema_columns.some((c) => /email|phone|ssn|card|password|address/i.test(c.name)) &&
      body.asset.sensitivity_level !== 'restricted'
    ) {
      const id = `finding_pii_${body.asset.asset_id.replace(/\./g, '_')}`;
      mockState.findings.push({
        finding_id: id,
        asset_id: body.asset.asset_id,
        finding_type: 'pii_classification',
        severity: 'warning',
        title: `Potential PII detected in ${body.asset.display_name}`,
        description: 'Detected potential PII columns while sensitivity_level is not restricted.',
        suggested_action: "Update sensitivity_level to 'restricted' if PII is confirmed.",
        status: 'pending',
        detected_at: new Date().toISOString(),
      });
      autoIds.push(id);
    }
    return HttpResponse.json({
      asset_id: body.asset.asset_id,
      status: exists ? 'updated' : 'created',
      edges_added: body.upstream_edges.length,
      baseline_saved: Boolean(body.baseline),
      auto_generated_finding_ids: autoIds,
    });
  }),

  http.get(`${API}/lineage`, () =>
    HttpResponse.json({
      root_asset_id: '',
      nodes: mockState.assets.map((a) => ({
        asset_id: a.asset_id,
        display_name: a.display_name,
        asset_type: a.asset_type,
        owner: a.owner,
      })),
      edges: mockState.edges,
      depth_upstream: 0,
      depth_downstream: 0,
    }),
  ),

  http.get(`${API}/lineage/:assetId`, ({ params }) => {
    const assetId = String(params.assetId);
    const exists = mockState.assets.some((a) => a.asset_id === assetId);
    if (!exists) {
      return HttpResponse.json({ detail: `Asset '${assetId}' not found` }, { status: 404 });
    }
    return HttpResponse.json({
      root_asset_id: assetId,
      nodes: mockState.assets.map((a) => ({
        asset_id: a.asset_id,
        display_name: a.display_name,
        asset_type: a.asset_type,
        owner: a.owner,
      })),
      edges: mockState.edges,
      depth_upstream: 2,
      depth_downstream: 2,
    });
  }),

  http.get(`${API}/observability/anomalies`, ({ request }) => {
    const url = new URL(request.url);
    const assetId = url.searchParams.get('asset_id');
    const anomalousOnly = url.searchParams.get('anomalous_only') === 'true';
    let list: AnomalyResult[] = mockState.anomalies;
    if (assetId) list = list.filter((a) => a.asset_id === assetId);
    if (anomalousOnly) list = list.filter((a) => a.is_anomalous);
    return HttpResponse.json(list);
  }),

  http.get(`${API}/incidents`, () => HttpResponse.json(mockState.incidents)),

  http.post(`${API}/incidents/inject`, async ({ request }) => {
    const body = (await request.json()) as InjectIncidentRequest;
    const nowIso = new Date().toISOString();
    const incId = `inc_${mockState.incidents.length + 1}`;
    const incident: ActiveIncident = {
      incident_id: incId,
      incident_type: body.incident_type,
      target_asset_id: body.target_asset_id,
      description: body.description,
      injected_at: nowIso,
      is_active: true,
    };
    mockState.incidents.push(incident);

    const diagnosis: DiagnosisResponse = {
      incident_id: incId,
      incident_type: body.incident_type,
      target_asset_id: body.target_asset_id,
      root_cause_candidates: [
        {
          asset_id: body.target_asset_id,
          display_name:
            mockState.assets.find((a) => a.asset_id === body.target_asset_id)?.display_name ??
            body.target_asset_id,
          plausibility_rank: 1,
          confidence_score: 0.84,
          evidence: [
            `Observed ${body.incident_type} deviation on ${body.target_asset_id}`,
            'Downstream pipeline health degraded immediately after anomaly',
          ],
          uncertainty_note:
            'This is a plausible evidence-supported explanation based on observed signals, not definitive proof of causality.',
          reasoning: 'Strongest upstream signal deviation aligned with incident timing.',
        },
      ],
      impacted_assets: [
        {
          asset_id: 'fact_daily_revenue',
          display_name: 'Daily Revenue Fact Table',
          impact_type: 'direct',
          severity: 'high',
          explanation: 'Directly consumes degraded upstream data.',
        },
        {
          asset_id: 'exec_finance_dashboard',
          display_name: 'Executive Finance Dashboard',
          impact_type: 'indirect_downstream',
          severity: 'critical',
          explanation: 'Executive reporting KPIs depend on fact_daily_revenue.',
        },
      ],
      diagnosed_at: nowIso,
    };
    mockState.diagnoses[incId] = diagnosis;

    const findingId = `finding_incident_${incId}`;
    const finding: SuggestedFinding = {
      finding_id: findingId,
      asset_id: 'exec_finance_dashboard',
      finding_type: 'quality_alert',
      severity: 'critical',
      title: `Active ${body.incident_type} incident affecting exec_finance_dashboard`,
      description: `Incident ${incId} degraded trust for exec_finance_dashboard.`,
      suggested_action: `Investigate ${body.target_asset_id} and restore pipeline.`,
      status: 'pending',
      detected_at: nowIso,
    };
    mockState.findings.unshift(finding);
    mockState.anomalies = [
      {
        asset_id: body.target_asset_id,
        signal_type: body.incident_type === 'volume_drop' ? 'volume' : body.incident_type === 'schema_drift' ? 'schema' : 'freshness',
        is_anomalous: true,
        severity: 'critical',
        expected_value: 'baseline',
        observed_value: 'degraded',
        explanation: `${body.incident_type} detected on ${body.target_asset_id}`,
        detected_at: nowIso,
      },
    ];
    mockState.auditLog.unshift({
      entry_id: `audit_${incId}`,
      action: 'incident_injected',
      actor: 'Incident Simulator',
      asset_id: body.target_asset_id,
      finding_id: findingId,
      details: `Injected ${body.incident_type} on ${body.target_asset_id}`,
      timestamp: nowIso,
    });

    return HttpResponse.json({ incident, diagnosis, created_finding_id: findingId });
  }),

  http.get(`${API}/incidents/:incidentId/diagnosis`, ({ params }) => {
    const diag = mockState.diagnoses[String(params.incidentId)];
    if (!diag) {
      return HttpResponse.json({ detail: 'Diagnosis not found' }, { status: 404 });
    }
    return HttpResponse.json(diag);
  }),

  http.post(`${API}/incidents/reset`, () => {
    resetMockState();
    return HttpResponse.json({
      status: 'reset_complete',
      message: 'Estate restored to healthy baseline state',
      assets_count: mockState.assets.length,
      active_incidents: 0,
      pending_findings: mockState.findings.filter((f) => f.status === 'pending').length,
    });
  }),

  http.get(`${API}/trust/:assetId/compare`, ({ params }) => {
    const assetId = String(params.assetId);
    const uses: IntendedUse[] = [
      'executive_financial_reporting',
      'ml_model_training',
      'internal_exploratory_analysis',
    ];
    const results = uses.map((u) => computeTrustMock(assetId, u)).filter(Boolean);
    if (results.length === 0) {
      return HttpResponse.json({ detail: `Asset '${assetId}' not found` }, { status: 404 });
    }
    return HttpResponse.json(results);
  }),

  http.get(`${API}/trust/:assetId`, ({ params, request }) => {
    const url = new URL(request.url);
    const intendedUse = (url.searchParams.get('intended_use') ??
      'executive_financial_reporting') as IntendedUse;
    const result = computeTrustMock(String(params.assetId), intendedUse);
    if (!result) {
      return HttpResponse.json({ detail: 'Asset not found' }, { status: 404 });
    }
    return HttpResponse.json(result);
  }),

  http.get(`${API}/governance/findings`, ({ request }) => {
    const url = new URL(request.url);
    const assetId = url.searchParams.get('asset_id');
    const status = url.searchParams.get('status');
    const findingType = url.searchParams.get('finding_type');
    let list = mockState.findings;
    if (assetId) list = list.filter((f) => f.asset_id === assetId);
    if (status) list = list.filter((f) => f.status === status);
    if (findingType) list = list.filter((f) => f.finding_type === findingType);
    return HttpResponse.json(list);
  }),

  http.get(`${API}/governance/findings/:findingId`, ({ params }) => {
    const found = mockState.findings.find((f) => f.finding_id === params.findingId);
    if (!found) {
      return HttpResponse.json({ detail: 'Finding not found' }, { status: 404 });
    }
    return HttpResponse.json(found);
  }),

  http.post(`${API}/governance/findings/:findingId/review`, async ({ params, request }) => {
    const findingId = String(params.findingId);
    const body = (await request.json()) as Partial<GovernanceReviewRequest>;
    if (!body.decision || (body.decision as string) === 'pending') {
      return HttpResponse.json(
        { detail: "Decision cannot be 'pending' — must be approved, rejected, or needs_review" },
        { status: 422 },
      );
    }
    if (!body.reviewer_name?.trim()) {
      return HttpResponse.json(
        { detail: 'Reviewer name cannot be empty or whitespace-only' },
        { status: 422 },
      );
    }
    if (!body.note?.trim()) {
      return HttpResponse.json(
        { detail: 'Review note cannot be empty or whitespace-only' },
        { status: 422 },
      );
    }
    const found = mockState.findings.find((f) => f.finding_id === findingId);
    if (!found) {
      return HttpResponse.json({ detail: 'Finding not found' }, { status: 404 });
    }
    const nowIso = new Date().toISOString();
    found.status = body.decision;
    found.reviewed_at = nowIso;
    found.reviewed_by = body.reviewer_name.trim();
    found.review_note = body.note.trim();

    mockState.auditLog.unshift({
      entry_id: `audit_review_${findingId}_${Date.now()}`,
      action: 'finding_reviewed',
      actor: found.reviewed_by,
      asset_id: found.asset_id,
      finding_id: found.finding_id,
      details: `Marked finding '${found.title}' as ${found.status}. Note: ${found.review_note}`,
      timestamp: nowIso,
    });

    return HttpResponse.json({
      finding_id: found.finding_id,
      asset_id: found.asset_id,
      finding_type: found.finding_type,
      title: found.title,
      status: found.status,
      reviewed_at: nowIso,
      reviewed_by: found.reviewed_by,
      review_note: found.review_note,
    });
  }),

  http.get(`${API}/governance/audit-log`, ({ request }) => {
    const url = new URL(request.url);
    const assetId = url.searchParams.get('asset_id');
    const action = url.searchParams.get('action');
    const actor = url.searchParams.get('actor')?.toLowerCase();
    const findingId = url.searchParams.get('finding_id');
    const limit = Number(url.searchParams.get('limit') ?? '100');

    let list = mockState.auditLog;
    if (assetId) list = list.filter((e) => e.asset_id === assetId);
    if (action) list = list.filter((e) => e.action === action);
    if (actor) list = list.filter((e) => e.actor.toLowerCase().includes(actor));
    if (findingId) list = list.filter((e) => e.finding_id === findingId);
    return HttpResponse.json(list.slice(0, limit));
  }),
];
