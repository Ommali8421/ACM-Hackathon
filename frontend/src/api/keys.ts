import type {
  AnomalyListParams,
  AssetListParams,
  AuditLogParams,
  FindingListParams,
  IntendedUse,
} from './types';

export const queryKeys = {
  health: ['health'] as const,
  assets: {
    all: ['assets'] as const,
    list: (params: AssetListParams = {}) => ['assets', 'list', params] as const,
    detail: (assetId: string) => ['assets', 'detail', assetId] as const,
    signals: (assetId: string) => ['assets', 'signals', assetId] as const,
  },
  lineage: {
    all: ['lineage'] as const,
    full: () => ['lineage', 'full'] as const,
    subgraph: (assetId: string, depthUpstream: number, depthDownstream: number) =>
      ['lineage', 'subgraph', assetId, depthUpstream, depthDownstream] as const,
  },
  observability: {
    all: ['observability'] as const,
    anomalies: (params: AnomalyListParams = {}) => ['observability', 'anomalies', params] as const,
  },
  incidents: {
    all: ['incidents'] as const,
    list: () => ['incidents', 'list'] as const,
    diagnosis: (incidentId: string) => ['incidents', 'diagnosis', incidentId] as const,
  },
  trust: {
    all: ['trust'] as const,
    assessment: (assetId: string, intendedUse: IntendedUse) =>
      ['trust', 'assessment', assetId, intendedUse] as const,
    compare: (assetId: string) => ['trust', 'compare', assetId] as const,
  },
  governance: {
    all: ['governance'] as const,
    findings: (params: FindingListParams = {}) => ['governance', 'findings', params] as const,
    finding: (findingId: string) => ['governance', 'finding', findingId] as const,
    auditLog: (params: AuditLogParams = {}) => ['governance', 'audit-log', params] as const,
  },
};
