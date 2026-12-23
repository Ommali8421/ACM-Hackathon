import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { CheckSquare, ShieldCheck } from 'lucide-react';
import { useAssets, useFindings } from '@/api/queries';
import type { FindingStatus, SuggestedFinding } from '@/api/types';
import { formatRelativeTime } from '@/lib/derive';
import { FindingStatusBadge, SeverityBadge } from '@/components/StatusBadge';
import { EmptyState, InlineError, Skeleton } from '@/components/Feedback';
import { cn } from '@/lib/cn';
import { ReviewDialog } from './ReviewDialog';

const STATUS_TABS: Array<{ key: FindingStatus | 'all'; label: string }> = [
  { key: 'all', label: 'All' },
  { key: 'pending', label: 'Pending' },
  { key: 'needs_review', label: 'Needs review' },
  { key: 'approved', label: 'Approved' },
  { key: 'rejected', label: 'Rejected' },
];

export function GovernancePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [statusTab, setStatusTab] = useState<FindingStatus | 'all'>('all');
  const [assetFilter, setAssetFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [activeFinding, setActiveFinding] = useState<SuggestedFinding | null>(null);

  const assetsQuery = useAssets();
  const allFindingsQuery = useFindings();

  const findings = useMemo(() => {
    const list = allFindingsQuery.data ?? [];
    return list.filter((f) => {
      if (statusTab !== 'all' && f.status !== statusTab) return false;
      if (assetFilter && f.asset_id !== assetFilter) return false;
      if (typeFilter && f.finding_type !== typeFilter) return false;
      return true;
    });
  }, [allFindingsQuery.data, statusTab, assetFilter, typeFilter]);

  const counts = useMemo(() => {
    const list = allFindingsQuery.data ?? [];
    return {
      all: list.length,
      pending: list.filter((f) => f.status === 'pending').length,
      needs_review: list.filter((f) => f.status === 'needs_review').length,
      approved: list.filter((f) => f.status === 'approved').length,
      rejected: list.filter((f) => f.status === 'rejected').length,
    };
  }, [allFindingsQuery.data]);

  const findingTypes = useMemo(() => {
    const set = new Set<string>();
    for (const f of allFindingsQuery.data ?? []) {
      set.add(f.finding_type);
    }
    return Array.from(set).sort();
  }, [allFindingsQuery.data]);

  const deepLinkId = searchParams.get('finding');
  useEffect(() => {
    if (!deepLinkId || !allFindingsQuery.data) return;
    const match = allFindingsQuery.data.find((f) => f.finding_id === deepLinkId);
    if (match) setActiveFinding(match);
  }, [deepLinkId, allFindingsQuery.data]);

  const handleCloseDialog = () => {
    setActiveFinding(null);
    if (deepLinkId) {
      const next = new URLSearchParams(searchParams);
      next.delete('finding');
      setSearchParams(next, { replace: true });
    }
  };

  return (
    <div className="mx-auto max-w-5xl space-y-5 p-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Governance Review Queue</h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Findings remain pending until a human approves, rejects, or flags them (-0.20 / -0.10
            governance score impact).
          </p>
        </div>
        <Link
          to="/audit"
          className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          Audit Log →
        </Link>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
        <div className="flex flex-wrap gap-1" role="tablist" aria-label="Finding status filter">
          {STATUS_TABS.map((tab) => (
            <button
              key={tab.key}
              type="button"
              role="tab"
              aria-selected={statusTab === tab.key}
              onClick={() => setStatusTab(tab.key)}
              className={cn(
                'inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium transition',
                statusTab === tab.key
                  ? 'bg-slate-900 text-white'
                  : 'text-slate-600 hover:bg-slate-100',
              )}
            >
              <span>{tab.label}</span>
              <span className="text-[10px] opacity-75">{counts[tab.key]}</span>
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <select
            aria-label="Filter by asset"
            value={assetFilter}
            onChange={(e) => setAssetFilter(e.target.value)}
            className="h-8 rounded-lg border border-slate-200 bg-white px-2 text-xs text-slate-700"
          >
            <option value="">All assets</option>
            {(assetsQuery.data ?? []).map((a) => (
              <option key={a.asset_id} value={a.asset_id}>
                {a.asset_id}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by finding type"
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="h-8 rounded-lg border border-slate-200 bg-white px-2 text-xs text-slate-700"
          >
            <option value="">All types</option>
            {findingTypes.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>
      </div>

      {allFindingsQuery.isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-24 w-full rounded-xl" />
          <Skeleton className="h-24 w-full rounded-xl" />
        </div>
      ) : allFindingsQuery.isError ? (
        <InlineError
          message={allFindingsQuery.error.message}
          onRetry={() => void allFindingsQuery.refetch()}
        />
      ) : findings.length === 0 ? (
        <EmptyState
          icon={<CheckSquare className="h-6 w-6" />}
          title="No findings match your filters"
          description="Try switching status tabs or clearing filters."
        />
      ) : (
        <div className="divide-y divide-slate-200 overflow-hidden rounded-xl border border-slate-200 bg-white">
          {findings.map((finding) => {
            const isDecided = finding.status === 'approved' || finding.status === 'rejected';
            return (
              <article
                key={finding.finding_id}
                className="flex flex-col gap-3 p-5 transition hover:bg-slate-50/50 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="min-w-0 flex-1 space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <SeverityBadge severity={finding.severity} />
                    <FindingStatusBadge status={finding.status} />
                    <span className="font-mono text-[11px] text-slate-500">
                      {finding.asset_id}
                    </span>
                    <span className="text-[11px] text-slate-400">
                      · {formatRelativeTime(finding.detected_at)}
                    </span>
                  </div>

                  <h2 className="text-sm font-semibold text-slate-900">{finding.title}</h2>
                  <p className="line-clamp-1 text-xs text-slate-600">{finding.description}</p>

                  {!isDecided && (
                    <p className="text-[11px] font-medium text-violet-700">
                      AI recommendation, pending human review
                    </p>
                  )}

                  {finding.reviewed_by && (
                    <p className="text-[11px] font-medium text-emerald-700">
                      <span>Reviewed by {finding.reviewed_by}</span>
                      {finding.review_note && ` — “${finding.review_note}”`}
                    </p>
                  )}
                </div>

                <button
                  type="button"
                  onClick={() => setActiveFinding(finding)}
                  className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-slate-800"
                >
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  {isDecided ? 'Update' : 'Review'}
                </button>
              </article>
            );
          })}
        </div>
      )}

      <ReviewDialog finding={activeFinding} onClose={handleCloseDialog} />
    </div>
  );
}
