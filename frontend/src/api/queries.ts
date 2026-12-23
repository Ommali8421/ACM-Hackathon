import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from './client';
import { queryKeys } from './keys';
import type {
  AnomalyListParams,
  AssetListParams,
  AuditLogParams,
  FindingListParams,
  GovernanceReviewRequest,
  InjectIncidentRequest,
  IntendedUse,
  MetadataIngestRequest,
} from './types';

export function useHealth() {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: api.getHealth,
    refetchInterval: 15_000,
    retry: 1,
    staleTime: 10_000,
  });
}

export function useAssets(params: AssetListParams = {}) {
  return useQuery({
    queryKey: queryKeys.assets.list(params),
    queryFn: () => api.listAssets(params),
    staleTime: 15_000,
  });
}

export function useAssetDetail(assetId: string | null | undefined) {
  return useQuery({
    queryKey: queryKeys.assets.detail(assetId ?? ''),
    queryFn: () => api.getAsset(assetId!),
    enabled: Boolean(assetId),
    staleTime: 15_000,
  });
}

export function useAssetSignals(assetId: string | null | undefined) {
  return useQuery({
    queryKey: queryKeys.assets.signals(assetId ?? ''),
    queryFn: () => api.getAssetSignals(assetId!),
    enabled: Boolean(assetId),
    staleTime: 10_000,
  });
}

export function useIngestAsset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: MetadataIngestRequest) => api.ingestAsset(payload),
    onSuccess: async () => {
      await Promise.all([
        qc.invalidateQueries({ queryKey: queryKeys.assets.all }),
        qc.invalidateQueries({ queryKey: queryKeys.lineage.all }),
        qc.invalidateQueries({ queryKey: queryKeys.governance.all }),
        qc.invalidateQueries({ queryKey: queryKeys.trust.all }),
        qc.invalidateQueries({ queryKey: queryKeys.observability.all }),
      ]);
    },
  });
}

export function useFullLineage() {
  return useQuery({
    queryKey: queryKeys.lineage.full(),
    queryFn: api.getFullLineage,
    staleTime: 15_000,
  });
}

export function useAssetLineage(
  assetId: string | null | undefined,
  depthUpstream = 2,
  depthDownstream = 2,
  enabled = true,
) {
  return useQuery({
    queryKey: queryKeys.lineage.subgraph(assetId ?? '', depthUpstream, depthDownstream),
    queryFn: () => api.getAssetLineage(assetId!, depthUpstream, depthDownstream),
    enabled: Boolean(assetId) && enabled,
    staleTime: 10_000,
  });
}

export function useAnomalies(params: AnomalyListParams = {}, refetchInterval?: number | false) {
  return useQuery({
    queryKey: queryKeys.observability.anomalies(params),
    queryFn: () => api.getAnomalies(params),
    staleTime: 5_000,
    refetchInterval,
  });
}

export function useIncidents() {
  return useQuery({
    queryKey: queryKeys.incidents.list(),
    queryFn: api.listIncidents,
    staleTime: 5_000,
  });
}

export function useDiagnosis(incidentId: string | null | undefined) {
  return useQuery({
    queryKey: queryKeys.incidents.diagnosis(incidentId ?? ''),
    queryFn: () => api.getDiagnosis(incidentId!),
    enabled: Boolean(incidentId),
    staleTime: 30_000,
  });
}

export function useInjectIncident() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: InjectIncidentRequest) => api.injectIncident(payload),
    onSuccess: async (data) => {
      // Seed diagnosis cache immediately so no extra diagnosis fetch is needed
      qc.setQueryData(queryKeys.incidents.diagnosis(data.incident.incident_id), data.diagnosis);
      await Promise.all([
        qc.invalidateQueries({ queryKey: queryKeys.assets.all }),
        qc.invalidateQueries({ queryKey: queryKeys.lineage.all }),
        qc.invalidateQueries({ queryKey: queryKeys.observability.all }),
        qc.invalidateQueries({ queryKey: queryKeys.trust.all }),
        qc.invalidateQueries({ queryKey: queryKeys.governance.all }),
        qc.invalidateQueries({ queryKey: queryKeys.incidents.list() }),
      ]);
    },
  });
}

export function useResetEstate() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.resetEstate,
    onSuccess: async () => {
      qc.removeQueries({ queryKey: ['incidents', 'diagnosis'] });
      await qc.invalidateQueries();
    },
  });
}

export function useTrust(assetId: string | null | undefined, intendedUse: IntendedUse) {
  return useQuery({
    queryKey: queryKeys.trust.assessment(assetId ?? '', intendedUse),
    queryFn: () => api.getTrust(assetId!, intendedUse),
    enabled: Boolean(assetId),
    staleTime: 10_000,
  });
}

export function useTrustCompare(assetId: string | null | undefined) {
  return useQuery({
    queryKey: queryKeys.trust.compare(assetId ?? ''),
    queryFn: () => api.compareTrust(assetId!),
    enabled: Boolean(assetId),
    staleTime: 10_000,
  });
}

export function useFindings(params: FindingListParams = {}) {
  return useQuery({
    queryKey: queryKeys.governance.findings(params),
    queryFn: () => api.listFindings(params),
    staleTime: 10_000,
  });
}

export function useFinding(findingId: string | null | undefined) {
  return useQuery({
    queryKey: queryKeys.governance.finding(findingId ?? ''),
    queryFn: () => api.getFinding(findingId!),
    enabled: Boolean(findingId),
    staleTime: 10_000,
  });
}

export function useReviewFinding() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      findingId,
      payload,
    }: {
      findingId: string;
      payload: GovernanceReviewRequest;
    }) => api.reviewFinding(findingId, payload),
    onSuccess: async () => {
      await Promise.all([
        qc.invalidateQueries({ queryKey: queryKeys.governance.all }),
        qc.invalidateQueries({ queryKey: queryKeys.trust.all }),
      ]);
    },
  });
}

export function useAuditLog(params: AuditLogParams = {}) {
  return useQuery({
    queryKey: queryKeys.governance.auditLog(params),
    queryFn: () => api.getAuditLog(params),
    staleTime: 10_000,
  });
}
