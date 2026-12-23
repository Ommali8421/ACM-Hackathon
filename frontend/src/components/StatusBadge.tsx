import React from 'react';
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Clock,
  HelpCircle,
  Info,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from 'lucide-react';
import { cn } from '@/lib/cn';

export type BadgeTone = 'healthy' | 'warning' | 'critical' | 'origin' | 'info' | 'neutral';

const TONE_CLASSES: Record<BadgeTone, string> = {
  healthy: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  warning: 'bg-amber-50 text-amber-800 border-amber-200',
  critical: 'bg-red-50 text-red-800 border-red-200',
  origin: 'bg-violet-50 text-violet-800 border-violet-200',
  info: 'bg-sky-50 text-sky-800 border-sky-200',
  neutral: 'bg-slate-100 text-slate-700 border-slate-200',
};

interface StatusBadgeProps {
  tone: BadgeTone;
  label: string;
  icon?: React.ReactNode;
  className?: string;
}

export function StatusBadge({ tone, label, icon, className }: StatusBadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium whitespace-nowrap',
        TONE_CLASSES[tone],
        className,
      )}
    >
      {icon}
      <span>{label}</span>
    </span>
  );
}

export function SeverityBadge({ severity }: { severity: string }) {
  const s = severity.toLowerCase();
  if (s === 'critical' || s === 'high') {
    return (
      <StatusBadge
        tone="critical"
        label={severity.toUpperCase()}
        icon={<AlertCircle className="h-3 w-3" aria-hidden="true" />}
      />
    );
  }
  if (s === 'warning' || s === 'medium') {
    return (
      <StatusBadge
        tone="warning"
        label={severity.toUpperCase()}
        icon={<AlertTriangle className="h-3 w-3" aria-hidden="true" />}
      />
    );
  }
  return (
    <StatusBadge
      tone="info"
      label={severity.toUpperCase()}
      icon={<Info className="h-3 w-3" aria-hidden="true" />}
    />
  );
}

export function FindingStatusBadge({ status }: { status: string }) {
  switch (status) {
    case 'approved':
      return (
        <StatusBadge
          tone="healthy"
          label="Approved"
          icon={<CheckCircle2 className="h-3 w-3" aria-hidden="true" />}
        />
      );
    case 'rejected':
      return (
        <StatusBadge
          tone="critical"
          label="Rejected"
          icon={<XCircle className="h-3 w-3" aria-hidden="true" />}
        />
      );
    case 'needs_review':
      return (
        <StatusBadge
          tone="warning"
          label="Needs review"
          icon={<HelpCircle className="h-3 w-3" aria-hidden="true" />}
        />
      );
    default:
      return (
        <StatusBadge
          tone="origin"
          label="Pending review"
          icon={<Clock className="h-3 w-3" aria-hidden="true" />}
        />
      );
  }
}

export function SensitivityBadge({ level }: { level?: string | null }) {
  const normalized = (level ?? 'internal').toLowerCase();
  if (normalized === 'restricted') {
    return (
      <StatusBadge
        tone="critical"
        label="Restricted"
        icon={<ShieldAlert className="h-3 w-3" aria-hidden="true" />}
      />
    );
  }
  if (normalized === 'confidential') {
    return (
      <StatusBadge
        tone="warning"
        label="Confidential"
        icon={<ShieldAlert className="h-3 w-3" aria-hidden="true" />}
      />
    );
  }
  if (normalized === 'public') {
    return (
      <StatusBadge
        tone="healthy"
        label="Public"
        icon={<ShieldCheck className="h-3 w-3" aria-hidden="true" />}
      />
    );
  }
  return (
    <StatusBadge
      tone="neutral"
      label={level ? level.charAt(0).toUpperCase() + level.slice(1) : 'Internal'}
    />
  );
}
