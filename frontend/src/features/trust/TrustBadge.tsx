import { AlertTriangle, CheckCircle2, ShieldAlert, ShieldCheck, XCircle } from 'lucide-react';
import { useTrust } from '@/api/queries';
import type { IntendedUse } from '@/api/types';
import { formatIntendedUse, getTrustLabel, getTrustTone } from '@/lib/derive';
import { StatusBadge } from '@/components/StatusBadge';
import { cn } from '@/lib/cn';

export function TrustBadge({
  assetId,
  intendedUse,
  compact = false,
}: {
  assetId: string;
  intendedUse: IntendedUse;
  compact?: boolean;
}) {
  const trustQuery = useTrust(assetId, intendedUse);

  if (trustQuery.isLoading) {
    return <span className="inline-flex h-5 w-16 animate-pulse rounded-full bg-slate-200" />;
  }

  if (trustQuery.isError || !trustQuery.data) {
    return <StatusBadge tone="neutral" label="N/A" />;
  }

  const score = trustQuery.data.trust_score;
  const label = getTrustLabel(score);
  const tone = getTrustTone(score);
  const icon =
    tone === 'healthy' ? (
      <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
    ) : tone === 'warning' ? (
      <AlertTriangle className="h-3 w-3" aria-hidden="true" />
    ) : (
      <XCircle className="h-3 w-3" aria-hidden="true" />
    );

  return (
    <StatusBadge
      tone={tone}
      icon={icon}
      label={compact ? `${Math.round(score * 100)}%` : `${label} · ${score.toFixed(2)}`}
      className={cn(compact && 'font-mono')}
    />
  );
}

export function TrustGauge({
  score,
  intendedUse,
}: {
  score: number;
  intendedUse: IntendedUse;
}) {
  const label = getTrustLabel(score);
  const tone = getTrustTone(score);
  const colorMap = {
    healthy: { stroke: '#059669', text: 'text-emerald-700' },
    warning: { stroke: '#D97706', text: 'text-amber-700' },
    critical: { stroke: '#DC2626', text: 'text-red-700' },
  };
  const style = colorMap[tone];

  const radius = 38;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - Math.max(0, Math.min(1, score)));

  return (
    <div className="flex items-center gap-4">
      <div className="relative h-24 w-24 shrink-0">
        <svg viewBox="0 0 96 96" className="h-24 w-24 -rotate-90" aria-hidden="true">
          <circle cx="48" cy="48" r={radius} stroke="#E2E8F0" strokeWidth="9" fill="none" />
          <circle
            cx="48"
            cy="48"
            r={radius}
            stroke={style.stroke}
            strokeWidth="9"
            fill="none"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
            className="transition-all duration-500"
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className={cn('font-mono text-2xl font-bold', style.text)}>
            {score.toFixed(2)}
          </span>
        </div>
      </div>

      <div className="min-w-0">
        <div className="flex items-center gap-1.5">
          {tone === 'healthy' ? (
            <ShieldCheck className="h-5 w-5 text-emerald-600" aria-hidden="true" />
          ) : tone === 'warning' ? (
            <AlertTriangle className="h-5 w-5 text-amber-600" aria-hidden="true" />
          ) : (
            <ShieldAlert className="h-5 w-5 text-red-600" aria-hidden="true" />
          )}
          <span className={cn('text-lg font-bold tracking-tight', style.text)}>{label}</span>
        </div>
        <p className="mt-0.5 text-xs font-medium text-slate-600">for {formatIntendedUse(intendedUse)}</p>
      </div>
    </div>
  );
}
