import React, { useEffect, useState } from 'react';
import { Loader2, ShieldCheck } from 'lucide-react';
import { toast } from 'sonner';
import { useReviewFinding } from '@/api/queries';
import { ApiError } from '@/api/client';
import type { ReviewDecision, SuggestedFinding } from '@/api/types';
import { useUiStore } from '@/stores/ui';
import { validateReviewForm, type ReviewFormErrors } from '@/lib/derive';
import { Modal } from '@/components/Modal';
import { FindingStatusBadge, SeverityBadge } from '@/components/StatusBadge';
import { cn } from '@/lib/cn';

const DECISION_OPTIONS: Array<{
  value: ReviewDecision;
  label: string;
  description: string;
  activeClass: string;
}> = [
  {
    value: 'approved',
    label: 'Approve',
    description: 'Confirm finding and mark resolved (removes governance penalty).',
    activeClass: 'border-emerald-400 bg-emerald-50 text-emerald-900',
  },
  {
    value: 'needs_review',
    label: 'Needs review',
    description: 'Flag for deeper investigation (-0.10 governance penalty remains).',
    activeClass: 'border-amber-400 bg-amber-50 text-amber-900',
  },
  {
    value: 'rejected',
    label: 'Reject',
    description: 'Dismiss recommendation with rationale (removes governance penalty).',
    activeClass: 'border-red-400 bg-red-50 text-red-900',
  },
];

interface ReviewDialogProps {
  finding: SuggestedFinding | null;
  onClose: () => void;
}

export function ReviewDialog({ finding, onClose }: ReviewDialogProps) {
  const storedReviewerName = useUiStore((s) => s.reviewerName);
  const setStoredReviewerName = useUiStore((s) => s.setReviewerName);

  // Never default decision — human must explicitly choose
  const [decision, setDecision] = useState<ReviewDecision | ''>('');
  const [reviewerName, setReviewerName] = useState(storedReviewerName);
  const [note, setNote] = useState('');
  const [errors, setErrors] = useState<ReviewFormErrors>({});
  const [serverError, setServerError] = useState<string | null>(null);

  const reviewMutation = useReviewFinding();

  useEffect(() => {
    if (finding) {
      setDecision('');
      setReviewerName(storedReviewerName);
      setNote('');
      setErrors({});
      setServerError(null);
    }
  }, [finding, storedReviewerName]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!finding) return;

    const validation = validateReviewForm({ decision, reviewerName, note });
    setErrors(validation);
    setServerError(null);
    if (Object.keys(validation).length > 0 || !decision) return;

    const trimmedName = reviewerName.trim();
    const trimmedNote = note.trim();

    reviewMutation.mutate(
      {
        findingId: finding.finding_id,
        payload: {
          decision,
          reviewer_name: trimmedName,
          note: trimmedNote,
        },
      },
      {
        onSuccess: (record) => {
          setStoredReviewerName(trimmedName);
          toast.success(`Review recorded: ${record.status.replace(/_/g, ' ')}`, {
            description: `${record.title} reviewed by ${record.reviewed_by}`,
          });
          onClose();
        },
        onError: (err) => {
          if (err instanceof ApiError) {
            setServerError(err.detail);
          } else {
            setServerError('Failed to submit review decision.');
          }
        },
      },
    );
  };

  return (
    <Modal
      open={Boolean(finding)}
      onClose={onClose}
      title="Submit Human Governance Review"
      description="AI recommendation, pending human review. Your decision and note are permanently logged."
      maxWidthClass="max-w-xl"
    >
      {finding && (
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <div className="flex flex-wrap items-center gap-2">
              <SeverityBadge severity={finding.severity} />
              <FindingStatusBadge status={finding.status} />
              <span className="font-mono text-[11px] text-slate-500">{finding.asset_id}</span>
            </div>
            <h3 className="mt-1.5 text-sm font-semibold text-slate-900">{finding.title}</h3>
            <p className="mt-1 text-xs text-slate-600">{finding.description}</p>
            <p className="mt-2 rounded border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700">
              <span className="font-semibold text-slate-900">Suggested action:</span>{' '}
              {finding.suggested_action}
            </p>
          </div>

          <fieldset>
            <legend className="mb-1.5 text-xs font-semibold text-slate-800">
              Decision <span className="text-red-600">*</span>
            </legend>
            <div className="space-y-2">
              {DECISION_OPTIONS.map((opt) => {
                const selected = decision === opt.value;
                return (
                  <label
                    key={opt.value}
                    className={cn(
                      'flex cursor-pointer items-start gap-2.5 rounded-lg border p-2.5 text-xs transition',
                      selected
                        ? opt.activeClass
                        : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50',
                    )}
                  >
                    <input
                      type="radio"
                      name="review-decision"
                      value={opt.value}
                      checked={selected}
                      onChange={() => {
                        setDecision(opt.value);
                        setErrors((prev) => ({ ...prev, decision: undefined }));
                      }}
                      className="mt-0.5"
                    />
                    <span>
                      <span className="block font-semibold">{opt.label}</span>
                      <span className="text-[11px] opacity-85">{opt.description}</span>
                    </span>
                  </label>
                );
              })}
            </div>
            {errors.decision && (
              <p role="alert" className="mt-1 text-xs font-medium text-red-600">
                {errors.decision}
              </p>
            )}
          </fieldset>

          <div>
            <label htmlFor="reviewer-name" className="mb-1 block text-xs font-semibold text-slate-800">
              Reviewer name <span className="text-red-600">*</span>
            </label>
            <input
              id="reviewer-name"
              type="text"
              value={reviewerName}
              onChange={(e) => {
                setReviewerName(e.target.value);
                setErrors((prev) => ({ ...prev, reviewerName: undefined }));
              }}
              placeholder="e.g. alice.johnson"
              className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-xs text-slate-900 focus:border-violet-500 focus:outline-none focus:ring-2 focus:ring-violet-200"
            />
            {errors.reviewerName && (
              <p role="alert" className="mt-1 text-xs font-medium text-red-600">
                {errors.reviewerName}
              </p>
            )}
          </div>

          <div>
            <label htmlFor="review-note" className="mb-1 block text-xs font-semibold text-slate-800">
              Review note <span className="text-red-600">*</span>
            </label>
            <textarea
              id="review-note"
              rows={3}
              value={note}
              onChange={(e) => {
                setNote(e.target.value);
                setErrors((prev) => ({ ...prev, note: undefined }));
              }}
              placeholder="Explain the evidence and reason for your decision..."
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-violet-500 focus:outline-none focus:ring-2 focus:ring-violet-200"
            />
            {errors.note && (
              <p role="alert" className="mt-1 text-xs font-medium text-red-600">
                {errors.note}
              </p>
            )}
          </div>

          {serverError && (
            <div
              role="alert"
              className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-800"
            >
              {serverError}
            </div>
          )}

          <div className="flex items-center justify-end gap-2 border-t border-slate-200 pt-3">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={reviewMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-md bg-violet-700 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-violet-800 disabled:opacity-60"
            >
              {reviewMutation.isPending ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
              ) : (
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              Submit decision
            </button>
          </div>
        </form>
      )}
    </Modal>
  );
}
