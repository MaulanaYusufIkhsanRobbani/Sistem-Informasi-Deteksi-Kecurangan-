import { useEffect, useRef, useState, useCallback } from "react";
import { Box, Button, Typography, Card, CardContent } from "@mui/material";
import {
  Refresh as RefreshIcon,
  Fullscreen as FullscreenIcon,
  FullscreenExit as FullscreenExitIcon,
} from "@mui/icons-material";
import Graph from "graphology";
import forceAtlas2 from "graphology-layout-forceatlas2";
import Sigma from "sigma";
import CustomerDetailPopup from "../components/CustomerDetailPopup";
import {
  GraphZoomControls,
  resetGraphNodePositions,
} from "./graph/GraphControls";

function createSeededRandom(seed: number) {
  return function () {
    const x = Math.sin(seed++) * 10000;
    return x - Math.floor(x);
  };
}

interface SimpleCommunityGraphProps {
  readonly cif?: string;
  readonly backgroundTheme?: "dark" | "transparent";
  readonly onBackgroundThemeChange?: (theme: "dark" | "transparent") => void;
  readonly communityGraphData?: any;
  readonly customerData?: any;
}

export default function SimpleCommunityGraph({
  cif,
  backgroundTheme = "transparent",
  onBackgroundThemeChange,
  communityGraphData,
  customerData,
}: SimpleCommunityGraphProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const graphRef = useRef<Graph | null>(null);
  const sigmaRef = useRef<Sigma | null>(null);
  const originalPositionsRef = useRef<Record<string, { x: number; y: number }>>(
    {},
  );
  const verticesMapRef = useRef<Record<string, any>>({});
  const [nodeCount, setNodeCount] = useState(0);
  const [edgeCount, setEdgeCount] = useState(0);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [selectedNode, setSelectedNode] = useState<any>(null);
  const [statistics, setStatistics] = useState<any>(null);
  const [customerDetailCif, setCustomerDetailCif] = useState<string | null>(null);


  const buildGraphFromData = useCallback(() => {
    const payload =
      communityGraphData?.data ??
      (communityGraphData?.vertices ? communityGraphData : null);
    if (!payload?.vertices) return null;

    const g = new Graph();
    const vertices = payload.vertices || {};
    const edges = payload.edges || [];
    verticesMapRef.current = vertices;
    const stats =
      communityGraphData?.data?.statistics || communityGraphData?.statistics || null;
    if (stats) setStatistics(stats);

    const cifs = Object.keys(vertices);
    const seed = cifs.length > 0
      ? cifs.reduce(
          (acc, id) =>
            acc + id.split("").reduce((a: number, b: string) => a + b.charCodeAt(0), 0),
          0,
        )
      : 0;
    const seededRandom = createSeededRandom(seed);

    const outgoing = new Map<string, string[]>();
    edges.forEach((edge: any) => {
      if (!outgoing.has(edge.from)) outgoing.set(edge.from, []);
      outgoing.get(edge.from)!.push(edge.to);
    });

    const selfLoopCifs = new Set<string>();
    const chainNodes = new Set<string>();
    cifs.forEach((cifNode) => {
      const targets = outgoing.get(cifNode) || [];
      if (targets.length === 1 && targets[0] === cifNode) {
        selfLoopCifs.add(cifNode);
      } else {
        chainNodes.add(cifNode);
      }
    });

    const chainPositions = new Map<string, { x: number; y: number }>();
    const chainStarts = Array.from(chainNodes).filter(
      (cifNode) =>
        !Array.from(outgoing.get(cifNode) || []).some(
          (t) => chainNodes.has(t) && t !== cifNode,
        ),
    );

    const buildChain = (
      start: string,
      positions: Map<string, { x: number; y: number }>,
      outgoing: Map<string, string[]>,
    ) => {
      const visited = new Set<string>();
      let current: string | undefined = start;
      let index = 0;
      while (current && !visited.has(current)) {
        visited.add(current);
        positions.set(current, { x: index * 180, y: 0 });
        const targets: string[] = outgoing.get(current) || [];
        let next: string | undefined;
        for (const target of targets) {
          if (target !== current && !visited.has(target)) {
            next = target;
            break;
          }
        }
        current = next;
        index++;
      }
    };

    chainStarts.forEach((start, chainIndex) => {
      const localPositions = new Map<string, { x: number; y: number }>();
      buildChain(start, localPositions, outgoing);
      localPositions.forEach((pos, node) => {
        chainPositions.set(node, {
          x: pos.x - ((localPositions.size - 1) * 180) / 2,
          y: -200 - chainIndex * 120,
        });
      });
    });

    const selfLoopPositions = new Map<string, { x: number; y: number }>();
    const selfLoopArray = Array.from(selfLoopCifs);
    const cols = 3;
    const spacingX = 180;
    const spacingY = 120;
    selfLoopArray.forEach((cifNode, index) => {
      const col = index % cols;
      const row = Math.floor(index / cols);
      selfLoopPositions.set(cifNode, {
        x: col * spacingX - ((cols - 1) * spacingX) / 2,
        y: 80 + row * spacingY,
      });
    });

    Object.entries(vertices).forEach(([id, vertex]: any) => {
      if (g.hasNode(id)) return;

      const isMain = String(id) === String(cif);
      const position =
        chainPositions.get(id) ||
        selfLoopPositions.get(id) ||
        { x: (seededRandom() - 0.5) * 200, y: (seededRandom() - 0.5) * 200 };

      const txCount = vertex.transaction_count || 0;
      const relayCount = vertex.relay_count || 0;
      const totalActivity = txCount + relayCount;
      const size = isMain
        ? 18
        : Math.max(8, Math.min(20, 6 + totalActivity * 1.2));
      const isSuspicious = String(vertex.is_sus) === "Mencurigakan";

      let nodeColor = "#928208";
      if (isMain) {
        nodeColor = "#1976d2";
      } else if (isSuspicious) {
        nodeColor = "#f44336";
      }

      g.addNode(id, {
        label: isMain ? `CIF: ${id} (Main)` : `CIF: ${id}`,
        size,
        x: position.x,
        y: position.y,
        color: nodeColor,
        borderColor: isSuspicious ? "#d32f2f" : "transparent",
        borderSize: isSuspicious ? 3 : 0,
        properties: { isMain, isSuspicious },
      });
    });

    edges.forEach((edge: any) => {
      if (!g.hasNode(edge.from) || !g.hasNode(edge.to)) return;

      const isSelfLoop = edge.from === edge.to;
      const existingEdgeKey = g.edge(edge.from, edge.to);
      if (existingEdgeKey) {
        const existing = g.getEdgeAttributes(existingEdgeKey);
        const extra = Number(edge.amount) || 0;
        g.setEdgeAttribute(existingEdgeKey, "label", `${existing.label} +${extra}`);
        return;
      }

      let edgeColor: string;
      if (isSelfLoop) {
        edgeColor = "#9c27b0";
      } else if (edge.from === cif || edge.to === cif) {
        edgeColor = verticesMapRef.current ? "#f44336" : "#1976d2";
      } else if (edge.amount >= 100) {
        edgeColor = "#f44336";
      } else if (edge.amount >= 10) {
        edgeColor = "#ff9800";
      } else {
        edgeColor = "#928208";
      }

      g.addEdge(edge.from, edge.to, {
        label: isSelfLoop ? "LOOP" : `${edge.amount}`,
        type: "arrow",
        color: edgeColor,
        size: isSelfLoop ? 8 : 4,
      });
    });

    graphRef.current = g;
    setNodeCount(g.order);
    setEdgeCount(g.size);
    return g;
  }, [communityGraphData, cif, customerData]);

  useEffect(() => {
    if (!containerRef.current) return;

    if (sigmaRef.current) {
      sigmaRef.current.kill();
      sigmaRef.current = null;
    }

    const graph = buildGraphFromData();
    if (!graph) return;

    try {
      forceAtlas2.assign(graph, {
        iterations: 50,
        settings: {
          gravity: 0.5,
          strongGravityMode: true,
          scalingRatio: 1,
          slowDown: 1, // pengganti kontrol kecepatan iterasi jika diperlukan
        },
      });
    } catch (e) {
      console.warn("forceAtlas2 failed to run", e);
    }

    const storeOriginalPosition = (node: string, g: Graph) => {
      originalPositionsRef.current[node] = {
        x: g.getNodeAttribute(node, "x"),
        y: g.getNodeAttribute(node, "y"),
      };
    };
    graph.nodes().forEach((node) => storeOriginalPosition(node, graph));

    const sigma = new Sigma(graph, containerRef.current, {
      allowInvalidContainer: true,
      renderEdgeLabels: true,
      minCameraRatio: 0.05,
      maxCameraRatio: 10,
      defaultNodeType: "circle",
      nodeReducer: (node, data) => {
        const isMain = data.properties?.isMain;
        const isSuspicious = data.properties?.isSuspicious;
        let nodeColor = data.color;
        if (!isMain) {
          nodeColor = isSuspicious ? "#f44336" : "#9e9e9e";
        }
        return {
          ...data,
          color: nodeColor,
          borderColor: isSuspicious ? "#d32f2f" : "transparent",
          borderSize: isSuspicious ? 3 : 0,
          size: isMain ? data.size : data.size || 10,
        };
      },
    });

    sigma.getCamera().setState({ ratio: 0.6 });
    sigmaRef.current = sigma;

    const resizeObserver = new ResizeObserver(() => {
      if (sigmaRef.current) {
        sigmaRef.current.refresh();
      }
    });
    resizeObserver.observe(containerRef.current);

    // Fungsionalitas interaksi seret (drag & drop node)
    let draggedNode: string | null = null;
    const mouse = sigma.getMouseCaptor();

    sigma.on("downNode", (e) => {
      draggedNode = e.node;
      mouse.enabled = false;
    });

    const handleMouseMove = (event: MouseEvent) => {
      if (!draggedNode || !containerRef.current || !sigmaRef.current) return;

      const rect = containerRef.current.getBoundingClientRect();
      const x = event.clientX - rect.left;
      const y = event.clientY - rect.top;
      const pos = sigmaRef.current.viewportToGraph({ x, y });

      graph.setNodeAttribute(draggedNode, "x", pos.x);
      graph.setNodeAttribute(draggedNode, "y", pos.y);
      sigmaRef.current.refresh();
    };

    const release = () => {
      draggedNode = null;
      mouse.enabled = true;
    };

    globalThis.addEventListener("mousemove", handleMouseMove);
    globalThis.addEventListener("mouseup", release);

    sigma.on("clickNode", (e) => {
      const nodeId = e.node;
      const nodeData = graph.getNodeAttributes(nodeId);
      const vertexData = verticesMapRef.current[nodeId] || {};
      setSelectedNode({
        id: nodeId,
        label: nodeData.label,
        properties: vertexData,
        isMain: nodeData.properties?.isMain,
        isSuspicious: nodeData.properties?.isSuspicious,
      });
    });

    sigma.on("clickStage", () => {
      setSelectedNode(null);
    });

    return () => {
      globalThis.removeEventListener("mousemove", handleMouseMove);
      globalThis.removeEventListener("mouseup", release);
      resizeObserver.disconnect();
      sigma.kill();
      sigmaRef.current = null;
    };
  }, [buildGraphFromData]);

  useEffect(() => {
    if (!containerRef.current) return;
    const bgColor = backgroundTheme === "dark" ? "#0f1720" : "#ffffff";
    containerRef.current.style.background = bgColor;
  }, [backgroundTheme, isFullscreen]);

  useEffect(() => {
    const handleFullscreenChange = () => {
      setIsFullscreen(!!document.fullscreenElement);
    };
    document.addEventListener("fullscreenchange", handleFullscreenChange);
    return () =>
      document.removeEventListener("fullscreenchange", handleFullscreenChange);
  }, []);

  const handleRefresh = () => {
    if (graphRef.current && sigmaRef.current) {
      resetGraphNodePositions(graphRef.current, originalPositionsRef.current);
      sigmaRef.current.refresh();
    }
  };

  const handleZoomIn = () => {
    if (sigmaRef.current) {
      sigmaRef.current.getCamera().animatedZoom({ duration: 600 });
    }
  };

  const handleZoomOut = () => {
    if (sigmaRef.current) {
      sigmaRef.current.getCamera().animatedUnzoom({ duration: 600 });
    }
  };

  const handleResetZoom = () => {
    if (sigmaRef.current) {
      sigmaRef.current.getCamera().animatedReset({ duration: 600 });
    }
  };

  const toggleTheme = () => {
    const newTheme = backgroundTheme === "dark" ? "transparent" : "dark";
    onBackgroundThemeChange?.(newTheme);
  };

  const toggleFullscreen = () => {
    if (document.fullscreenElement) {
      document.exitFullscreen();
    } else {
      containerRef.current?.requestFullscreen();
    }
  };

  const hasData = !!(
    communityGraphData?.data?.vertices ||
    communityGraphData?.vertices
  );

  let buttonBackgroundColor: string;
  if (isFullscreen) {
    buttonBackgroundColor =
      backgroundTheme === "dark"
        ? "rgba(15, 23, 32, 0.8)"
        : "rgba(255, 255, 255, 0.8)";
  } else {
    buttonBackgroundColor = "transparent";
  }

  if (!hasData) return null;

  return (
    <Box sx={{ p: 1 }}>
      <Box
        sx={{
          mb: 2,
          display: "flex",
          gap: 1,
          flexWrap: "wrap",
          alignItems: "center",
        }}
      >
        <Button
          variant="outlined"
          size="small"
          startIcon={<RefreshIcon />}
          onClick={handleRefresh}
          sx={{ backgroundColor: buttonBackgroundColor }}
        >
          Refresh
        </Button>
        <Button
          variant="outlined"
          size="small"
          onClick={toggleTheme}
          sx={{ backgroundColor: buttonBackgroundColor }}
        >
          {backgroundTheme === "dark" ? "Light" : "Dark"}
        </Button>
        <Button
          variant="outlined"
          size="small"
          startIcon={isFullscreen ? <FullscreenExitIcon /> : <FullscreenIcon />}
          onClick={toggleFullscreen}
          sx={{ backgroundColor: buttonBackgroundColor }}
        >
          {isFullscreen ? "Exit Fullscreen" : "Fullscreen"}
        </Button>
        <Typography variant="caption" sx={{ ml: 2, color: "text.secondary" }}>
          {nodeCount} nodes, {edgeCount} relationships
        </Typography>
      </Box>

      {statistics && (
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <Typography variant="h6" sx={{ mb: 1 }}>
              Summary
            </Typography>
            <Box
              sx={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
                gap: 2,
              }}
            >
              <Box>
                <Typography variant="caption" color="text.secondary">
                  Total Transaksi
                </Typography>
                <Typography variant="body1" sx={{ fontWeight: 600 }}>
                  {statistics.total_transactions ?? "N/A"}
                </Typography>
              </Box>
              <Box>
                <Typography variant="caption" color="text.secondary">
                  Total Amount
                </Typography>
                <Typography variant="body1" sx={{ fontWeight: 600 }}>
                  {statistics.total_amount ? statistics.total_amount + " gram" : "N/A"}
                </Typography>
              </Box>
              <Box>
                <Typography variant="caption" color="text.secondary">
                  Sender Mencurigakan
                </Typography>
                <Typography variant="body1" sx={{ fontWeight: 600, color: "#f44336" }}>
                  {statistics.suspicious_senders ?? "N/A"}
                </Typography>
              </Box>
              <Box>
                <Typography variant="caption" color="text.secondary">
                  Receiver Mencurigakan
                </Typography>
                <Typography variant="body1" sx={{ fontWeight: 600, color: "#f44336" }}>
                  {statistics.suspicious_receivers ?? "N/A"}
                </Typography>
              </Box>
              <Box>
                <Typography variant="caption" color="text.secondary">
                  Relay Counts
                </Typography>
                <Typography variant="body1" sx={{ fontWeight: 600 }}>
                  {statistics.relay_counts ?? "N/A"}
                </Typography>
              </Box>
            </Box>
          </CardContent>
        </Card>
      )}

      <Box sx={{ display: "flex", gap: 2, alignItems: "flex-start" }}>
        <Box sx={{ flex: 1, position: "relative" }}>
          <div ref={containerRef} style={{ width: "100%", height: "600px" }} />
          <GraphZoomControls
            onZoomIn={handleZoomIn}
            onZoomOut={handleZoomOut}
            onResetZoom={handleResetZoom}
          />
        </Box>

        {selectedNode && (
          <Box sx={{ width: "320px" }}>
            <Card>
              <CardContent>
                <Box
                  sx={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    mb: 1,
                  }}
                >
                  <Typography variant="h6">Node Detail </Typography>
                  <Button size="small" onClick={() => setSelectedNode(null)}>
                    Close
                  </Button>
                </Box>
                <Box sx={{ mb: 1 }}>
                  <Typography variant="body2">
                    <strong>CIF:</strong> {selectedNode.id}
                  </Typography>
                </Box>
                {selectedNode.isMain && (
                  <Box sx={{ mb: 1 }}>
                    <Typography
                      variant="caption"
                      sx={{
                        bgcolor: "#d32f2f",
                        color: "#fff",
                        px: 1,
                        py: 0.25,
                        borderRadius: 1,
                      }}
                    >
                      Node Utama
                    </Typography>
                  </Box>
                )}

                {selectedNode.properties &&
                  Object.keys(selectedNode.properties).length > 0 && (
                    <>
                      <Typography variant="subtitle2" sx={{ mt: 1, mb: 1 }}>
                        Informasi Transaksi
                      </Typography>
                      {Object.entries(selectedNode.properties).map(
                        ([key, value]) => {
                          let displayValue: string;
                          if (value == null) {
                            displayValue = "N/A";
                          } else if (
                            typeof value === "string" ||
                            typeof value === "number" ||
                            typeof value === "boolean"
                          ) {
                            displayValue = String(value);
                          } else {
                            displayValue = JSON.stringify(value);
                          }
                          const isSuspicious =
                            key === "is_sus" &&
                            String(value).toLowerCase().includes("mencurigakan");
                          return (
                            <Box
                              key={key}
                              sx={{
                                mb: 1,
                                display: "flex",
                                justifyContent: "space-between",
                                gap: 1,
                              }}
                            >
                              <Typography
                                variant="body2"
                                sx={{ color: "text.secondary" }}
                              >
                                {key.replaceAll("_", " ")}
                              </Typography>
                              <Typography
                                variant="body2"
                                sx={{
                                  fontWeight: 600,
                                  color: (() => {
                                    if (isSuspicious) {
                                      return "#f44336";
                                    }
                                    if (key === "is_sus") {
                                      return "#9e9e9e";
                                    }
                                    return "inherit";
                                  })(),
                                  textAlign: "right",
                                }}
                              >
                                {displayValue}
                              </Typography>
                            </Box>
                          );
                        },
                      )}
                    </>
                  )}

             
              </CardContent>
            </Card>
          </Box>
        )}
      </Box>

      <Card sx={{ mt: 2 }}>
        <CardContent>
          <Typography variant="h6" sx={{ mb: 1 }}>
            Legend
          </Typography>
          <Box sx={{ display: "flex", gap: 3, flexWrap: "wrap", alignItems: "center" }}>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
              <Box sx={{ width: 16, height: 16, borderRadius: "50%", bgcolor: "#1976d2", border: "2px solid #1976d2" }} />
              <Typography variant="body2">Node Utama</Typography>
            </Box>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
              <Box sx={{ width: 16, height: 16, borderRadius: "50%", bgcolor: "#f44336", border: "2px solid #d32f2f" }} />
              <Typography variant="body2">Mencurigakan</Typography>
            </Box>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
              <Box sx={{ width: 16, height: 16, borderRadius: "50%", bgcolor: "#9e9e9e", border: "2px solid transparent" }} />
              <Typography variant="body2">Tidak Mencurigakan</Typography>
            </Box>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
              <Box sx={{ width: 32, height: 3, bgcolor: "#f44336", borderRadius: 1 }} />
              <Typography variant="body2">Edge ke Utama (Mencurigakan)</Typography>
            </Box>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
              <Box sx={{ width: 32, height: 3, bgcolor: "#1976d2", borderRadius: 1 }} />
              <Typography variant="body2">Edge ke Utama (Tidak Mencurigakan)</Typography>
            </Box>
          </Box>
        </CardContent>
      </Card>

      <CustomerDetailPopup
        open={!!customerDetailCif}
        onClose={() => setCustomerDetailCif(null)}
        cif={customerDetailCif}
      />
    </Box>
  );
}
