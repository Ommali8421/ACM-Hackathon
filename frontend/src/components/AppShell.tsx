import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  ClipboardList,
  Database,
  LayoutDashboard,
  ShieldCheck,
} from 'lucide-react';
import { useFindings, useHealth, useIncidents } from '@/api/queries';
import {
  ActiveIncidentBanner,
  DemoControlBar,
  OfflineBanner,
} from '@/features/controls/ControlBar';
import { GuidedDemoBar } from '@/features/controls/GuidedDemoBar';
import { cn } from '@/lib/cn';

const NAV_ITEMS = [
  { to: '/', label: 'Command Center', icon: LayoutDashboard, end: true },
  { to: '/catalog', label: 'Catalog', icon: Database, end: false },
  { to: '/governance', label: 'Governance', icon: ShieldCheck, end: false },
  { to: '/audit', label: 'Audit Log', icon: ClipboardList, end: false },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const healthQuery = useHealth();
  const findingsQuery = useFindings({ status: 'pending' });
  const incidentsQuery = useIncidents();

  const pendingCount = findingsQuery.data?.length ?? 0;
  const incidentCount = incidentsQuery.data?.length ?? 0;

  return (
    <div className="flex h-full min-h-screen bg-slate-50 text-slate-900">
      {/* Persistent Left Sidebar */}
      <aside className="flex w-56 shrink-0 flex-col border-r border-slate-200 bg-slate-950 text-slate-100">
        <div className="flex items-center gap-2.5 border-b border-slate-800 px-4 py-4">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-violet-600 text-white shadow">
            <ShieldCheck className="h-5 w-5" aria-hidden="true" />
          </div>
          <div className="min-w-0">
            <div className="truncate text-sm font-bold leading-tight text-white">
              TrustDB
            </div>
            <div className="truncate text-[10px] text-slate-400">
              Enterprise Control Plane
            </div>
          </div>
        </div>

        <nav className="flex-1 space-y-1 p-3" aria-label="Main navigation">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                cn(
                  'flex items-center justify-between gap-2 rounded-lg px-3 py-2 text-xs font-semibold transition',
                  isActive
                    ? 'bg-violet-600 text-white shadow-sm'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white',
                )
              }
            >
              <span className="flex items-center gap-2.5">
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{label}</span>
              </span>
              {to === '/governance' && pendingCount > 0 && (
                <span className="rounded-full bg-amber-400 px-1.5 py-0.5 text-[10px] font-bold text-slate-950">
                  {pendingCount}
                </span>
              )}
              {to === '/' && incidentCount > 0 && (
                <span className="rounded-full bg-red-500 px-1.5 py-0.5 text-[10px] font-bold text-white">
                  {incidentCount}
                </span>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-slate-800 px-4 py-3 text-[11px] text-slate-400">
          <div className="flex items-center gap-2">
            <span
              className={cn(
                'h-2 w-2 rounded-full',
                healthQuery.isSuccess
                  ? 'bg-emerald-400'
                  : healthQuery.isError
                    ? 'bg-red-500'
                    : 'bg-amber-400',
              )}
            />
            <span>
              {healthQuery.isSuccess
                ? 'Backend online'
                : healthQuery.isError
                  ? 'Backend offline'
                  : 'Checking API...'}
            </span>
          </div>
          <p className="mt-1 text-[10px] text-slate-500">
            Discover · Connect · Observe · Diagnose · Review
          </p>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <OfflineBanner />
        <DemoControlBar />
        <ActiveIncidentBanner />
        <main className="min-h-0 flex-1 overflow-y-auto">{children}</main>
        <GuidedDemoBar />
      </div>
    </div>
  );
}
