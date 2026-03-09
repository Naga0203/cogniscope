"use client";

import "reactflow/dist/style.css";

import { useMemo } from "react";
import ReactFlow, { Background, Controls, Edge, MarkerType, Node, Position } from "reactflow";

import type { AgentStep } from "@/lib/api";

type WorkflowGraphProps = {
  steps: AgentStep[];
};

function buildGraph(steps: AgentStep[]): { nodes: Node[]; edges: Edge[] } {
  const sorted = [...steps].sort((a, b) => a.index - b.index);

  const nodes: Node[] = sorted.map((step, idx) => ({
    id: step.step_id,
    position: { x: 40 + (idx % 3) * 300, y: 40 + Math.floor(idx / 3) * 180 },
    data: {
      label: `${step.index}. ${step.name || step.step_type}`,
      status: step.status,
      model: step.model_name,
      latency: step.latency_ms,
    },
    sourcePosition: Position.Right,
    targetPosition: Position.Left,
    style: {
      borderRadius: 14,
      border: `1px solid ${step.status === "failed" ? "#c1121f" : "#2a9d8f"}`,
      background: "#fff9ef",
      color: "#171717",
      minWidth: 220,
      padding: 12,
      boxShadow: "0 8px 24px rgba(0,0,0,0.08)",
    },
  }));

  const edges: Edge[] = [];

  sorted.forEach((step, idx) => {
    const fallbackParent = idx > 0 ? sorted[idx - 1] : null;
    const sourceId = step.parent_step_id ?? fallbackParent?.step_id;

    if (!sourceId) {
      return;
    }

    edges.push({
      id: `${sourceId}-${step.step_id}`,
      source: sourceId,
      target: step.step_id,
      markerEnd: {
        type: MarkerType.ArrowClosed,
        width: 18,
        height: 18,
      },
      style: {
        stroke: "#264653",
        strokeWidth: 2,
      },
    });
  });

  return { nodes, edges };
}

export function WorkflowGraph({ steps }: WorkflowGraphProps) {
  const { nodes, edges } = useMemo(() => buildGraph(steps), [steps]);

  if (!steps.length) {
    return <div className="empty-card">No step data available for this run.</div>;
  }

  return (
    <div className="workflow-panel">
      <ReactFlow nodes={nodes} edges={edges} fitView>
        <Background color="#e9d8a6" gap={20} size={1.4} />
        <Controls />
      </ReactFlow>
    </div>
  );
}