import { useEffect, useRef, useState } from "react";
import * as d3 from "d3";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

interface TreeNode {
  id: string;
  fen: string;
  san?: string;
  play_count?: number;
  children?: TreeNode[];
}

interface Props {
  fen: string;
  token: string;
  onMoveSelect: (uci: string) => void;
}

export default function OpeningTree({ fen, token, onMoveSelect }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const [paths, setPaths] = useState<TreeNode[]>([]);

  useEffect(() => {
    fetch(`${API_URL}/api/v1/openings/tree?fen=${encodeURIComponent(fen)}&depth=5`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => r.json())
      .then(setPaths)
      .catch(() => setPaths([]));
  }, [fen, token]);

  useEffect(() => {
    if (!svgRef.current || paths.length === 0) return;

    const width = 600;
    const height = 400;
    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const rootData: TreeNode = {
      id: "root",
      fen,
      children: paths.flatMap((p, i) => {
        const nodes = (p as { nodes?: { fen: string; hash: string }[] }).nodes || [];
        const edges = (p as { edges?: { uci: string; san: string; play_count: number }[] }).edges || [];
        if (nodes.length < 2) return [];
        return nodes.slice(1).map((n, j) => ({
          id: `${i}-${j}`,
          fen: n.fen,
          san: edges[j]?.san,
          play_count: edges[j]?.play_count ?? 1,
        }));
      }),
    };

    const root = d3.hierarchy(rootData);
    const treeLayout = d3.tree<TreeNode>().size([width - 80, height - 80]);
    treeLayout(root);

    const g = svg.append("g").attr("transform", "translate(40,40)");

    g.selectAll("line")
      .data(root.links())
      .enter()
      .append("line")
      .attr("x1", (d) => d.source.y ?? 0)
      .attr("y1", (d) => d.source.x ?? 0)
      .attr("x2", (d) => d.target.y ?? 0)
      .attr("y2", (d) => d.target.x ?? 0)
      .attr("stroke", "#7fa650")
      .attr("stroke-width", (d) => Math.log((d.target.data.play_count ?? 1) + 1) * 2)
      .attr("opacity", 0.6);

    g.selectAll("circle")
      .data(root.descendants())
      .enter()
      .append("circle")
      .attr("cx", (d) => d.y ?? 0)
      .attr("cy", (d) => d.x ?? 0)
      .attr("r", (d) => Math.log((d.data.play_count ?? 1) + 1) * 4 + 4)
      .attr("fill", "#1a1d27")
      .attr("stroke", "#7fa650")
      .attr("stroke-width", 2)
      .style("cursor", "pointer")
      .on("click", (_, d) => {
        if (d.data.san) onMoveSelect(d.data.san);
      });

    g.selectAll("text")
      .data(root.descendants().filter((d) => d.data.san))
      .enter()
      .append("text")
      .attr("x", (d) => (d.y ?? 0) + 12)
      .attr("y", (d) => d.x ?? 0)
      .text((d) => d.data.san ?? "")
      .attr("fill", "#fff")
      .attr("font-size", "10px")
      .attr("font-family", "JetBrains Mono, monospace");
  }, [paths, fen, onMoveSelect]);

  return (
    <div className="bg-panel rounded-xl p-6">
      <h2 className="text-lg font-semibold text-accent mb-4">Opening Frequency Tree</h2>
      <svg ref={svgRef} width={600} height={400} className="w-full" />
      {paths.length === 0 && (
        <p className="text-gray-400 text-sm mt-2">No opening data yet. Play more games to populate the graph.</p>
      )}
    </div>
  );
}
