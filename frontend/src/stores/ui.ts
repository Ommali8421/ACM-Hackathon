import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { IntendedUse } from '@/api/types';

export type SideTab = 'trust' | 'diagnose' | 'observe';

interface UiState {
  selectedAssetId: string | null;
  selectedIncidentId: string | null;
  intendedUse: IntendedUse;
  reviewerName: string;
  lineageDepthUpstream: number;
  lineageDepthDownstream: number;
  lineageFocusMode: 'full' | 'focused';
  sideTab: SideTab;
  setSelectedAssetId: (assetId: string | null) => void;
  setSelectedIncidentId: (incidentId: string | null) => void;
  setIntendedUse: (intendedUse: IntendedUse) => void;
  setReviewerName: (name: string) => void;
  setLineageDepth: (upstream: number, downstream: number) => void;
  setLineageFocusMode: (mode: 'full' | 'focused') => void;
  setSideTab: (tab: SideTab) => void;
  clearSelectionForReset: () => void;
}

export const useUiStore = create<UiState>()(
  persist(
    (set) => ({
      selectedAssetId: 'exec_finance_dashboard',
      selectedIncidentId: null,
      intendedUse: 'executive_financial_reporting',
      reviewerName: '',
      lineageDepthUpstream: 2,
      lineageDepthDownstream: 2,
      lineageFocusMode: 'full',
      sideTab: 'trust',
      setSelectedAssetId: (selectedAssetId) => set({ selectedAssetId }),
      setSelectedIncidentId: (selectedIncidentId) => set({ selectedIncidentId }),
      setIntendedUse: (intendedUse) => set({ intendedUse }),
      setReviewerName: (reviewerName) => set({ reviewerName }),
      setLineageDepth: (lineageDepthUpstream, lineageDepthDownstream) =>
        set({ lineageDepthUpstream, lineageDepthDownstream }),
      setLineageFocusMode: (lineageFocusMode) => set({ lineageFocusMode }),
      setSideTab: (sideTab) => set({ sideTab }),
      clearSelectionForReset: () =>
        set({
          selectedAssetId: 'exec_finance_dashboard',
          selectedIncidentId: null,
          lineageFocusMode: 'full',
          sideTab: 'trust',
        }),
    }),
    {
      name: 'trustdb-ui-store',
      partialize: (state) => ({
        intendedUse: state.intendedUse,
        reviewerName: state.reviewerName,
      }),
    },
  ),
);
