import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertOctagon,
  AlertTriangle,
  ChevronDown,
  Clock,
  GitBranch,
  Loader2,
  RefreshCw,
  RotateCcw,
  ShieldAlert,
  TrendingDown,
  WifiOff,
  Zap,
} from 'lucide-react';
import { toast } from 'sonner';
import {
  useAssets,
  useHealth,
  useIncidents,
  useInjectIncident,
  useResetEstate,
} from '@/api/queries';
import type { IncidentType, IntendedUse } from '@/api/types';
import { ApiError } from '@/api/client';
import { useUiStore } from '@/stores/ui';
import {
  INTENDED_USE_LABELS,
  defaultIncidentTarget,
  formatRelativeTime,
} from '@/lib/derive';
import { Modal } from '@/components/Modal';

export function IntendedUseSelector() {
  const intendedUse = useUiStore((s) => s.intendedUse);
  const setIntendedUse = useUiStore((s) => s.setIntendedUse);

  return (
    <select
      id="intended-use-selector"
      name="intended_use"
      aria-label="Intended use"
      value={intendedUse}
      onChange={(e) => setIntendedUse(e.target.value as IntendedUse)}
      className="h-9 rounded-lg border border-slate-300 bg-slate-50 px-3 text-xs font-semibold text-slate-800 transition hover:bg-white focus:border-violet-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-violet-100"
    >
      {(Object.keys(INTENDED_USE_LABELS) as IntendedUse[]).map((use) => (
        <option key={use} value={use}>
          {INTENDED_USE_LABELS[use]}
        </option>
      ))}
    </select>
  );
}

export function OfflineBanner() {
  const healthQuery = useHealth();
  if (!healthQuery.isError) return null;

  return (
    <div
      role="alert"
      className="flex items-center justify-between gap-2 bg-red-600 px-5 py-2 text-xs font-medium text-white"
    >
      <div className="flex items-center gap-2">
        <WifiOff className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>Backend API unreachable at localhost:8000</span>
      </div>
      <button
        type="button"
        onClick={() => void healthQuery.refetch()}
        disabled={healthQuery.isFetching}
        className="inline-flex items-center gap-1 rounded bg-white/15 px-2 py-0.5 text-xs font-semibold text-white hover:bg-white/25 disabled:opacity-60"
      >
        <RefreshCw className={`h-3 w-3 ${healthQuery.isFetching ? 'animate-spin' : ''}`} />
        Retry
      </button>
    </div>
  );
}

export function ActiveIncidentBanner() {
  const incidentsQuery = useIncidents();
  const selectedIncidentId = useUiStore((s) => s.selectedIncidentId);
  const setSelectedIncidentId = useUiStore((s) => s.setSelectedIncidentId);
  const setSelectedAssetId = useUiStore((s) => s.setSelectedAssetId);
  const navigate = useNavigate();

  const incidents = incidentsQuery.data ?? [];
  if (incidents.length === 0) return null;

  const active =
    incidents.find((i) => i.incident_id === selectedIncidentId) ?? incidents[incidents.length - 1];

  return (
    <div
      role="status"
      className="flex items-center justify-between gap-3 border-b border-amber-200/80 bg-amber-50/90 px-6 py-1.5 text-xs text-amber-950"
    >
      <div className="flex min-w-0 items-center gap-2">
        <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-600" aria-hidden="true" />
        <span className="truncate">
          <strong>Active incident:</strong> {active.incident_type.replace(/_/g, ' ')} on{' '}
          <code className="font-mono font-medium">{active.target_asset_id}</code> ·{' '}
          <span className="text-amber-800/80">{formatRelativeTime(active.injected_at)}</span>
        </span>
      </div>
      <button
        type="button"
        onClick={() => {
          setSelectedIncidentId(active.incident_id);
          setSelectedAssetId(active.target_asset_id);
          navigate('/');
        }}
        className="shrink-0 font-semibold text-amber-900 underline-offset-2 hover:underline"
      >
        View diagnosis →
      </button>
    </div>
  );
}

const SCENARIO_META: Record<
  IncidentType,
  { label: string; hint: string; description: string; icon: typeof Clock; iconClass: string }
> = {
  upstream_staleness: {
    label: 'Upstream staleness',
    hint: 'Simulates delayed CDC refresh',
    description: 'Simulated upstream CDC staleness exceeding refresh SLA',
    icon: Clock,
    iconClass: 'text-amber-600',
  },
  volume_drop: {
    label: 'Volume drop',
    hint: 'Simulates 65% row-count drop',
    description: 'Simulated 65% row-count volume drop on staging pipeline',
    icon: TrendingDown,
    iconClass: 'text-red-600',
  },
  schema_drift: {
    label: 'Schema drift',
    hint: 'Simulates renamed source column',
    description: 'Simulated upstream column rename breaking downstream transformations',
    icon: GitBranch,
    iconClass: 'text-violet-600',
  },
};

export function DemoControlBar() {
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [targetOverride, setTargetOverride] = useState<string>('');
  const [confirmResetOpen, setConfirmResetOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  const assetsQuery = useAssets();
  const injectMutation = useInjectIncident();
  const resetMutation = useResetEstate();

  const setSelectedIncidentId = useUiStore((s) => s.setSelectedIncidentId);
  const setSelectedAssetId = useUiStore((s) => s.setSelectedAssetId);
  const setLineageFocusMode = useUiStore((s) => s.setLineageFocusMode);
  const clearSelectionForReset = useUiStore((s) => s.clearSelectionForReset);

  const isBusy = injectMutation.isPending || resetMutation.isPending;

  useEffect(() => {
    if (!menuOpen) return;
    const onClickOutside = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', onClickOutside);
    return () => document.removeEventListener('mousedown', onClickOutside);
  }, [menuOpen]);

  const handleInject = (incidentType: IncidentType) => {
    const targetAssetId = targetOverride || defaultIncidentTarget(incidentType);
    const meta = SCENARIO_META[incidentType];
    const description = `${meta.description} targeting ${targetAssetId} (${new Date().toISOString()}).`;
    setMenuOpen(false);

    injectMutation.mutate(
      { incident_type: incidentType, target_asset_id: targetAssetId, description },
      {
        onSuccess: (data) => {
          setSelectedIncidentId(data.incident.incident_id);
          setSelectedAssetId(targetAssetId);
          setLineageFocusMode('full');
          navigate('/');
          toast.warning(`Injected ${meta.label} on ${targetAssetId}`, {
            description: `${data.diagnosis.root_cause_candidates.length} candidate(s) · ${data.diagnosis.impacted_assets.length} impacted`,
            action: data.created_finding_id
              ? {
                  label: 'Review finding',
                  onClick: () =>
                    navigate(`/governance?finding=${encodeURIComponent(data.created_finding_id)}`),
                }
              : undefined,
            duration: 8000,
          });
        },
        onError: (err) => {
          toast.error('Incident injection failed', {
            description: err instanceof ApiError ? err.detail : 'Failed to inject incident.',
          });
        },
      },
    );
  };

  const handleReset = () => {
    resetMutation.mutate(undefined, {
      onSuccess: (res) => {
        setConfirmResetOpen(false);
        clearSelectionForReset();
        setTargetOverride('');
        toast.success('Estate restored to healthy baseline', {
          description: `${res.assets_count} assets · ${res.active_incidents} incidents · ${res.pending_findings} pending findings`,
        });
      },
      onError: (err) => {
        setConfirmResetOpen(false);
        toast.error('Reset failed', {
          description: err instanceof ApiError ? err.detail : 'Failed to reset estate.',
        });
      },
    });
  };

  return (
    <>
      <header className="flex h-16 shrink-0 items-center justify-between gap-4 border-b border-slate-200 bg-white px-6">
        <div className="flex items-center gap-3">
          <span className="text-base font-bold tracking-tight text-slate-900">
            Enterprise Data Trust &amp; Operations
          </span>
        </div>

        <div className="flex items-center gap-2">
          <IntendedUseSelector />

          {/* Single clean Simulate dropdown instead of 4 loud buttons */}
          <div className="relative" ref={menuRef}>
            <button
              type="button"
              disabled={isBusy}
              onClick={() => setMenuOpen((v) => !v)}
              aria-expanded={menuOpen}
              aria-haspopup="menu"
              className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 text-xs font-semibold text-white shadow-sm transition hover:bg-slate-800 disabled:opacity-50"
            >
              {injectMutation.isPending ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
              ) : (
                <Zap className="h-3.5 w-3.5 text-amber-300" aria-hidden="true" />
              )}
              <span>Simulate</span>
              <ChevronDown className="h-3 w-3 opacity-70" aria-hidden="true" />
            </button>

            {menuOpen && (
              <div
                role="menu"
                className="absolute right-0 top-10 z-40 w-72 rounded-xl border border-slate-200 bg-white p-2 shadow-lg"
              >
                <div className="px-2 pb-1.5 pt-1">
                  <label
                    htmlFor="sim-target"
                    className="mb-1 block text-[10px] font-semibold uppercase tracking-wide text-slate-400"
                  >
                    Target asset (optional)
                  </label>
                  <select
                    id="sim-target"
                    value={targetOverride}
                    onChange={(e) => setTargetOverride(e.target.value)}
                    className="w-full rounded-md border border-slate-200 bg-slate-50 px-2 py-1 text-xs text-slate-700"
                  >
                    <option value="">Default per scenario</option>
                    {(assetsQuery.data ?? []).map((a) => (
                      <option key={a.asset_id} value={a.asset_id}>
                        {a.display_name} ({a.asset_id})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="my-1 border-t border-slate-100" />

                {(['upstream_staleness', 'volume_drop', 'schema_drift'] as IncidentType[]).map(
                  (type) => {
                    const meta = SCENARIO_META[type];
                    const Icon = meta.icon;
                    return (
                      <button
                        key={type}
                        type="button"
                        role="menuitem"
                        onClick={() => handleInject(type)}
                        className="flex w-full items-start gap-2.5 rounded-lg px-2.5 py-2 text-left transition hover:bg-slate-50"
                      >
                        <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${meta.iconClass}`} aria-hidden="true" />
                        <span>
                          <span className="block text-xs font-semibold text-slate-900">
                            {meta.label}
                          </span>
                          <span className="block text-[11px] text-slate-500">{meta.hint}</span>
                        </span>
                      </button>
                    );
                  },
                )}
              </div>
            )}
          </div>

          <button
            type="button"
            disabled={isBusy}
            onClick={() => setConfirmResetOpen(true)}
            title="Reset estate to healthy baseline"
            aria-label="Reset Estate"
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-50 hover:text-slate-900 disabled:opacity-50"
          >
            {resetMutation.isPending ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
            ) : (
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
            )}
          </button>
        </div>
      </header>

      <Modal
        open={confirmResetOpen}
        onClose={() => setConfirmResetOpen(false)}
        title="Reset estate to healthy baseline?"
        description="Clears active incidents and restores the 5-asset baseline."
        maxWidthClass="max-w-sm"
      >
        <div className="flex items-start gap-2.5 rounded-lg bg-amber-50 p-3 text-xs text-amber-900">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" aria-hidden="true" />
          <p>In-memory incidents, custom assets, and review decisions will be reset.</p>
        </div>
        <div className="mt-4 flex justify-end gap-2">
          <button
            type="button"
            onClick={() => setConfirmResetOpen(false)}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={resetMutation.isPending}
            onClick={handleReset}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
          >
            {resetMutation.isPending ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
            ) : (
              <AlertOctagon className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            Confirm reset
          </button>
        </div>
      </Modal>
    </>
  );
}
