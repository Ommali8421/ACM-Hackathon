import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { CatalogPage } from './CatalogPage';

function renderCatalog() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <CatalogPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('CatalogPage', () => {
  it('renders seeded assets with trust badges and supports table toggle', async () => {
    const user = userEvent.setup();
    renderCatalog();

    expect(await screen.findByText('Executive Finance Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Raw Orders Database')).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getAllByText(/Trusted/i).length).toBeGreaterThan(0);
    });

    await user.click(screen.getByRole('button', { name: 'Table view' }));
    expect(screen.getByRole('table')).toBeInTheDocument();
    expect(screen.getByText('exec_finance_dashboard')).toBeInTheDocument();
  });
});
