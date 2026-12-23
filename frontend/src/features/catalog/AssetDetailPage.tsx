import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, KeyRound, XCircle } from 'lucide-react';
import { useAssetDetail, useFindings } from '@/api/queries';
import { useUiStore } from '@/stores/ui';
import { AssetTypeIcon, formatAssetType } from '@/components/AssetTypeIcon';
import { EmptyState, InlineError, Skeleton } from '@/components/Feedback';
import { FindingStatusBadge, SensitivityBadge, SeverityBadge, StatusBadge } from '@/components/StatusBadge';
import { ObservePanel } from '@/features/diagnosis/ObservePanel';
import { TrustPanel } from '@/features/trust/TrustPanel';
import { LineageGraph } from '@/features/lineage/LineageGraph';
import { cn } from '@/lib/cn';

type DetailTab = 'overview' | 'signals' | 'trust' | 'findings' | 'lineage';

export function AssetDetailPage() {
  const { assetId } = useParams<{ assetId: string }>();
  const setSelectedAssetId = useUiStore((s) => s.setSelectedAssetId);
  const [tab, setTab] = useState<DetailTab>('overview');

  useEffect(() => {
    if (assetId) setSelectedAssetId(assetId);
  }, [assetId, setSelectedAssetId]);

  const detailQuery = useAssetDetail(assetId);
  const findingsQuery = useFindings(assetId ? { asset_id: assetId } : {});

  if (detailQuery.isLoading) {
    return (
      <div className="space-y-4 p-6">
        <Skeleton className="h-24 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (detailQuery.isError || !detailQuery.data) {
    const isNotFound =
      detailQuery.error && 'status' in detailQuery.error && detailQuery.error.status === 404;
    if (isNotFound) {
      return (
        <div className="p-6">
          <EmptyState
            title={`Asset '${assetId}' not found (404)`}
            description="The requested data asset does not exist in the catalog."
            action={
              <Link
                to="/catalog"
                className="rounded-md bg-violet-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-violet-800"
              >
                Back to Catalog
              </Link>
            }
          />
        </div>
      );
    }
    return (
      <div className="p-6">
        <InlineError
          message={detailQuery.error?.message ?? 'Failed to load asset.'}
          onRetry={() => void detailQuery.refetch()}
        />
      </div>
    );
  }

  const asset = detailQuery.data;
  const tabs: Array<{ id: DetailTab; label: string }> = [
    { id: 'overview', label: 'Schema & Governance' },
    { id: 'signals', label: 'Signals' },
    { id: 'trust', label: 'Trust' },
    { id: 'findings', label: `Findings (${findingsQuery.data?.length ?? 0})` },
    { id: 'lineage', label: 'Lineage' },
  ];

  return (
    <div className="space-y-4 p-6">
      <Link
        to="/catalog"
        className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-violet-700"
      >
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
        Back to Catalog
      </Link>

      {/* Header */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <span className="rounded-lg bg-violet-50 p-2.5 text-violet-700">
              <AssetTypeIcon type={asset.asset_type} className="h-5 w-5" />
            </span>
            <div>
              <h1 className="text-xl font-bold text-slate-900">{asset.display_name}</h1>
              <p className="font-mono text-xs text-slate-500">{asset.asset_id}</p>
              <p className="mt-1.5 max-w-2xl text-sm text-slate-600">{asset.description}</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <SensitivityBadge level={asset.sensitivity_level} />
            <StatusBadge tone="neutral" label={formatAssetType(asset.asset_type)} />
          </div>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-3 border-t border-slate-100 pt-3 text-xs text-slate-600">
          <span>
            <strong>Owner:</strong> {asset.owner ?? 'Unassigned'}
          </span>
          <div className="flex flex-wrap gap-1">
            {asset.tags.map((t) => (
              <span
                key={t}
                className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-600"
              >
                #{t}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-1 border-b border-slate-200" role="tablist">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            onClick={() => setTab(t.id)}
            className={cn(
              '-mb-px border-b-2 px-3 py-2 text-xs font-semibold transition',
              tab === t.id
                ? 'border-violet-600 text-violet-700'
                : 'border-transparent text-slate-500 hover:text-slate-800',
            )}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'overview' && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm lg:col-span-2">
            <h2 className="mb-3 text-sm font-semibold text-slate-900">
              Schema Columns ({asset.schema_columns.length})
            </h2>
            {asset.schema_columns.length === 0 ? (
              <p className="text-xs text-slate-500">
                No table columns defined for this {formatAssetType(asset.asset_type)}.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                  <thead className="bg-slate-50 text-[11px] uppercase text-slate-500">
                    <tr>
                      <th className="px-3 py-2">Column</th>
                      <th className="px-3 py-2">Type</th>
                      <th className="px-3 py-2">Constraints</th>
                      <th className="px-3 py-2">Description</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {asset.schema_columns.map((col) => (
                      <tr key={col.name}>
                        <td className="px-3 py-2 font-mono font-semibold text-slate-900">
                          {col.name}
                        </td>
                        <td className="px-3 py-2 font-mono text-slate-600">{col.data_type}</td>
                        <td className="px-3 py-2">
                          <div className="flex flex-wrap gap-1">
                            {col.is_primary_key && (
                              <StatusBadge
                                tone="origin"
                                label="PK"
                                icon={<KeyRound className="h-3 w-3" aria-hidden="true" />}
                              />
                            )}
                            <StatusBadge
                              tone={col.is_nullable ? 'neutral' : 'info'}
                              label={col.is_nullable ? 'Nullable' : 'Not null'}
                            />
                          </div>
                        </td>
                        <td className="px-3 py-2 text-slate-600">{col.description || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="space-y-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="mb-2.5 text-sm font-semibold text-slate-900">Business Terms</h2>
              {asset.business_terms.length === 0 ? (
                <p className="text-xs text-slate-500">No business terms linked.</p>
              ) : (
                <ul className="space-y-2.5">
                  {asset.business_terms.map((bt) => (
                    <li key={bt.term} className="rounded-md bg-slate-50 p-2.5 text-xs">
                      <div className="font-semibold text-slate-900">{bt.term}</div>
                      <p className="mt-0.5 text-slate-600">{bt.definition}</p>
                      {bt.steward && (
                        <p className="mt-1 text-[11px] text-slate-500">Steward: {bt.steward}</p>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="mb-2.5 text-sm font-semibold text-slate-900">Governance Rules</h2>
              {asset.governance_rules.length === 0 ? (
                <p className="text-xs text-slate-500">No governance rules attached.</p>
              ) : (
                <ul className="space-y-2">
                  {asset.governance_rules.map((rule) => (
                    <li key={rule.rule_id} className="rounded-md border border-slate-200 p-2.5 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono font-semibold text-slate-800">
                          {rule.rule_type}
                        </span>
                        <StatusBadge
                          tone={rule.is_compliant ? 'healthy' : 'critical'}
                          label={rule.is_compliant ? 'Compliant' : 'Violation'}
                          icon={
                            rule.is_compliant ? (
                              <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                            ) : (
                              <XCircle className="h-3 w-3" aria-hidden="true" />
                            )
                          }
                        />
                      </div>
                      <p className="mt-1 text-slate-600">{rule.description}</p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}

      {tab === 'signals' && <ObservePanel assetId={asset.asset_id} />}
      {tab === 'trust' && <TrustPanel assetId={asset.asset_id} />}
      {tab === 'lineage' && <LineageGraph heightClass="h-[460px]" />}

      {tab === 'findings' && (
        <div className="space-y-3">
          {(findingsQuery.data ?? []).length === 0 ? (
            <EmptyState
              title="No findings for this asset"
              description="This asset has no pending or historical governance findings."
            />
          ) : (
            (findingsQuery.data ?? []).map((f) => (
              <div
                key={f.finding_id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-white p-4"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <SeverityBadge severity={f.severity} />
                    <FindingStatusBadge status={f.status} />
                  </div>
                  <h3 className="mt-1 text-sm font-semibold text-slate-900">{f.title}</h3>
                  <p className="mt-0.5 text-xs text-slate-600">{f.description}</p>
                </div>
                <Link
                  to={`/governance?finding=${encodeURIComponent(f.finding_id)}`}
                  className="rounded-md bg-violet-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-violet-800"
                >
                  Open review
                </Link>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
