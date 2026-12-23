import { AlertTriangle, CheckCircle2, Compass, SearchCheck, Target } from 'lucide-react';
import { useDiagnosis, useIncidents } from '@/api/queries';
import { useUiStore } from '@/stores/ui';
import { clampConfidence, formatConfidence, formatRelativeTime } from '@/lib/derive';
import { EmptyState, InlineError, Skeleton } from '@/components/Feedback';
import { SeverityBadge, StatusBadge } from '@/components/StatusBadge';
import { cn } from '@/lib/cn';

export function DiagnosePanel() {
  const incidentsQuery = useIncidents();
  const selectedIncidentId = useUiStore((s) => s.selectedIncidentId);
  const setSelectedIncidentId = useUiStore((s) => s.setSelectedIncidentId);
  const setSelectedAssetId = useUiStore((s) => s.setSelectedAssetId);

  const incidents = incidentsQuery.data ?? [];
  const activeIncidentId =
    selectedIncidentId && incidents.some((i) => i.incident_id === selectedIncidentId)
      ? selectedIncidentId
      : incidents[incidents.length - 1]?.incident_id ?? null;

  const diagnosisQuery = useDiagnosis(activeIncidentId);

  if (incidentsQuery.isLoading) {
    return <Skeleton className="h-44 w-full" />;
  }

  if (incidents.length === 0) {
    return (
      <EmptyState
        icon={<SearchCheck className="h-6 w-6" />}
        title="No active incidents"
        description="The data estate is healthy. Use the Demo Controls bar above to inject staleness, volume drop, or schema drift."
      />
    );
  }

  const diagnosis = diagnosisQuery.data;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Root-Cause Diagnosis (Plausible, evidence-supported, not proof)
          </h3>
          <p className="text-xs text-slate-500">
            Evidence-ranked hypotheses with explicit uncertainty and downstream blast radius.
          </p>
        </div>

        {incidents.length > 1 && (
          <select
            aria-label="Select incident for diagnosis"
            value={activeIncidentId ?? ''}
            onChange={(e) => setSelectedIncidentId(e.target.value)}
            className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-800"
          >
            {incidents.map((inc) => (
              <option key={inc.incident_id} value={inc.incident_id}>
                {inc.incident_type} → {inc.target_asset_id}
              </option>
            ))}
          </select>
        )}
      </div>

      {diagnosisQuery.isLoading ? (
        <div className="space-y-2.5">
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-24 w-full" />
        </div>
      ) : diagnosisQuery.isError ? (
        <InlineError
          message={diagnosisQuery.error.message}
          onRetry={() => void diagnosisQuery.refetch()}
        />
      ) : diagnosis ? (
        <div className="space-y-3">
          {/* Root Cause Candidates */}
          <div className="space-y-2.5">
            {diagnosis.root_cause_candidates.map((cand) => {
              const isOrigin = cand.plausibility_rank === 1;
              const pct = Math.round(clampConfidence(cand.confidence_score) * 100);

              return (
                <article
                  key={`${cand.asset_id}-${cand.plausibility_rank}`}
                  className={cn(
                    'rounded-lg border p-3',
                    isOrigin ? 'border-violet-300 bg-violet-50/40' : 'border-slate-200 bg-white',
                  )}
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <StatusBadge
                          tone={isOrigin ? 'origin' : 'neutral'}
                          label={isOrigin ? `Rank #1 · Likely origin` : `Rank #${cand.plausibility_rank}`}
                          icon={<Compass className="h-3 w-3" aria-hidden="true" />}
                        />
                        <button
                          type="button"
                          onClick={() => setSelectedAssetId(cand.asset_id)}
                          className="text-left text-sm font-semibold text-slate-900 hover:text-violet-700 hover:underline"
                        >
                          {cand.display_name}
                        </button>
                      </div>
                      <p className="mt-0.5 font-mono text-[11px] text-slate-500">{cand.asset_id}</p>
                    </div>
                    <div className="w-28 shrink-0 text-right">
                      <div className="text-[10px] font-medium text-slate-500">Confidence</div>
                      <div className="font-mono text-sm font-bold text-slate-900">
                        {formatConfidence(cand.confidence_score)}
                      </div>
                      <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                        <div
                          className={cn(
                            'h-full rounded-full',
                            isOrigin ? 'bg-violet-600' : 'bg-slate-500',
                          )}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  </div>

                  <p className="mt-2 text-xs text-slate-700">{cand.reasoning}</p>

                  {cand.evidence.length > 0 && (
                    <div className="mt-2">
                      <h4 className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                        Supporting evidence
                      </h4>
                      <ul className="mt-1 space-y-1">
                        {cand.evidence.map((ev, i) => (
                          <li
                            key={i}
                            className="flex items-start gap-1.5 text-xs text-slate-700"
                          >
                            <CheckCircle2
                              className="mt-0.5 h-3.5 w-3.5 shrink-0 text-violet-600"
                              aria-hidden="true"
                            />
                            <span>{ev}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Uncertainty note ALWAYS visible, never collapsed */}
                  <div
                    role="note"
                    className="mt-2.5 flex items-start gap-2 rounded-md border border-amber-300 bg-amber-50 px-2.5 py-2 text-xs text-amber-950"
                  >
                    <AlertTriangle
                      className="mt-0.5 h-4 w-4 shrink-0 text-amber-600"
                      aria-hidden="true"
                    />
                    <div>
                      <span className="font-semibold">Uncertainty caveat: </span>
                      <span>{cand.uncertainty_note}</span>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>

          {/* Impacted Assets (Blast Radius) */}
          <div className="rounded-lg border border-slate-200 bg-white p-3">
            <div className="mb-2 flex items-center justify-between gap-2">
              <h4 className="flex items-center gap-1.5 text-xs font-semibold text-slate-800">
                <Target className="h-3.5 w-3.5 text-red-600" aria-hidden="true" />
                Downstream Blast Radius ({diagnosis.impacted_assets.length} impacted asset
                {diagnosis.impacted_assets.length === 1 ? '' : 's'})
              </h4>
              <span className="text-[10px] text-slate-400">
                Diagnosed {formatRelativeTime(diagnosis.diagnosed_at)}
              </span>
            </div>

            {diagnosis.impacted_assets.length === 0 ? (
              <p className="text-xs text-slate-500">No downstream assets impacted.</p>
            ) : (
              <div className="space-y-1.5">
                {diagnosis.impacted_assets.map((imp) => (
                  <button
                    key={imp.asset_id}
                    type="button"
                    onClick={() => setSelectedAssetId(imp.asset_id)}
                    className="flex w-full items-start justify-between gap-2 rounded-md border border-slate-200 bg-slate-50/60 px-2.5 py-2 text-left transition hover:border-violet-300 hover:bg-violet-50/40"
                  >
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="text-xs font-semibold text-slate-900">
                          {imp.display_name}
                        </span>
                        <StatusBadge
                          tone="neutral"
                          label={imp.impact_type === 'direct' ? 'Direct' : 'Indirect downstream'}
                        />
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-600">{imp.explanation}</p>
                    </div>
                    <SeverityBadge severity={imp.severity} />
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
}
