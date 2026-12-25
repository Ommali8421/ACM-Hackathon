import { useState } from 'react';
import { ArrowDownRight, ArrowUpRight, ChevronDown, Shield } from 'lucide-react';
import { useTrust, useTrustCompare } from '@/api/queries';
import type { TrustDimensionScore } from '@/api/types';
import { useUiStore } from '@/stores/ui';
import {
  INTENDED_USE_SHORT_LABELS,
  extractWeightsFromExplanation,
  findLowestDimension,
  formatIntendedUse,
  getTrustLabel,
  getTrustTone,
} from '@/lib/derive';
import { EmptyState, InlineError, Skeleton } from '@/components/Feedback';
import { StatusBadge } from '@/components/StatusBadge';
import { cn } from '@/lib/cn';
import { TrustGauge } from './TrustBadge';

const DIMENSION_META: Array<{ key: keyof TrustDimensionScore; label: string }> = [
  { key: 'freshness', label: 'Freshness' },
  { key: 'quality', label: 'Quality' },
  { key: 'lineage_provenance', label: 'Lineage' },
  { key: 'governance_status', label: 'Governance' },
];

function barColor(value: number): string {
  if (value >= 0.8) return 'bg-emerald-500';
  if (value >= 0.5) return 'bg-amber-500';
  return 'bg-red-500';
}

export function TrustPanel({ assetId }: { assetId: string | null }) {
  const intendedUse = useUiStore((s) => s.intendedUse);
  const setIntendedUse = useUiStore((s) => s.setIntendedUse);
  const [viewMode, setViewMode] = useState<'current' | 'compare'>('current');

  const trustQuery = useTrust(assetId, intendedUse);
  const compareQuery = useTrustCompare(assetId);

  if (!assetId) {
    return (
      <EmptyState
        icon={<Shield className="h-5 w-5" />}
        title="No asset selected"
        description="Click a node in the lineage graph to inspect trust."
      />
    );
  }

  return (
    <div className="space-y-5">
      {viewMode === 'current' ? (
        trustQuery.isLoading ? (
          <div className="space-y-4">
            <Skeleton className="h-20 w-full" />
            <Skeleton className="h-32 w-full" />
          </div>
        ) : trustQuery.isError ? (
          <InlineError
            message={trustQuery.error.message}
            onRetry={() => void trustQuery.refetch()}
          />
        ) : trustQuery.data ? (
          <div className="space-y-5">
            <div className="flex items-start justify-between gap-2">
              <TrustGauge
                score={trustQuery.data.trust_score}
                intendedUse={trustQuery.data.intended_use}
              />
              {trustQuery.data.trust_score_before_incidents != null &&
                Math.abs(
                  trustQuery.data.trust_score - trustQuery.data.trust_score_before_incidents,
                ) > 0.001 &&
                (() => {
                  const delta =
                    trustQuery.data.trust_score - trustQuery.data.trust_score_before_incidents;
                  const isDrop = delta < 0;
                  return (
                    <span
                      className={cn(
                        'inline-flex items-center gap-0.5 rounded-full px-2 py-0.5 font-mono text-xs font-semibold',
                        isDrop ? 'bg-red-50 text-red-700' : 'bg-emerald-50 text-emerald-700',
                      )}
                    >
                      {isDrop ? (
                        <ArrowDownRight className="h-3.5 w-3.5" aria-hidden="true" />
                      ) : (
                        <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                      )}
                      {delta > 0 ? '+' : ''}
                      {delta.toFixed(2)}
                    </span>
                  );
                })()}
            </div>

            {/* 4 Clean Dimension Bars */}
            <div className="space-y-3.5">
              {DIMENSION_META.map(({ key, label }) => {
                const val = trustQuery.data.dimensions[key];
                return (
                  <div key={key} className="space-y-1.5">
                    <div className="flex items-center justify-between text-sm">
                      <span className="font-medium text-slate-700">{label}</span>
                      <span className="font-mono font-bold text-slate-900">
                        {val.toFixed(2)}
                      </span>
                    </div>
                    <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={cn('h-full rounded-full transition-all duration-300', barColor(val))}
                        style={{ width: `${Math.round(Math.max(0, Math.min(1, val)) * 100)}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Progressive disclosure for verbose explanation, weights & thresholds */}
            <details className="group rounded-lg border border-slate-200 bg-slate-50/70">
              <summary className="flex cursor-pointer list-none items-center justify-between px-3.5 py-2.5 text-xs font-medium text-slate-700 hover:text-slate-900">
                <span>Why this score?</span>
                <ChevronDown
                  className="h-3.5 w-3.5 text-slate-400 transition group-open:rotate-180"
                  aria-hidden="true"
                />
              </summary>
              <div className="space-y-2 border-t border-slate-200/70 px-3.5 py-3 text-xs leading-relaxed text-slate-600">
                <p>{trustQuery.data.explanation}</p>
                {trustQuery.data.trust_score_before_incidents != null && (
                  <p className="text-[11px] text-slate-500">
                    Baseline before incidents:{' '}
                    <span className="font-mono font-semibold text-slate-800">
                      {trustQuery.data.trust_score_before_incidents.toFixed(3)}
                    </span>{' '}
                    ({trustQuery.data.active_incidents_count} active incident(s))
                  </p>
                )}
                {(() => {
                  const weightsHint = extractWeightsFromExplanation(trustQuery.data.explanation);
                  return weightsHint ? (
                    <p className="text-[11px] text-slate-500">Weights: {weightsHint}</p>
                  ) : null;
                })()}
                <p className="text-[11px] text-slate-400">
                  Thresholds: ≥0.80 Trusted · 0.50–0.79 Use with caution · &lt;0.50 Not trusted.
                  Unresolved findings reduce Governance (-0.20 pending, -0.10 needs_review).
                </p>
              </div>
            </details>
          </div>
        ) : null
      ) : compareQuery.isLoading ? (
        <Skeleton className="h-52 w-full" />
      ) : compareQuery.isError ? (
        <InlineError
          message={compareQuery.error.message}
          onRetry={() => void compareQuery.refetch()}
        />
      ) : (
        <div className="space-y-2.5">
          {(compareQuery.data ?? []).map((item) => {
            const tone = getTrustTone(item.trust_score);
            const label = getTrustLabel(item.trust_score);
            const lowestDim = findLowestDimension(item.dimensions);
            const isSelected = item.intended_use === intendedUse;

            return (
              <button
                key={item.intended_use}
                type="button"
                onClick={() => {
                  setIntendedUse(item.intended_use);
                  setViewMode('current');
                }}
                className={cn(
                  'w-full rounded-xl border p-3.5 text-left transition',
                  isSelected
                    ? 'border-violet-400 bg-violet-50/40'
                    : 'border-slate-200 bg-white hover:border-slate-300',
                )}
              >
                <div className="flex items-center justify-between gap-2">
                  <div>
                    <div className="text-xs font-semibold text-slate-900">
                      {INTENDED_USE_SHORT_LABELS[item.intended_use]}
                    </div>
                    <div className="text-[11px] text-slate-500">
                      for {formatIntendedUse(item.intended_use)}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-base font-bold text-slate-900">
                      {item.trust_score.toFixed(2)}
                    </span>
                    <StatusBadge tone={tone} label={label} />
                  </div>
                </div>
                <div className="mt-2.5 grid grid-cols-4 gap-1.5 text-[10px]">
                  {DIMENSION_META.map(({ key, label: dimLabel }) => {
                    const isLowest = key === lowestDim && item.dimensions[key] < 0.9;
                    return (
                      <div
                        key={key}
                        className={cn(
                          'rounded-md px-2 py-1',
                          isLowest
                            ? 'bg-red-50 text-red-800 ring-1 ring-red-200'
                            : 'bg-slate-50 text-slate-600',
                        )}
                      >
                        <div>{dimLabel}</div>
                        <div className="font-mono font-semibold text-slate-900">
                          {item.dimensions[key].toFixed(2)}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </button>
            );
          })}
        </div>
      )}

      {/* Subtle footer toggle */}
      <button
        type="button"
        onClick={() => setViewMode((m) => (m === 'current' ? 'compare' : 'current'))}
        className="w-full rounded-lg border border-slate-200 bg-white py-2 text-xs font-medium text-slate-600 transition hover:bg-slate-50 hover:text-slate-900"
      >
        {viewMode === 'current' ? 'Compare across all 3 intended uses' : 'Back to selected use'}
      </button>
    </div>
  );
}
