import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { Toaster } from 'sonner';
import { describe, expect, it } from 'vitest';
import { GovernancePage } from './GovernancePage';

function renderGovernance() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <GovernancePage />
        <Toaster />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('GovernancePage', () => {
  it('validates review dialog and persists approved decision via MSW', async () => {
    const user = userEvent.setup();
    renderGovernance();

    expect(
      await screen.findByText(/PII Column Detected: customer_email requires masking policy/i),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/AI recommendation, pending human review/i).length).toBeGreaterThan(0);

    const reviewButtons = screen.getAllByRole('button', { name: /^Review$/i });
    await user.click(reviewButtons[0]);

    // Submitting without decision/name/note must show validation errors
    await user.click(screen.getByRole('button', { name: /Submit decision/i }));
    expect(screen.getByText(/Please select Approve, Reject, or Needs review/i)).toBeInTheDocument();
    expect(screen.getByText(/Reviewer name is required/i)).toBeInTheDocument();
    expect(screen.getByText(/short review note/i)).toBeInTheDocument();

    // Fill valid review and submit
    await user.click(screen.getByLabelText(/Approve/i));
    await user.type(screen.getByLabelText(/Reviewer name/i), 'alice.johnson');
    await user.type(screen.getByLabelText(/Review note/i), 'Masking ticket #402 approved.');
    await user.click(screen.getByRole('button', { name: /Submit decision/i }));

    await waitFor(() => {
      expect(screen.getAllByText(/Reviewed by alice\.johnson/i).length).toBeGreaterThan(0);
    });
  });
});
