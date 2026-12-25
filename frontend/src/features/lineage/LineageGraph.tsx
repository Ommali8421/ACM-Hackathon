import { useMemo } from 'react';
import dagre from '@dagrejs/dagre';
import {
  Background,
  Controls,
  Handle,
  Position,
  ReactFlow,
  BaseEdge,
  EdgeLabelRenderer,
  getSmoothStepPath,
  type Edge,
  type EdgeProps,
  type Node,
  type NodeProps,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { AlertCircle, AlertTriangle, CheckCircle2, Compass, Focus, Maximize2 } from 'lucide-react';
import {
  useAnomalies,
  useAssetLineage,
  useDiagnosis,
  useFullLineage,
  useIncidents,
} from '@/api/queries';
import type { LineageEdge, LineageNode } from '@/api/types';
import { useUiStore } from '@/stores/ui';
import { computePropagationPath, edgeKey } from '@/lib/derive';
import { AssetTypeIcon } from '@/components/AssetTypeIcon';
import { InlineError, Skeleton } from '@/components/Feedback';
import { cn } from '@/lib/cn';

const NODE_WIDTH = 224;
const NODE_HEIGHT = 76;

interface LineageNodeData extends Record<string, unknown> {
  node: LineageNode;
  isSelected: boolean;
  isOrigin: boolean;
  isAnomalous: boolean;
  impactSeverity: string | null;
  latestAnomalyText: string | null;
}

function CustomAssetNode({ data }: NodeProps<Node<LineageNodeData>>) {
  const { node, isSelected, isOrigin, isAnomalous, impactSeverity, latestAnomalyText } = data;

  const borderClass = isOrigin
    ? 'border-violet-500 ring-4 ring-violet-100 bg-white'
    : isSelected
      ? 'border-slate-900 ring-4 ring-slate-200/70 bg-white'
      : impactSeverity === 'critical'
        ? 'border-red-400 bg-red-50/40'
        : impactSeverity === 'high' || impactSeverity === 'medium'
          ? 'border-amber-400 bg-amber-50/40'
          : isAnomalous
            ? 'border-red-400 bg-red-50/40'
            : 'border-slate-200 bg-white hover:border-slate-300';

  const statusDot = isOrigin ? (
    <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-violet-700">
      <Compass className="h-3 w-3" aria-hidden="true" />
      Likely origin
    </span>
  ) : impactSeverity ? (
    <span
      className={cn(
        'inline-flex items-center gap-1 text-[10px] font-semibold',
        impactSeverity === 'critical' ? 'text-red-600' : 'text-amber-700',
      )}
    >
      <AlertTriangle className="h-3 w-3" aria-hidden="true" />
      {impactSeverity}
    </span>
  ) : isAnomalous ? (
    <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-red-600">
      <AlertCircle className="h-3 w-3" aria-hidden="true" />
      Anomalous
    </span>
  ) : (
    <span className="inline-flex items-center gap-1 text-[10px] font-medium text-emerald-700">
      <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
      Healthy
    </span>
  );

  return (
    <div
      title={`${node.display_name} • ${node.owner ?? 'Unassigned'}${latestAnomalyText ? ` • ${latestAnomalyText}` : ''}`}
      className={cn('w-[224px] rounded-xl border px-3.5 py-3 shadow-sm transition', borderClass)}
    >
      <Handle type="target" position={Position.Left} className="!h-2 !w-2 !border-white !bg-slate-400" />
      <div className="flex items-center gap-2">
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-600">
          <AssetTypeIcon type={node.asset_type} className="h-3.5 w-3.5" />
        </span>
        <div className="min-w-0 flex-1">
          <div className="truncate text-xs font-semibold text-slate-900">{node.display_name}</div>
          <div className="mt-0.5 flex items-center justify-between gap-2">{statusDot}</div>
        </div>
      </div>
      <Handle type="source" position={Position.Right} className="!h-2 !w-2 !border-white !bg-slate-400" />
    </div>
  );
}

interface LineageEdgeData extends Record<string, unknown> {
  edge: LineageEdge;
  isOnPropagationPath: boolean;
}

function CustomPipelineEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
}: EdgeProps<Edge<LineageEdgeData>>) {
  const [edgePath, labelX, labelY] = getSmoothStepPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
    sourcePosition,
    targetPosition,
  });

  const edge = data?.edge;
  const isFailed = edge?.last_run_status === 'failed';
  const isWarning = edge?.last_run_status === 'warning';
  const isPath = Boolean(data?.isOnPropagationPath);

  const strokeColor = isFailed
    ? '#DC2626'
    : isPath
      ? '#7C3AED'
      : isWarning
        ? '#D97706'
        : '#CBD5E1';

  return (
    <>
      <BaseEdge
        id={id}
        path={edgePath}
        className={cn((isFailed || isPath) && 'edge-animated-flow')}
        style={{ stroke: strokeColor, strokeWidth: isPath || isFailed ? 2.5 : 1.75 }}
      />
      {(isFailed || isPath || isWarning) && (
        <EdgeLabelRenderer>
          <div
            style={{
              position: 'absolute',
              transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`,
              pointerEvents: 'none',
            }}
            className={cn(
              'rounded-full border px-2 py-0.5 text-[10px] font-semibold shadow-sm',
              isFailed
                ? 'border-red-200 bg-red-50 text-red-700'
                : isPath
                  ? 'border-violet-200 bg-violet-50 text-violet-700'
                  : 'border-amber-200 bg-amber-50 text-amber-800',
            )}
          >
            {edge?.last_run_status ?? 'impacted'}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}

const nodeTypes = { assetNode: CustomAssetNode };
const edgeTypes = { pipelineEdge: CustomPipelineEdge };

function layoutGraph(
  lineageNodes: LineageNode[],
  lineageEdges: LineageEdge[],
): Map<string, { x: number; y: number }> {
  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: 'LR', nodesep: 64, ranksep: 100, marginx: 24, marginy: 24 });

  for (const n of lineageNodes) {
    g.setNode(n.asset_id, { width: NODE_WIDTH, height: NODE_HEIGHT });
  }
  for (const e of lineageEdges) {
    g.setEdge(e.from_asset_id, e.to_asset_id);
  }
  dagre.layout(g);

  const positions = new Map<string, { x: number; y: number }>();
  for (const n of lineageNodes) {
    const pos = g.node(n.asset_id);
    positions.set(n.asset_id, {
      x: (pos?.x ?? 0) - NODE_WIDTH / 2,
      y: (pos?.y ?? 0) - NODE_HEIGHT / 2,
    });
  }
  return positions;
}

export function LineageGraph({ heightClass = 'h-[440px]' }: { heightClass?: string }) {
  const selectedAssetId = useUiStore((s) => s.selectedAssetId);
  const setSelectedAssetId = useUiStore((s) => s.setSelectedAssetId);
  const selectedIncidentId = useUiStore((s) => s.selectedIncidentId);
  const lineageDepthUpstream = useUiStore((s) => s.lineageDepthUpstream);
  const lineageDepthDownstream = useUiStore((s) => s.lineageDepthDownstream);
  const setLineageDepth = useUiStore((s) => s.setLineageDepth);
  const focusMode = useUiStore((s) => s.lineageFocusMode);
  const setFocusMode = useUiStore((s) => s.setLineageFocusMode);

  const fullQuery = useFullLineage();
  const subgraphQuery = useAssetLineage(
    selectedAssetId,
    lineageDepthUpstream,
    lineageDepthDownstream,
    focusMode === 'focused' && Boolean(selectedAssetId),
  );

  const activeQuery = focusMode === 'focused' && selectedAssetId ? subgraphQuery : fullQuery;
  const anomaliesQuery = useAnomalies({ anomalous_only: true });
  const incidentsQuery = useIncidents();

  const activeIncidentId =
    selectedIncidentId &&
    (incidentsQuery.data ?? []).some((i) => i.incident_id === selectedIncidentId)
      ? selectedIncidentId
      : incidentsQuery.data?.[incidentsQuery.data.length - 1]?.incident_id ?? null;

  const diagnosisQuery = useDiagnosis(activeIncidentId);

  const { nodes, edges } = useMemo(() => {
    const graph = activeQuery.data;
    if (!graph) return { nodes: [] as Node<LineageNodeData>[], edges: [] as Edge<LineageEdgeData>[] };

    const positions = layoutGraph(graph.nodes, graph.edges);
    const anomaliesByAsset = new Map<string, string>();
    for (const a of anomaliesQuery.data ?? []) {
      if (a.is_anomalous && !anomaliesByAsset.has(a.asset_id)) {
        anomaliesByAsset.set(a.asset_id, `${a.signal_type}: ${a.explanation}`);
      }
    }

    const diagnosis = diagnosisQuery.data;
    const originAssetId =
      diagnosis?.root_cause_candidates.find((c) => c.plausibility_rank === 1)?.asset_id ?? null;
    const impactMap = new Map<string, string>();
    for (const imp of diagnosis?.impacted_assets ?? []) {
      impactMap.set(imp.asset_id, imp.severity);
    }

    const pathTargets = diagnosis
      ? [diagnosis.target_asset_id, ...diagnosis.impacted_assets.map((i) => i.asset_id)]
      : [];
    const propPath = computePropagationPath(graph.edges, originAssetId, pathTargets);

    const rfNodes: Node<LineageNodeData>[] = graph.nodes.map((n) => ({
      id: n.asset_id,
      type: 'assetNode',
      position: positions.get(n.asset_id) ?? { x: 0, y: 0 },
      data: {
        node: n,
        isSelected: n.asset_id === selectedAssetId,
        isOrigin: n.asset_id === originAssetId,
        isAnomalous: anomaliesByAsset.has(n.asset_id),
        impactSeverity: impactMap.get(n.asset_id) ?? null,
        latestAnomalyText: anomaliesByAsset.get(n.asset_id) ?? null,
      },
    }));

    const rfEdges: Edge<LineageEdgeData>[] = graph.edges.map((e) => ({
      id: edgeKey(e.from_asset_id, e.to_asset_id),
      source: e.from_asset_id,
      target: e.to_asset_id,
      type: 'pipelineEdge',
      data: {
        edge: e,
        isOnPropagationPath: propPath.edgeKeys.has(edgeKey(e.from_asset_id, e.to_asset_id)),
      },
    }));

    return { nodes: rfNodes, edges: rfEdges };
  }, [activeQuery.data, anomaliesQuery.data, diagnosisQuery.data, selectedAssetId]);

  if (activeQuery.isLoading) {
    return <Skeleton className={cn('w-full rounded-xl', heightClass)} />;
  }

  if (activeQuery.isError) {
    return (
      <InlineError message={activeQuery.error.message} onRetry={() => void activeQuery.refetch()} />
    );
  }

  return (
    <div className="flex flex-1 flex-col overflow-hidden rounded-xl border border-slate-200 bg-white">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-2.5 text-xs">
        <div className="flex items-center gap-3">
          <span className="font-semibold text-slate-800">Lineage</span>
          <div className="inline-flex rounded-lg bg-slate-100 p-0.5 text-[11px]">
            <button
              type="button"
              onClick={() => setFocusMode('full')}
              className={cn(
                'inline-flex items-center gap-1 rounded-md px-2 py-0.5 font-medium transition',
                focusMode === 'full' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600',
              )}
            >
              <Maximize2 className="h-3 w-3" aria-hidden="true" />
              All
            </button>
            <button
              type="button"
              disabled={!selectedAssetId}
              onClick={() => setFocusMode('focused')}
              className={cn(
                'inline-flex items-center gap-1 rounded-md px-2 py-0.5 font-medium transition disabled:opacity-40',
                focusMode === 'focused' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600',
              )}
            >
              <Focus className="h-3 w-3" aria-hidden="true" />
              Focus
            </button>
          </div>

          {focusMode === 'focused' && (
            <div className="flex items-center gap-2 text-[11px] text-slate-500">
              <label className="flex items-center gap-1" htmlFor="lineage-depth-up">
                <span>Up</span>
                <input
                  id="lineage-depth-up"
                  name="depth_upstream"
                  type="number"
                  min={0}
                  max={10}
                  value={lineageDepthUpstream}
                  onChange={(e) =>
                    setLineageDepth(
                      Math.max(0, Math.min(10, Number(e.target.value))),
                      lineageDepthDownstream,
                    )
                  }
                  className="w-11 rounded border border-slate-200 px-1 py-0.5 text-center font-mono text-slate-800"
                />
              </label>
              <label className="flex items-center gap-1" htmlFor="lineage-depth-down">
                <span>Down</span>
                <input
                  id="lineage-depth-down"
                  name="depth_downstream"
                  type="number"
                  min={0}
                  max={10}
                  value={lineageDepthDownstream}
                  onChange={(e) =>
                    setLineageDepth(
                      lineageDepthUpstream,
                      Math.max(0, Math.min(10, Number(e.target.value))),
                    )
                  }
                  className="w-11 rounded border border-slate-200 px-1 py-0.5 text-center font-mono text-slate-800"
                />
              </label>
            </div>
          )}
        </div>

        <div className="flex items-center gap-4 text-xs font-medium text-slate-600">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
            Healthy
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-violet-600" />
            Origin
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-amber-500" />
            Impacted
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-red-500" />
            Critical
          </span>
        </div>
      </div>

      <div className={cn('relative w-full flex-1 bg-slate-50/40', heightClass)}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          edgeTypes={edgeTypes}
          fitView
          fitViewOptions={{ padding: 0.2 }}
          onNodeClick={(_event, node) => setSelectedAssetId(node.id)}
          nodesDraggable={false}
          nodesConnectable={false}
        >
          <Background gap={22} size={1} color="#E2E8F0" />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>
    </div>
  );
}
