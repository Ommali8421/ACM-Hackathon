import { useMemo } from 'react';
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Clock,
  Database,
  GitBranch,
  Percent,
} from 'lucide-react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useAnomalies, useAssetSignals, useIncidents } from '@/api/queries';
import type { AnomalyResult } from '@/api/types';
import {
  computeDeviationPercent,
  computeSchemaDiff,
  formatDeviationPercent,
  formatRelativeTime,
} from '@/lib/derive';
import { EmptyState, InlineError, Skeleton } from '@/components/Feedback';
import { SeverityBadge, StatusBadge } from '@/components/StatusBadge';
import { cn } from '@/lib/cn';

function findAnomaly(anomalies: AnomalyResult[], signalType: string): AnomalyResult | undefined {
  return anomalies.find((a) => a.signal_type === signalType);
}

function SignalTrendChart({
  data,
  dataKey,
  color,
  referenceValue,
  referenceLabel,
  unit,
}: {
  data: Array<Record<string, string | number | null>>;
  dataKey: string;
  color: string;
  referenceValue?: number | null;
  referenceLabel?: string;
  unit?: string;
}) {
  const validPoints = data.filter((d) => typeof d[dataKey] === 'number');
  if (validPoints.length === 0) {
    return (
      <div className="flex h-20 items-center justify-center rounded border border-dashed border-slate-200 bg-slate-50 text-[11px] text-slate-400">
        No numeric observations for this signal
      </div>
    );
  }

  return (
    <div className="h-24 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 32, left: -16, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
          <XAxis dataKey="timeLabel" tick={{ fontSize: 10, fill: '#64748B' }} />
          <YAxis tick={{ fontSize: 10, fill: '#64748B' }} />
          <Tooltip
            contentStyle={{ fontSize: '11px', borderRadius: '6px', borderColor: '#CBD5E1' }}
            formatter={(val: unknown) => [
              `${typeof val === 'number' ? val.toLocaleString() : String(val)}${unit ?? ''}`,
              dataKey,
            ]}
          />
          {referenceValue != null && (
            <ReferenceLine
              y={referenceValue}
              stroke="#64748B"
              strokeDasharray="4 4"
              label={{
                value: referenceLabel ?? `base ${referenceValue}`,
                position: 'right',
                fill: '#475569',
                fontSize: 9,
              }}
            />
          )}
          <Line
            type="monotone"
            dataKey={dataKey}
            stroke={color}
            strokeWidth={2}
            dot={{ r: 3 }}
            activeDot={{ r: 4 }}
            connectNulls
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ObservePanel({ assetId }: { assetId: string | null }) {
  const signalsQuery = useAssetSignals(assetId);
  const anomaliesQuery = useAnomalies(
    assetId ? { asset_id: assetId, anomalous_only: false } : {},
  );
  const incidentsQuery = useIncidents();
  const hasActiveIncident = (incidentsQuery.data?.length ?? 0) > 0;

  const estateAnomaliesQuery = useAnomalies(
    { anomalous_only: true },
    hasActiveIncident ? 5000 : false,
  );

  const chartData = useMemo(() => {
    const obs = [...(signalsQuery.data?.recent_observations ?? [])].sort(
      (a, b) => Date.parse(a.observed_at) - Date.parse(b.observed_at),
    );
    return obs.map((o) => ({
      timeLabel: new Date(o.observed_at).toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit',
      }),
      freshness: o.freshness_lag_minutes ?? null,
      volume: o.row_count ?? null,
      schema: o.actual_column_count ?? null,
      quality: o.null_rate != null ? Number((o.null_rate * 100).toFixed(2)) : null,
    }));
  }, [signalsQuery.data]);

  if (!assetId) {
    return (
      <EmptyState
        icon={<Activity className="h-6 w-6" />}
        title="No asset selected"
        description="Select an asset to inspect freshness, volume, schema, and null-rate signals."
      />
    );
  }

  if (signalsQuery.isLoading) {
    return (
      <div className="space-y-3">
        <Skeleton className="h-28 w-full" />
        <Skeleton className="h-28 w-full" />
      </div>
    );
  }

  if (signalsQuery.isError) {
    return (
      <InlineError
        message={signalsQuery.error.message}
        onRetry={() => void signalsQuery.refetch()}
      />
    );
  }

  const baseline = signalsQuery.data?.baseline ?? null;
  const latest = signalsQuery.data?.recent_observations?.[0] ?? null;
  const anomalies = anomaliesQuery.data ?? [];

  const freshnessAnomaly = findAnomaly(anomalies, 'freshness');
  const volumeAnomaly = findAnomaly(anomalies, 'volume');
  const schemaAnomaly = findAnomaly(anomalies, 'schema');
  const qualityAnomaly = findAnomaly(anomalies, 'quality');

  const freshnessDev = computeDeviationPercent(
    baseline?.expected_refresh_interval_minutes,
    latest?.freshness_lag_minutes,
  );
  const volumeMid =
    baseline?.expected_row_count_min != null && baseline?.expected_row_count_max != null
      ? (baseline.expected_row_count_min + baseline.expected_row_count_max) / 2
      : baseline?.expected_row_count_min ?? baseline?.expected_row_count_max ?? null;
  const volumeDev = computeDeviationPercent(volumeMid, latest?.row_count);
  const qualityDev =
    baseline?.expected_null_rate_max != null && latest?.null_rate != null
      ? baseline.expected_null_rate_max > 0
        ? computeDeviationPercent(baseline.expected_null_rate_max, latest.null_rate)
        : latest.null_rate > 0
          ? 100
          : 0
      : null;

  const schemaDiff = computeSchemaDiff(
    baseline?.expected_column_names ?? [],
    latest?.actual_column_names ?? [],
  );

  const cards = [
    {
      key: 'freshness',
      title: 'Freshness',
      icon: Clock,
      anomaly: freshnessAnomaly,
      baselineText:
        baseline?.expected_refresh_interval_minutes != null
          ? `≤ ${baseline.expected_refresh_interval_minutes} min`
          : 'N/A',
      observedText:
        latest?.freshness_lag_minutes != null ? `${latest.freshness_lag_minutes} min lag` : 'N/A',
      deviationText: formatDeviationPercent(freshnessDev),
      chart: (
        <SignalTrendChart
          data={chartData}
          dataKey="freshness"
          color={freshnessAnomaly?.is_anomalous ? '#DC2626' : '#059669'}
          referenceValue={baseline?.expected_refresh_interval_minutes}
          referenceLabel="SLA"
          unit="m"
        />
      ),
    },
    {
      key: 'volume',
      title: 'Volume (Rows)',
      icon: Database,
      anomaly: volumeAnomaly,
      baselineText:
        baseline?.expected_row_count_min != null || baseline?.expected_row_count_max != null
          ? `${(baseline?.expected_row_count_min ?? 0).toLocaleString()} – ${(baseline?.expected_row_count_max ?? 0).toLocaleString()}`
          : 'N/A',
      observedText: latest?.row_count != null ? latest.row_count.toLocaleString() : 'N/A',
      deviationText: formatDeviationPercent(volumeDev),
      chart: (
        <SignalTrendChart
          data={chartData}
          dataKey="volume"
          color={volumeAnomaly?.is_anomalous ? '#DC2626' : '#059669'}
          referenceValue={baseline?.expected_row_count_min}
          referenceLabel="min"
        />
      ),
    },
    {
      key: 'schema',
      title: 'Schema',
      icon: GitBranch,
      anomaly: schemaAnomaly,
      baselineText:
        baseline?.expected_column_count != null
          ? `${baseline.expected_column_count} cols`
          : 'N/A',
      observedText:
        latest?.actual_column_count != null ? `${latest.actual_column_count} cols` : 'N/A',
      deviationText: schemaDiff.hasDrift
        ? `+${schemaDiff.added.length} / -${schemaDiff.missing.length}`
        : '0%',
      extra: schemaDiff.hasDrift ? (
        <div className="flex flex-wrap gap-1 text-[11px]">
          {schemaDiff.added.map((col) => (
            <span
              key={`add-${col}`}
              className="rounded border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 font-mono text-emerald-800"
            >
              + {col}
            </span>
          ))}
          {schemaDiff.missing.map((col) => (
            <span
              key={`rem-${col}`}
              className="rounded border border-red-200 bg-red-50 px-1.5 py-0.5 font-mono text-red-800"
            >
              - {col}
            </span>
          ))}
        </div>
      ) : null,
      chart: (
        <SignalTrendChart
          data={chartData}
          dataKey="schema"
          color={schemaAnomaly?.is_anomalous ? '#7C3AED' : '#059669'}
          referenceValue={baseline?.expected_column_count}
          referenceLabel="expected"
          unit=" cols"
        />
      ),
    },
    {
      key: 'quality',
      title: 'Quality (Null Rate)',
      icon: Percent,
      anomaly: qualityAnomaly,
      baselineText:
        baseline?.expected_null_rate_max != null
          ? `≤ ${(baseline.expected_null_rate_max * 100).toFixed(2)}%`
          : 'N/A',
      observedText: latest?.null_rate != null ? `${(latest.null_rate * 100).toFixed(2)}%` : 'N/A',
      deviationText: formatDeviationPercent(qualityDev),
      chart: (
        <SignalTrendChart
          data={chartData}
          dataKey="quality"
          color={qualityAnomaly?.is_anomalous ? '#DC2626' : '#059669'}
          referenceValue={
            baseline?.expected_null_rate_max != null
              ? Number((baseline.expected_null_rate_max * 100).toFixed(2))
              : null
          }
          referenceLabel="max"
          unit="%"
        />
      ),
    },
  ];

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">Quality Signals (Observe)</h3>
          <p className="text-xs text-slate-500">
            Baseline vs latest observation for{' '}
            <span className="font-mono text-slate-700">{assetId}</span>
            {latest && ` · observed ${formatRelativeTime(latest.observed_at)}`}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3">
        {cards.map((card) => {
          const Icon = card.icon;
          const isAnomalous = Boolean(card.anomaly?.is_anomalous);
          return (
            <div
              key={card.key}
              className={cn(
                'space-y-2 rounded-lg border p-3',
                isAnomalous ? 'border-red-200 bg-red-50/30' : 'border-slate-200 bg-white',
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-800">
                  <Icon className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
                  <span>{card.title}</span>
                </div>
                {card.anomaly ? (
                  isAnomalous ? (
                    <SeverityBadge severity={card.anomaly.severity} />
                  ) : (
                    <StatusBadge
                      tone="healthy"
                      label="Healthy"
                      icon={<CheckCircle2 className="h-3 w-3" aria-hidden="true" />}
                    />
                  )
                ) : (
                  <StatusBadge tone="neutral" label="No check" />
                )}
              </div>

              <div className="grid grid-cols-3 gap-1.5 text-[11px]">
                <div className="rounded bg-slate-50 px-2 py-1">
                  <div className="text-slate-400">Baseline</div>
                  <div className="truncate font-mono font-medium text-slate-700">
                    {card.baselineText}
                  </div>
                </div>
                <div className="rounded bg-slate-50 px-2 py-1">
                  <div className="text-slate-400">Observed</div>
                  <div className="truncate font-mono font-semibold text-slate-900">
                    {card.observedText}
                  </div>
                </div>
                <div className="rounded bg-slate-50 px-2 py-1">
                  <div className="text-slate-400">Dev</div>
                  <div
                    className={cn(
                      'truncate font-mono font-semibold',
                      isAnomalous ? 'text-red-700' : 'text-slate-700',
                    )}
                  >
                    {card.deviationText}
                  </div>
                </div>
              </div>

              {card.extra}

              {card.chart}

              {card.anomaly?.explanation && (
                <p className="text-[11px] leading-snug text-slate-600">
                  {card.anomaly.explanation}
                </p>
              )}
            </div>
          );
        })}
      </div>

      {/* Estate-wide anomaly feed */}
      <div className="rounded-lg border border-slate-200 bg-white p-3">
        <div className="mb-2 flex items-center justify-between gap-2">
          <h4 className="flex items-center gap-1.5 text-xs font-semibold text-slate-800">
            <AlertCircle className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
            Estate-Wide Anomaly Feed
          </h4>
          {hasActiveIncident && (
            <span className="text-[10px] font-medium text-amber-700">Polling every 5s</span>
          )}
        </div>
        {(estateAnomaliesQuery.data?.length ?? 0) === 0 ? (
          <p className="text-xs text-slate-500">All signals across the estate are within baseline.</p>
        ) : (
          <ul className="space-y-1.5">
            {(estateAnomaliesQuery.data ?? []).map((a, idx) => (
              <li
                key={`${a.asset_id}-${a.signal_type}-${idx}`}
                className="flex items-start justify-between gap-2 rounded border border-red-100 bg-red-50/50 px-2.5 py-1.5 text-xs"
              >
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <SeverityBadge severity={a.severity} />
                    <span className="font-mono font-semibold text-slate-900">{a.asset_id}</span>
                    <span className="text-slate-500">· {a.signal_type}</span>
                  </div>
                  <p className="mt-0.5 text-[11px] text-slate-700">{a.explanation}</p>
                </div>
                <span className="shrink-0 text-[10px] text-slate-400">
                  {formatRelativeTime(a.detected_at)}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
