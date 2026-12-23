import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ClipboardList } from 'lucide-react';
import { useAuditLog } from '@/api/queries';
import { formatRelativeTime } from '@/lib/derive';
import { EmptyState, InlineError, Skeleton } from '@/components/Feedback';
import { StatusBadge } from '@/components/StatusBadge';

export function AuditLogPage() {
  const [assetId, setAssetId] = useState('');
  const [action, setAction] = useState('');
  const [actor, setActor] = useState('');
  const [findingId, setFindingId] = useState('');
  const [limit, setLimit] = useState(100);

  const auditQuery = useAuditLog({
    asset_id: assetId || undefined,
    action: action || undefined,
    actor: actor || undefined,
    finding_id: findingId || undefined,
    limit,
  });

  const entries = auditQuery.data ?? [];

  return (
    <div className="space-y-4 p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Governance Audit Log</h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Immutable chronological record of incidents, ingestions, and human review decisions.
          </p>
        </div>
        <Link
          to="/governance"
          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          Back to Review Queue
        </Link>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 gap-2 rounded-lg border border-slate-200 bg-white p-3 sm:grid-cols-2 lg:grid-cols-5">
        <input
          type="text"
          aria-label="Filter by asset ID"
          placeholder="Asset ID..."
          value={assetId}
          onChange={(e) => setAssetId(e.target.value)}
          className="rounded-md border border-slate-300 px-2.5 py-1.5 text-xs"
        />
        <select
          aria-label="Filter by action"
          value={action}
          onChange={(e) => setAction(e.target.value)}
          className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
        >
          <option value="">All actions</option>
          <option value="finding_reviewed">finding_reviewed</option>
          <option value="finding_created">finding_created</option>
          <option value="incident_injected">incident_injected</option>
          <option value="asset_ingested">asset_ingested</option>
        </select>
        <input
          type="text"
          aria-label="Filter by actor"
          placeholder="Actor..."
          value={actor}
          onChange={(e) => setActor(e.target.value)}
          className="rounded-md border border-slate-300 px-2.5 py-1.5 text-xs"
        />
        <input
          type="text"
          aria-label="Filter by finding ID"
          placeholder="Finding ID..."
          value={findingId}
          onChange={(e) => setFindingId(e.target.value)}
          className="rounded-md border border-slate-300 px-2.5 py-1.5 text-xs"
        />
        <select
          aria-label="Maximum entries"
          value={limit}
          onChange={(e) => setLimit(Number(e.target.value))}
          className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
        >
          <option value={25}>Last 25</option>
          <option value={50}>Last 50</option>
          <option value={100}>Last 100</option>
          <option value={500}>Last 500</option>
        </select>
      </div>

      {auditQuery.isLoading ? (
        <Skeleton className="h-64 w-full" />
      ) : auditQuery.isError ? (
        <InlineError message={auditQuery.error.message} onRetry={() => void auditQuery.refetch()} />
      ) : entries.length === 0 ? (
        <EmptyState
          icon={<ClipboardList className="h-6 w-6" />}
          title="No audit entries yet"
          description="Inject an incident, ingest an asset, or submit a governance review to see records appear here."
        />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Timestamp</th>
                <th className="px-4 py-2.5">Action</th>
                <th className="px-4 py-2.5">Actor</th>
                <th className="px-4 py-2.5">Asset</th>
                <th className="px-4 py-2.5">Finding</th>
                <th className="px-4 py-2.5">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {entries.map((entry) => (
                <tr key={entry.entry_id} className="hover:bg-slate-50/70">
                  <td className="whitespace-nowrap px-4 py-2.5 font-mono text-[11px] text-slate-600">
                    <div>{new Date(entry.timestamp).toLocaleString()}</div>
                    <div className="text-slate-400">{formatRelativeTime(entry.timestamp)}</div>
                  </td>
                  <td className="whitespace-nowrap px-4 py-2.5">
                    <StatusBadge
                      tone={
                        entry.action === 'finding_reviewed'
                          ? 'healthy'
                          : entry.action === 'incident_injected'
                            ? 'critical'
                            : 'info'
                      }
                      label={entry.action}
                    />
                  </td>
                  <td className="whitespace-nowrap px-4 py-2.5 font-medium text-slate-800">
                    {entry.actor}
                  </td>
                  <td className="whitespace-nowrap px-4 py-2.5 font-mono text-[11px]">
                    {entry.asset_id ? (
                      <Link
                        to={`/catalog/${encodeURIComponent(entry.asset_id)}`}
                        className="text-violet-700 hover:underline"
                      >
                        {entry.asset_id}
                      </Link>
                    ) : (
                      <span className="text-slate-400">—</span>
                    )}
                  </td>
                  <td className="whitespace-nowrap px-4 py-2.5 font-mono text-[11px]">
                    {entry.finding_id ? (
                      <Link
                        to={`/governance?finding=${encodeURIComponent(entry.finding_id)}`}
                        className="text-violet-700 hover:underline"
                      >
                        {entry.finding_id}
                      </Link>
                    ) : (
                      <span className="text-slate-400">—</span>
                    )}
                  </td>
                  <td className="max-w-md px-4 py-2.5 text-slate-700">{entry.details}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
