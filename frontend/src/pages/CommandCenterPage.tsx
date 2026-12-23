import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, ExternalLink, SearchCheck, Shield } from 'lucide-react';
import { useAssetDetail } from '@/api/queries';
import { useUiStore } from '@/stores/ui';
import { ErrorBoundary } from '@/components/Feedback';
import { LineageGraph } from '@/features/lineage/LineageGraph';
import { TrustPanel } from '@/features/trust/TrustPanel';
import { DiagnosePanel } from '@/features/diagnosis/DiagnosePanel';
import { ObservePanel } from '@/features/diagnosis/ObservePanel';
import { cn } from '@/lib/cn';

type SideTab = 'trust' | 'diagnose' | 'observe';

export function CommandCenterPage() {
  const selectedAssetId = useUiStore((s) => s.selectedAssetId);
  const [sideTab, setSideTab] = useState<SideTab>('trust');
  const detailQuery = useAssetDetail(selectedAssetId);
  const asset = detailQuery.data;

  return (
    <div className="flex h-[calc(100vh-3.5rem)] min-h-[580px] flex-col gap-5 p-6 lg:flex-row">
      {/* Main Canvas: Clean Lineage Graph */}
      <div className="flex min-h-[380px] min-w-0 flex-1 flex-col">
        <ErrorBoundary title="Lineage graph failed to render">
          <LineageGraph heightClass="h-full min-h-[420px]" />
        </ErrorBoundary>
      </div>

      {/* Focused Right Inspector */}
      <aside className="flex w-full shrink-0 flex-col overflow-hidden rounded-xl border border-slate-200 bg-white lg:w-[400px] xl:w-[430px]">
        {/* Compact Asset Header */}
        <div className="flex items-start justify-between gap-3 border-b border-slate-100 px-5 py-4">
          <div className="min-w-0">
            <h1 className="truncate text-base font-semibold text-slate-900">
              {asset?.display_name ?? selectedAssetId ?? 'Select an asset'}
            </h1>
            {asset && (
              <p className="mt-0.5 truncate text-xs text-slate-500">
                {asset.owner ?? 'Unassigned'} · <span className="font-mono">{asset.asset_id}</span>
              </p>
            )}
          </div>
          {asset && (
            <Link
              to={`/catalog/${encodeURIComponent(asset.asset_id)}`}
              className="inline-flex shrink-0 items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
            >
              Details
              <ExternalLink className="h-3 w-3" aria-hidden="true" />
            </Link>
          )}
        </div>

        {/* Clean Tab Bar */}
        <div className="grid grid-cols-3 border-b border-slate-100 px-3" role="tablist">
          {(
            [
              { id: 'trust', label: 'Trust', icon: Shield },
              { id: 'diagnose', label: 'Diagnose', icon: SearchCheck },
              { id: 'observe', label: 'Observe', icon: Activity },
            ] as const
          ).map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={sideTab === id}
              onClick={() => setSideTab(id)}
              className={cn(
                '-mb-px inline-flex items-center justify-center gap-1.5 border-b-2 py-2.5 text-xs font-semibold transition',
                sideTab === id
                  ? 'border-violet-600 text-violet-700'
                  : 'border-transparent text-slate-500 hover:text-slate-800',
              )}
            >
              <Icon className="h-3.5 w-3.5" aria-hidden="true" />
              <span>{label}</span>
            </button>
          ))}
        </div>

        {/* Scrollable Inspector Body */}
        <div className="flex-1 overflow-y-auto p-5">
          {sideTab === 'trust' && (
            <ErrorBoundary title="Trust panel failed to render">
              <TrustPanel assetId={selectedAssetId} />
            </ErrorBoundary>
          )}
          {sideTab === 'diagnose' && (
            <ErrorBoundary title="Diagnosis panel failed to render">
              <DiagnosePanel />
            </ErrorBoundary>
          )}
          {sideTab === 'observe' && (
            <ErrorBoundary title="Observability panel failed to render">
              <ObservePanel assetId={selectedAssetId} />
            </ErrorBoundary>
          )}
        </div>
      </aside>
    </div>
  );
}
