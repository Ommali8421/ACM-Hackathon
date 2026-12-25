import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  Database,
  GitBranch,
  Loader2,
  Play,
  RotateCcw,
  SearchCheck,
  ShieldCheck,
  Zap,
} from 'lucide-react';
import { toast } from 'sonner';
import { useIncidents, useInjectIncident, useResetEstate } from '@/api/queries';
import { ApiError } from '@/api/client';
import { useUiStore } from '@/stores/ui';
import { cn } from '@/lib/cn';

interface DemoStep {
  id: number;
  label: string;
  cue: string;
  icon: typeof Database;
}

const DEMO_STEPS: DemoStep[] = [
  {
    id: 0,
    label: 'Discover',
    cue: 'Show asset owners, schemas, and healthy trust badges across the 5-asset estate.',
    icon: Database,
  },
  {
    id: 1,
    label: 'Connect',
    cue: 'Trace upstream & downstream lineage from Raw Orders to Executive Finance Dashboard.',
    icon: GitBranch,
  },
  {
    id: 2,
    label: 'Inject Failure',
    cue: 'Simulate a failed ingest_orders_cdc run (staleness) and watch live signals turn critical.',
    icon: Zap,
  },
  {
    id: 3,
    label: 'Diagnose',
    cue: 'Inspect ranked root causes, explicit evidence, uncertainty note, and affected reports.',
    icon: SearchCheck,
  },
  {
    id: 4,
    label: 'Review',
    cue: 'TrustDB recommends, a human decides: open a pending finding and record a review note.',
    icon: ShieldCheck,
  },
];

export function GuidedDemoBar() {
  const navigate = useNavigate();
  const [activeStep, setActiveStep] = useState<number>(1);
  const [collapsed, setCollapsed] = useState<boolean>(false);

  const incidentsQuery = useIncidents();
  const injectMutation = useInjectIncident();
  const resetMutation = useResetEstate();

  const setSelectedAssetId = useUiStore((s) => s.setSelectedAssetId);
  const setSelectedIncidentId = useUiStore((s) => s.setSelectedIncidentId);
  const setLineageFocusMode = useUiStore((s) => s.setLineageFocusMode);
  const setSideTab = useUiStore((s) => s.setSideTab);
  const clearSelectionForReset = useUiStore((s) => s.clearSelectionForReset);

  const hasActiveIncident = (incidentsQuery.data?.length ?? 0) > 0;
  const isBusy = injectMutation.isPending || resetMutation.isPending;

  const goToStep = (stepIndex: number) => {
    setActiveStep(stepIndex);

    if (stepIndex === 0) {
      navigate('/catalog');
      return;
    }

    if (stepIndex === 1) {
      setLineageFocusMode('full');
      setSelectedAssetId('exec_finance_dashboard');
      setSideTab('trust');
      navigate('/');
      return;
    }

    if (stepIndex === 2) {
      if (hasActiveIncident) {
        setSelectedAssetId('raw_orders_db');
        setSideTab('observe');
        navigate('/');
        return;
      }
      injectMutation.mutate(
        {
          incident_type: 'upstream_staleness',
          target_asset_id: 'raw_orders_db',
          description:
            'Guided demo: simulated ingest_orders_cdc failure causing upstream staleness.',
        },
        {
          onSuccess: (data) => {
            setSelectedIncidentId(data.incident.incident_id);
            setSelectedAssetId('raw_orders_db');
            setLineageFocusMode('full');
            setSideTab('observe');
            navigate('/');
            toast.warning('Demo incident injected: upstream staleness', {
              description: `${data.diagnosis.root_cause_candidates.length} root-cause candidates · ${data.diagnosis.impacted_assets.length} impacted assets`,
            });
          },
          onError: (err) => {
            toast.error('Failed to inject demo incident', {
              description: err instanceof ApiError ? err.detail : 'Backend error.',
            });
          },
        },
      );
      return;
    }

    if (stepIndex === 3) {
      setSelectedAssetId('exec_finance_dashboard');
      setSideTab('diagnose');
      navigate('/');
      return;
    }

    if (stepIndex === 4) {
      navigate('/governance');
    }
  };

  const handleReset = () => {
    resetMutation.mutate(undefined, {
      onSuccess: () => {
        clearSelectionForReset();
        setActiveStep(1);
        navigate('/');
        toast.success('Demo reset to healthy baseline');
      },
      onError: (err) => {
        toast.error('Reset failed', {
          description: err instanceof ApiError ? err.detail : 'Backend error.',
        });
      },
    });
  };

  const current = DEMO_STEPS[activeStep] ?? DEMO_STEPS[0];

  if (collapsed) {
    return (
      <div className="flex shrink-0 items-center justify-end border-t border-slate-200 bg-slate-950 px-5 py-1.5 text-xs text-slate-200">
        <button
          type="button"
          onClick={() => setCollapsed(false)}
          className="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 font-semibold text-violet-300 transition hover:bg-slate-800 hover:text-white"
        >
          <Play className="h-3 w-3 fill-current" aria-hidden="true" />
          <span>Show Guided Demo Bar</span>
          <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
        </button>
      </div>
    );
  }

  return (
    <div
      role="region"
      aria-label="Guided demo presenter bar"
      className="shrink-0 border-t border-slate-800 bg-slate-950 px-5 py-2.5 text-slate-100 shadow-[0_-4px_20px_rgba(15,23,42,0.12)]"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        {/* Step Pills */}
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="mr-1.5 inline-flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-violet-300">
            <Play className="h-3 w-3 fill-current" aria-hidden="true" />
            Demo
          </span>
          {DEMO_STEPS.map((step, idx) => {
            const Icon = step.icon;
            const isActive = idx === activeStep;
            const isDone = idx < activeStep;
            return (
              <button
                key={step.id}
                type="button"
                disabled={isBusy}
                onClick={() => goToStep(idx)}
                className={cn(
                  'inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold transition disabled:opacity-50',
                  isActive
                    ? 'bg-violet-600 text-white shadow-sm ring-2 ring-violet-400/50'
                    : isDone
                      ? 'bg-slate-800 text-emerald-300 hover:bg-slate-700'
                      : 'bg-slate-900 text-slate-300 hover:bg-slate-800 hover:text-white',
                )}
              >
                {idx === 2 && injectMutation.isPending ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                ) : (
                  <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                )}
                <span>
                  {idx + 1}. {step.label}
                </span>
              </button>
            );
          })}
        </div>

        {/* Navigation Controls */}
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            disabled={isBusy || activeStep === 0}
            onClick={() => goToStep(Math.max(0, activeStep - 1))}
            className="inline-flex h-7 items-center gap-1 rounded-md border border-slate-700 px-2 text-xs font-medium text-slate-200 transition hover:bg-slate-800 disabled:opacity-40"
          >
            <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Prev
          </button>
          <button
            type="button"
            disabled={isBusy || activeStep === DEMO_STEPS.length - 1}
            onClick={() => goToStep(Math.min(DEMO_STEPS.length - 1, activeStep + 1))}
            className="inline-flex h-7 items-center gap-1 rounded-md bg-white px-2.5 text-xs font-semibold text-slate-950 transition hover:bg-slate-200 disabled:opacity-40"
          >
            Next
            <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
          <button
            type="button"
            disabled={isBusy}
            onClick={handleReset}
            title="Reset demo to healthy baseline"
            className="inline-flex h-7 w-7 items-center justify-center rounded-md border border-slate-700 text-slate-300 transition hover:bg-slate-800 hover:text-white disabled:opacity-40"
          >
            {resetMutation.isPending ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
            ) : (
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
            )}
          </button>
          <button
            type="button"
            onClick={() => setCollapsed(true)}
            title="Hide demo bar"
            className="inline-flex h-7 w-7 items-center justify-center rounded-md text-slate-400 transition hover:bg-slate-800 hover:text-white"
          >
            <ChevronDown className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </div>

      <p className="mt-1.5 text-xs text-slate-300">
        <span className="font-semibold text-violet-300">Presenter cue:</span> {current.cue}
      </p>
    </div>
  );
}
