import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'sonner';
import { AppShell } from '@/components/AppShell';
import { CommandCenterPage } from '@/pages/CommandCenterPage';
import { CatalogPage } from '@/features/catalog/CatalogPage';
import { AssetDetailPage } from '@/features/catalog/AssetDetailPage';
import { GovernancePage } from '@/features/review/GovernancePage';
import { AuditLogPage } from '@/features/review/AuditLogPage';
import { EmptyState } from '@/components/Feedback';
import { Link } from 'react-router-dom';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <AppShell>
          <Routes>
            <Route path="/" element={<CommandCenterPage />} />
            <Route path="/catalog" element={<CatalogPage />} />
            <Route path="/catalog/:assetId" element={<AssetDetailPage />} />
            <Route path="/governance" element={<GovernancePage />} />
            <Route path="/audit" element={<AuditLogPage />} />
            <Route
              path="*"
              element={
                <div className="p-6">
                  <EmptyState
                    title="Page not found (404)"
                    description="The requested route does not exist."
                    action={
                      <Link
                        to="/"
                        className="rounded-md bg-violet-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-violet-800"
                      >
                        Go to Command Center
                      </Link>
                    }
                  />
                </div>
              }
            />
          </Routes>
        </AppShell>
        <Toaster position="bottom-right" richColors closeButton />
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
