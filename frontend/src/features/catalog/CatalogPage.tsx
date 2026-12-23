import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, Database, LayoutGrid, List, Plus, Search } from 'lucide-react';
import { useAnomalies, useAssets, useFindings } from '@/api/queries';
import type { AssetSummary } from '@/api/types';
import { useUiStore } from '@/stores/ui';
import { formatIntendedUse } from '@/lib/derive';
import { AssetTypeIcon, formatAssetType } from '@/components/AssetTypeIcon';
import { EmptyState, InlineError, Skeleton } from '@/components/Feedback';
import { StatusBadge } from '@/components/StatusBadge';
import { TrustBadge } from '@/features/trust/TrustBadge';
import { cn } from '@/lib/cn';
import { IngestDialog } from './IngestDialog';

function AssetCard({
  asset,
  anomalyCount,
  pendingFindingsCount,
}: {
  asset: AssetSummary;
  anomalyCount: number;
  pendingFindingsCount: number;
}) {
  const intendedUse = useUiStore((s) => s.intendedUse);
  const setSelectedAssetId = useUiStore((s) => s.setSelectedAssetId);

  return (
    <Link
      to={`/catalog/${encodeURIComponent(asset.asset_id)}`}
      onClick={() => setSelectedAssetId(asset.asset_id)}
      className="group flex flex-col rounded-xl border border-slate-200 bg-white p-5 transition hover:border-slate-300 hover:shadow-sm"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-600 transition group-hover:bg-violet-50 group-hover:text-violet-700">
            <AssetTypeIcon type={asset.asset_type} className="h-4 w-4" />
          </span>
          <div className="min-w-0">
            <h2 className="truncate text-sm font-semibold text-slate-900">
              {asset.display_name}
            </h2>
            <p className="truncate text-xs text-slate-500">
              {formatAssetType(asset.asset_type)} · {asset.owner ?? 'Unassigned'}
            </p>
          </div>
        </div>
      </div>

      <p className="mt-3 line-clamp-2 text-xs leading-relaxed text-slate-600">
        {asset.description || 'No description provided.'}
      </p>

      <div className="mt-auto flex items-center justify-between gap-2 border-t border-slate-100 pt-3.5">
        <TrustBadge assetId={asset.asset_id} intendedUse={intendedUse} />

        <div className="flex items-center gap-2 text-[11px] font-medium">
          {anomalyCount > 0 && (
            <span className="inline-flex items-center gap-1 text-red-600">
              <AlertTriangle className="h-3 w-3" aria-hidden="true" />
              {anomalyCount}
            </span>
          )}
          {pendingFindingsCount > 0 && (
            <span className="text-violet-700">{pendingFindingsCount} pending</span>
          )}
        </div>
      </div>
    </Link>
  );
}

export function CatalogPage() {
  const intendedUse = useUiStore((s) => s.intendedUse);
  const setSelectedAssetId = useUiStore((s) => s.setSelectedAssetId);

  const [searchInput, setSearchInput] = useState('');
  const [debouncedQ, setDebouncedQ] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [ownerFilter, setOwnerFilter] = useState('');
  const [tagFilter, setTagFilter] = useState('');
  const [viewMode, setViewMode] = useState<'grid' | 'table'>('grid');
  const [ingestOpen, setIngestOpen] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedQ(searchInput.trim()), 250);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  const allAssetsQuery = useAssets();
  const filteredQuery = useAssets({
    q: debouncedQ || undefined,
    asset_type: typeFilter || undefined,
    owner: ownerFilter || undefined,
    tag: tagFilter || undefined,
  });
  const anomaliesQuery = useAnomalies({ anomalous_only: true });
  const findingsQuery = useFindings({ status: 'pending' });

  const anomalyCounts = useMemo(() => {
    const map = new Map<string, number>();
    for (const a of anomaliesQuery.data ?? []) {
      map.set(a.asset_id, (map.get(a.asset_id) ?? 0) + 1);
    }
    return map;
  }, [anomaliesQuery.data]);

  const pendingCounts = useMemo(() => {
    const map = new Map<string, number>();
    for (const f of findingsQuery.data ?? []) {
      map.set(f.asset_id, (map.get(f.asset_id) ?? 0) + 1);
    }
    return map;
  }, [findingsQuery.data]);

  const facets = useMemo(() => {
    const types = new Set<string>();
    const owners = new Set<string>();
    const tags = new Set<string>();
    for (const a of allAssetsQuery.data ?? []) {
      types.add(a.asset_type);
      if (a.owner) owners.add(a.owner);
      for (const t of a.tags) tags.add(t);
    }
    return {
      types: Array.from(types).sort(),
      owners: Array.from(owners).sort(),
      tags: Array.from(tags).sort(),
    };
  }, [allAssetsQuery.data]);

  const assets = filteredQuery.data ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-5 p-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Catalog</h1>
          <p className="mt-0.5 text-sm text-slate-500">
            {assets.length} data assets · trust for {formatIntendedUse(intendedUse)}
          </p>
        </div>
        <button
          type="button"
          onClick={() => setIngestOpen(true)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-slate-800"
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          Ingest Asset
        </button>
      </div>

      {/* Minimal Search & Filters Bar */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-[240px] flex-1">
          <Search
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
            aria-hidden="true"
          />
          <input
            type="search"
            aria-label="Search assets"
            placeholder="Search assets, descriptions, business terms..."
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            className="h-9 w-full rounded-lg border border-slate-200 bg-white pl-9 pr-3 text-xs focus:border-violet-500 focus:outline-none focus:ring-2 focus:ring-violet-100"
          />
        </div>

        <select
          aria-label="Filter by asset type"
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="h-9 rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-700"
        >
          <option value="">All types</option>
          {facets.types.map((t) => (
            <option key={t} value={t}>
              {formatAssetType(t)}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter by owner"
          value={ownerFilter}
          onChange={(e) => setOwnerFilter(e.target.value)}
          className="h-9 rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-700"
        >
          <option value="">All owners</option>
          {facets.owners.map((o) => (
            <option key={o} value={o}>
              {o}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter by tag"
          value={tagFilter}
          onChange={(e) => setTagFilter(e.target.value)}
          className="h-9 rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-700"
        >
          <option value="">All tags</option>
          {facets.tags.map((t) => (
            <option key={t} value={t}>
              #{t}
            </option>
          ))}
        </select>

        <div className="inline-flex h-9 items-center rounded-lg border border-slate-200 bg-white p-0.5">
          <button
            type="button"
            aria-label="Grid view"
            onClick={() => setViewMode('grid')}
            className={cn(
              'rounded-md p-1.5 transition',
              viewMode === 'grid' ? 'bg-slate-100 text-slate-900' : 'text-slate-400',
            )}
          >
            <LayoutGrid className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            aria-label="Table view"
            onClick={() => setViewMode('table')}
            className={cn(
              'rounded-md p-1.5 transition',
              viewMode === 'table' ? 'bg-slate-100 text-slate-900' : 'text-slate-400',
            )}
          >
            <List className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {filteredQuery.isLoading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {[1, 2, 3, 4, 5].map((i) => (
            <Skeleton key={i} className="h-40 w-full rounded-xl" />
          ))}
        </div>
      ) : filteredQuery.isError ? (
        <InlineError
          message={filteredQuery.error.message}
          onRetry={() => void filteredQuery.refetch()}
        />
      ) : assets.length === 0 ? (
        <EmptyState
          icon={<Database className="h-6 w-6" />}
          title="No assets found"
          description="Try clearing search or filter criteria."
        />
      ) : viewMode === 'grid' ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {assets.map((asset) => (
            <AssetCard
              key={asset.asset_id}
              asset={asset}
              anomalyCount={anomalyCounts.get(asset.asset_id) ?? 0}
              pendingFindingsCount={pendingCounts.get(asset.asset_id) ?? 0}
            />
          ))}
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="min-w-full divide-y divide-slate-100 text-left text-xs">
            <thead className="bg-slate-50/70 text-[11px] font-medium uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3">Asset</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Owner</th>
                <th className="px-4 py-3">Trust</th>
                <th className="px-4 py-3">Issues</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {assets.map((asset) => {
                const aCount = anomalyCounts.get(asset.asset_id) ?? 0;
                const pCount = pendingCounts.get(asset.asset_id) ?? 0;
                return (
                  <tr key={asset.asset_id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3">
                      <Link
                        to={`/catalog/${encodeURIComponent(asset.asset_id)}`}
                        onClick={() => setSelectedAssetId(asset.asset_id)}
                        className="font-semibold text-slate-900 hover:text-violet-700"
                      >
                        {asset.display_name}
                      </Link>
                      <div className="font-mono text-[10px] text-slate-400">{asset.asset_id}</div>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{formatAssetType(asset.asset_type)}</td>
                    <td className="px-4 py-3 text-slate-600">{asset.owner ?? 'Unassigned'}</td>
                    <td className="px-4 py-3">
                      <TrustBadge assetId={asset.asset_id} intendedUse={intendedUse} />
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1.5">
                        {aCount > 0 && <StatusBadge tone="critical" label={`${aCount} anomaly`} />}
                        {pCount > 0 && <StatusBadge tone="origin" label={`${pCount} pending`} />}
                        {aCount === 0 && pCount === 0 && (
                          <span className="text-slate-400">—</span>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <IngestDialog open={ingestOpen} onClose={() => setIngestOpen(false)} />
    </div>
  );
}
