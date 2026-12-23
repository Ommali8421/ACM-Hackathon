import { useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, Loader2, Upload } from 'lucide-react';
import { toast } from 'sonner';
import { useIngestAsset } from '@/api/queries';
import { ApiError } from '@/api/client';
import type { MetadataIngestRequest, MetadataIngestResponse } from '@/api/types';
import { Modal } from '@/components/Modal';

const SAMPLE_PAYLOAD: MetadataIngestRequest = {
  asset: {
    asset_id: 'analytics.marketing_attribution_mart',
    asset_type: 'table',
    display_name: 'Marketing Attribution Mart',
    description:
      'Aggregated marketing campaign performance metrics with customer attribution data for ROI analysis',
    owner: 'TBD',
    tags: ['marketing', 'analytics', 'pii-sensitive'],
    schema_columns: [
      {
        name: 'campaign_id',
        data_type: 'VARCHAR(255)',
        is_nullable: false,
        is_primary_key: true,
        description: 'Unique campaign identifier',
      },
      {
        name: 'customer_email',
        data_type: 'VARCHAR(255)',
        is_nullable: true,
        is_primary_key: false,
        description: 'Customer email for attribution (PII)',
      },
      {
        name: 'customer_phone',
        data_type: 'VARCHAR(50)',
        is_nullable: true,
        is_primary_key: false,
        description: 'Customer phone number for attribution (PII)',
      },
      {
        name: 'total_revenue',
        data_type: 'DECIMAL(15,2)',
        is_nullable: false,
        is_primary_key: false,
        description: 'Total revenue attributed to campaign',
      },
    ],
    business_terms: [
      {
        term: 'Attribution',
        definition: 'Assigning credit for a conversion event to a marketing campaign',
        steward: 'Marketing Analytics Team',
      },
    ],
    governance_rules: [
      {
        rule_id: 'GDPR-EMAIL-MASKING',
        rule_type: 'masking',
        description: 'Customer email must be masked in non-production environments',
        is_compliant: true,
      },
    ],
    sensitivity_level: 'internal',
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    last_accessed_at: new Date().toISOString(),
  },
  upstream_edges: [
    {
      from_asset_id: 'fact_daily_revenue',
      pipeline_name: 'marketing_attribution_aggregator',
      pipeline_schedule: '0 2 * * *',
      last_run_status: 'success',
      last_run_at: new Date().toISOString(),
    },
  ],
  baseline: {
    expected_refresh_interval_minutes: 1440,
    expected_row_count_min: 50,
    expected_row_count_max: 5000,
    expected_column_count: 4,
    expected_column_names: ['campaign_id', 'customer_email', 'customer_phone', 'total_revenue'],
    expected_null_rate_max: 0.15,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  },
};

export function IngestDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [jsonText, setJsonText] = useState(() => JSON.stringify(SAMPLE_PAYLOAD, null, 2));
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<MetadataIngestResponse | null>(null);

  const ingestMutation = useIngestAsset();

  const handleClose = () => {
    setError(null);
    setResult(null);
    onClose();
  };

  const handleSubmit = () => {
    setError(null);
    setResult(null);
    let parsed: MetadataIngestRequest;
    try {
      parsed = JSON.parse(jsonText) as MetadataIngestRequest;
    } catch (err) {
      setError(`Invalid JSON: ${err instanceof Error ? err.message : 'parse failed'}`);
      return;
    }

    ingestMutation.mutate(parsed, {
      onSuccess: (res) => {
        setResult(res);
        toast.success(`Asset ${res.status}: ${res.asset_id}`, {
          description: `${res.edges_added} edge(s) added · ${res.auto_generated_finding_ids.length} pending finding(s) created`,
        });
      },
      onError: (err) => {
        setError(err instanceof ApiError ? err.detail : 'Ingestion failed.');
      },
    });
  };

  return (
    <Modal
      open={open}
      onClose={handleClose}
      title="Ingest Data Asset Metadata"
      description="POST /api/v1/assets/ingest — automatically creates pending PII and ownership findings (never auto-approved)."
      maxWidthClass="max-w-2xl"
    >
      <div className="space-y-3">
        <textarea
          aria-label="Asset ingest JSON payload"
          rows={15}
          value={jsonText}
          onChange={(e) => setJsonText(e.target.value)}
          spellCheck={false}
          className="w-full rounded-md border border-slate-300 bg-slate-950 p-3 font-mono text-xs text-slate-100 focus:border-violet-500 focus:outline-none focus:ring-2 focus:ring-violet-200"
        />

        {error && (
          <div
            role="alert"
            className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-800"
          >
            {error}
          </div>
        )}

        {result && (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-950">
            <div className="flex items-center gap-1.5 font-semibold">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" aria-hidden="true" />
              <span>
                {result.status.toUpperCase()}: <code className="font-mono">{result.asset_id}</code>
              </span>
            </div>
            <p className="mt-1">
              Edges added: <strong>{result.edges_added}</strong> · Baseline saved:{' '}
              <strong>{result.baseline_saved ? 'Yes' : 'No'}</strong>
            </p>
            {result.auto_generated_finding_ids.length > 0 && (
              <div className="mt-2">
                <p className="font-semibold">Auto-generated pending findings:</p>
                <ul className="mt-1 list-inside list-disc space-y-0.5">
                  {result.auto_generated_finding_ids.map((id) => (
                    <li key={id}>
                      <Link
                        to={`/governance?finding=${encodeURIComponent(id)}`}
                        onClick={handleClose}
                        className="font-mono text-violet-700 hover:underline"
                      >
                        {id}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        <div className="flex items-center justify-end gap-2 pt-2">
          <button
            type="button"
            onClick={() => setJsonText(JSON.stringify(SAMPLE_PAYLOAD, null, 2))}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Reset sample
          </button>
          <button
            type="button"
            onClick={handleClose}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Close
          </button>
          <button
            type="button"
            disabled={ingestMutation.isPending}
            onClick={handleSubmit}
            className="inline-flex items-center gap-1.5 rounded-md bg-violet-700 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-violet-800 disabled:opacity-60"
          >
            {ingestMutation.isPending ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
            ) : (
              <Upload className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            Ingest asset
          </button>
        </div>
      </div>
    </Modal>
  );
}
