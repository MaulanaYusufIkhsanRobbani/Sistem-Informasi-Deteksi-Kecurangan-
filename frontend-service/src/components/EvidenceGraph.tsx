import { useEffect, useRef, useState, useCallback } from "react";
import {
  Box,
  Button,
  Typography,
  CircularProgress,
  Paper,
  Chip,
  Card,
  CardContent,
  FormControlLabel,
  Switch,
} from "@mui/material";
import {
  Refresh as RefreshIcon,
  Fullscreen as FullscreenIcon,
  FullscreenExit as FullscreenExitIcon,
} from "@mui/icons-material";
import Graph from "graphology";
import forceAtlas2 from "graphology-layout-forceatlas2";
import Sigma from "sigma";
import {
  GraphZoomControls,
  resetGraphNodePositions,
} from "./graph/GraphControls";
import { Coordinates, MouseCoords } from "sigma/types";

// Seeded random number generator (mulberry32)
// SonarQube fix: Using seeded PRNG instead of Math.random for predictable results
const createSeededRandom = (seed: number) => {
  let t = seed;
  return () => {
    t += 0x6d2b79f5;
    let lt = t;
    lt = Math.imul(lt ^ (lt >>> 15), lt | 1);
    lt = lt ^ (lt + Math.imul(lt ^ (lt >>> 7), lt | 61));
    return ((lt ^ (lt >>> 14)) >>> 0) / 16448375;
  };
};

// Helper styling functions
type NodeType =
  | "nasabah"
  | "transaksi"
  | "te_transaction"
  | "te_jual"
  | "te_beli"
  | "te_transfer"
  | "transaction_non_tunai"
  | "outlet"
  | "no_rek_bank"
  | "ktp"
  | "hp"
  | "nik";

const colorMap: Record<NodeType, string> = {
  nasabah: "#1976d2", // Blue
  transaksi: "#388e3c", // Green
  te_transaction: "#f57c00", // Orange
  te_jual: "#ff5722", // Deep Orange
  te_beli: "#8bc34a", // Light Green
  te_transfer: "#5d21f3ff", // Blue
  transaction_non_tunai: "#e91e63",
  outlet: "#f44336", // Red
  no_rek_bank: "#009688",
  ktp: "#9c27b0", // Purple
  hp: "#ffeb3b", // Yellow
  nik: "#795548", // Brown
};

const typeCenters: Record<NodeType, { x: number; y: number }> = {
  nasabah: { x: 0, y: 0 },
  transaksi: { x: 312, y: 0 },
  te_transaction: { x: 155, y: 270 },
  te_jual: { x: 250, y: 300 },
  te_beli: { x: 62, y: 240 },
  te_transfer: { x: 155, y: 180 },
  transaction_non_tunai: { x: -155, y: 270 },
  outlet: { x: 0, y: -312 },
  no_rek_bank: { x: -155, y: -270 },
  ktp: { x: 155, y: -270 }, // same as id_number
  hp: { x: 0, y: -375 }, // same as phone_number
  nik: { x: 155, y: -270 },
};

const getNodeColor = (type: string) => {
  return colorMap[type as NodeType] || "#a321cbff";
};

const getBaseSize = (type: NodeType) => {
  switch (type) {
    case "nasabah":
      return 10;
    case "transaksi":
      return 10;
    case "te_transaction":
      return 10;
    case "te_jual":
      return 10;
    case "te_beli":
      return 10;
    case "te_transfer":
      return 10;
    case "transaction_non_tunai":
      return 10;
    case "no_rek_bank":
      return 10;
    case "outlet":
      return 10;
    case "ktp":
      return 10;
    case "hp":
      return 10;
    case "nik":
      return 10;
    default:
      return 8;
  }
};

const getTransactionSize = (value: number) => {
  // Only make nodes bigger for high-value transactions (>= 1 million)
  if (!value || value < 10000000) return 10;
  return Math.min(10, 3 + Math.log(value + 1) * 2);
};

interface EvidenceGraphProps {
  readonly cif?: string;
  readonly backgroundTheme?: "dark" | "transparent";
  readonly onBackgroundThemeChange?: (theme: "dark" | "transparent") => void;
  readonly customerData?: any;
  readonly creditTransactions?: any[];
  readonly teTransactions?: any[];
  readonly nonTunaiTransactions?: any[];
  readonly evidenceGraphData?: any;
}

// Main React component (default export)
export default function EvidenceGraph({
  cif,
  backgroundTheme = "transparent",
  onBackgroundThemeChange,
  customerData,
  creditTransactions = [],
  teTransactions = [],
  nonTunaiTransactions = [],
  evidenceGraphData,
}: EvidenceGraphProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const graphRef = useRef<any>(null);
  const sigmaRef = useRef<any>(null);
  const originalPositionsRef = useRef<Record<string, { x: number; y: number }>>(
    {},
  );

  const positionsSignatureRef = useRef<string | null>(null);
  const [nodeCount, setNodeCount] = useState(0);
  const [edgeCount, setEdgeCount] = useState(0);
  const [selectedNode, setSelectedNode] = useState<any>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [visibleTypes, setVisibleTypes] = useState<Record<NodeType, boolean>>({
    nasabah: true,
    transaksi: true,
    te_transaction: true,
    te_jual: true,
    te_beli: true,
    te_transfer: true,
    transaction_non_tunai: true,
    outlet: true,
    no_rek_bank: true,
    ktp: true,
    hp: true,
    nik: true,
  });
  const [availableTypes, setAvailableTypes] = useState<Set<NodeType>>(
    new Set(),
  );

  const hasLinkTypeData = (linkType: string): boolean => {
    return (
      evidenceGraphData?.data?.links?.[linkType] &&
      Object.keys(evidenceGraphData.data.links[linkType]).length > 0
    );
  };

  // Helper to extract TE transaction types from transactions
  const extractTeTypes = (transactions: any[]): Set<NodeType> => {
    const teTypes = new Set<NodeType>();
    transactions.forEach((t: any) => {
      if (t.jenis_transaksi === "SALE") teTypes.add("te_jual");
      else if (t.jenis_transaksi === "BUY") teTypes.add("te_beli");
      else teTypes.add("te_transfer");
    });
    return teTypes;
  };


  // Helper to check if any transactions have outlet
  const hasOutletData = (): boolean => {
    const creditTx = creditTransactions || [];
    const teTx = teTransactions || [];
    const nonTunaiTx = nonTunaiTransactions || [];

    return (
      creditTx.some((t: any) => t.kode_outlet || t.nama_outlet) ||
      teTx.some((t: any) => t.kode_outlet || t.nama_outlet) ||
      nonTunaiTx.some((t: any) => t.kode_outlet || t.nama_outlet)
    );
  };


  // Helper to determine available node types
  const getAvailableTypes = (): Set<NodeType> => {
    const availableTypes = new Set<NodeType>();
    availableTypes.add("nasabah");

    // Check link types
    const linkTypes = ["hp", "ktp", "no_rek_bank"];
    linkTypes.forEach((type) => {
      if (hasLinkTypeData(type)) {
        availableTypes.add(type as NodeType);
      }
    });

    // Check credit transactions
    if (creditTransactions?.length > 0) {
      availableTypes.add("transaksi");
    }

    // Check TE transactions
    if (teTransactions?.length > 0) {
      const teTypes = extractTeTypes(teTransactions);
      teTypes.forEach((type) => availableTypes.add(type));
    }

    // Check non-tunai transactions
    if (nonTunaiTransactions?.length > 0) {
      availableTypes.add("transaction_non_tunai");
    }

    // Check for outlet data
    if (hasOutletData()) {
      availableTypes.add("outlet");
    }

    return availableTypes;
  };

  // Data builder using real transaction data
  const buildGraphFromData = useCallback(() => {
    if (!customerData) return null;

    // create new graph
    const g = new Graph();

    const customer = customerData.customer;

    const availableTypes = getAvailableTypes();
    setAvailableTypes(availableTypes);

    const seededRandom = createSeededRandom(
      customer.cif
        .split("")
        .reduce((a: number, b: string) => a + b.charCodeAt(0), 0),
    );

    const processCifItem = (item: any, cifMap: Map<string, any>) => {
      if (!cifMap.has(item.cif)) {
        cifMap.set(item.cif, { label: `CIF: ${item.cif}`, properties: {} });
      }
    };

    // Helper to process all items for a single identifier
    const processItemsForIdentifier = (
      items: any[],
      cifMap: Map<string, any>,
    ) => {
      items.forEach((item: any) => processCifItem(item, cifMap));
    };

    // Helper to process identifier for CIF collection (inline logic to avoid deep nesting)
    const processIdentifierForCifCollection = (
      identifier: string,
      links: Record<string, any[]>,
      cifMap: Map<string, any>,
    ) => {
      const items = links[identifier];
      if (items) {
        processItemsForIdentifier(items, cifMap);
      }
    };

    // Helper to collect CIFs from a single link type
    const collectCifsFromLinkType = (
      linkType: string,
      cifMap: Map<string, any>,
    ) => {
      const links = evidenceGraphData?.data?.links[linkType];
      if (!links) return;

      Object.keys(links).forEach((identifier) => {
        processIdentifierForCifCollection(identifier, links, cifMap);
      });
    };

    // Helper to collect CIFs from links
    const collectCifsFromLinks = (cifMap: Map<string, any>) => {
      const linkTypes = ["hp", "ktp", "no_rek_bank"];
      linkTypes.forEach((linkType) =>
        collectCifsFromLinkType(linkType, cifMap),
      );
    };

    // Helper to add a single edge for CIF item
    const addEdgeForCifItem = (
      item: any,
      identifier: string,
      g: Graph,
      linkType: string,
    ) => {
      if (!g.hasNode(item.cif)) return;
      g.addEdge(identifier, item.cif, {
        label: linkType.toUpperCase(),
        color: getNodeColor(linkType),
        size: 1,
      });
    };

    // Helper to add edges for CIF items
    const addEdgesForCifItems = (
      cifs: any[],
      identifier: string,
      g: Graph,
      linkType: string,
    ) => {
      cifs.forEach((item: any) =>
        addEdgeForCifItem(item, identifier, g, linkType),
      );
    };

    // Helper to add edges for a single identifier
    const addEdgesForIdentifier = (
      identifier: string,
      links: Record<string, any[]>,
      g: Graph,
      linkType: string,
    ) => {
      const cifs = links[identifier];
      if (cifs) {
        addEdgesForCifItems(cifs, identifier, g, linkType);
      }
    };

    // Helper to create a single identifier node
    const createIdentifierNode = (
      identifier: string,
      linkType: string,
      g: Graph,
    ) => {
      const center = typeCenters[linkType as NodeType] || { x: 0, y: 0 };
      const x = center.x + (seededRandom() - 0.5) * 100;
      const y = center.y + (seededRandom() - 0.5) * 100;
      g.addNode(identifier, {
        label: identifier,
        properties: { type: linkType },
        size: getBaseSize(linkType as NodeType),
        x,
        y,
        color: getNodeColor(linkType),
      });
    };

    // Helper to process a single identifier node and edges
    const processIdentifierNode = (
      identifier: string,
      links: Record<string, any[]>,
      g: Graph,
      linkType: string,
    ) => {
      createIdentifierNode(identifier, linkType, g);
      addEdgesForIdentifier(identifier, links, g, linkType);
    };

    // Helper to process link type for identifier nodes
    const processLinkTypeForIdentifiers = (linkType: string, g: Graph) => {
      const links = evidenceGraphData?.data?.links[linkType];
      if (!links || !visibleTypes[linkType as NodeType]) return;

      Object.keys(links).forEach((identifier) => {
        processIdentifierNode(identifier, links, g, linkType);
      });
    };

    // Helper to add identifier nodes and edges
    const addIdentifierNodesAndEdges = (g: Graph) => {
      const linkTypes = ["hp", "ktp", "no_rek_bank"];

      linkTypes.forEach((linkType) =>
        processLinkTypeForIdentifiers(linkType, g),
      );
    };

    // Helper to add CIF node from node data
    const addCifNodeFromData = (cif: string, data: any, g: Graph) => {
      if (!cif || g.hasNode(cif)) return; // Skip if cif is invalid or node already exists
      const isMain = data.level === 0;
      g.addNode(cif, {
        label: data.label,
        properties: { type: "nasabah", ...data.properties },
        size: 10,
        x: isMain ? 0 : (seededRandom() - 0.5) * 200,
        y: isMain ? 0 : (seededRandom() - 0.5) * 200,
        color: getNodeColor("nasabah"),
      });
    };

    // Helper to add a single evidence graph node
    const addEvidenceGraphNode = (node: any, cifMap: Map<string, any>) => {
      if (node.type === "nasabah" || node.type === "related_customer") {
        cifMap.set(node.cif, {
          label: node.label,
          properties: node.properties || {},
        });
      }
      
    };

    // Helper to add evidence graph nodes from API
    const addEvidenceGraphNodes = (g: Graph) => {
      if (!evidenceGraphData?.data?.nodes || !evidenceGraphData?.data?.links)
        return;

      // Collect all CIFs from nodes
      const cifMap = new Map<string, any>();
      evidenceGraphData.data.nodes.forEach((node: any) => {
        addEvidenceGraphNode(node, cifMap);
      });

      // Collect CIFs from links
      collectCifsFromLinks(cifMap);

      // Add all customer nodes
      if (visibleTypes["nasabah"]) {
        cifMap.forEach((data, cif) => {
          addCifNodeFromData(cif, data, g);
        });
      }

      // Add shared identifier nodes and edges
      addIdentifierNodesAndEdges(g);
    };

    addEvidenceGraphNodes(g);

    // helper for random positioning
    const randomInRange = (min: number, max: number) =>
      seededRandom() * (max - min) + min;

    // Helper to get edge label and color based on type and value
    const getEdgeDetails = (type: NodeType, val: number) => {
      const isHighVolume = val >= 10000000;
      let edgeLabel = "";
      let edgeColor = getNodeColor(type);

      const typeConfig: Record<
        string,
        { baseLabel: string; highLabel?: string }
      > = {
        transaksi: {
          baseLabel: "TRANSAKSI_KREDIT",
          highLabel: "KREDIT_VOLUME_TINGGI",
        },
        te_jual: { baseLabel: "JUAL", highLabel: "TE_VOLUME_TINGGI" },
        te_beli: { baseLabel: "BELI", highLabel: "TE_VOLUME_TINGGI" },
        te_transfer: { baseLabel: "TRANSFER", highLabel: "TE_VOLUME_TINGGI" },
        transaction_non_tunai: {
          baseLabel: "TRANSAKSI_NON_TUNAI",
          highLabel: "HIGH_VOLUME_NON_TUNAI",
        },
      };

      const config = typeConfig[type];
      if (config) {
        edgeLabel =
          isHighVolume && config.highLabel
            ? config.highLabel
            : config.baseLabel;
        if (isHighVolume && (type.startsWith("te_") || type === "transaksi")) {
          edgeColor = "#f44336";
        }
      }

      return { label: edgeLabel, color: edgeColor };
    };

    // Helper to determine transaction type
    const getTransactionType = (
      baseType: NodeType,
      transaction: any,
    ): NodeType => {
      if (baseType === "te_transaction") {
        switch (transaction.jenis_transaksi) {
          case "SALE":
            return "te_jual";
          case "BUY":
            return "te_beli";
          default:
            return "te_transfer";
        }
      }
      return baseType;
    };

    // Helper to add outlet node and edges
    const addOutletIfNeeded = (transaction: any, transactionId: string) => {
      if (
        !(transaction.kode_outlet || transaction.nama_outlet) ||
        !visibleTypes["outlet"]
      )
        return;

      const outletId = `outlet_${transaction.kode_outlet || transaction.nama_outlet}`;
      if (!g.hasNode(outletId)) {
        const outletCenter = typeCenters.outlet;
        const outletAngle = seededRandom() * Math.PI * 2;
        const outletRadius = randomInRange(50, 100);
        const outletX = outletCenter.x + Math.cos(outletAngle) * outletRadius;
        const outletY = outletCenter.y + Math.sin(outletAngle) * outletRadius;
        g.addNode(outletId, {
          label: transaction.kode_outlet || transaction.nama_outlet,
          properties: {
            type: "outlet",
            kode_outlet: transaction.kode_outlet,
            sub_branch_nm: transaction.sub_branch_nm,
            branch_nm: transaction.branch_nm,
          },
          size: getBaseSize("outlet"),
          x: outletX,
          y: outletY,
          color: getNodeColor("outlet"),
        });
        if (g.hasNode(customer.cif)) {
          g.addEdge(customer.cif, outletId, {
            label: "DI_PROSES",
            color: "#ff9800",
            size: 1,
          });
        }
      }
      g.addEdge(transactionId, outletId, {
        label: "DI_PROSES",
        color: "#ff9800",
        size: 1,
      });
    };

    // Helper to add customer transaction edge
    const addCustomerTransactionEdge = (
      customerCif: string,
      transactionId: string,
      edgeLabel: string,
      edgeColor: string,
    ) => {
      g.addEdge(customerCif, transactionId, {
        label: edgeLabel,
        color: edgeColor,
        size: 1,
      });

      // Random additional edge
      if (seededRandom() < 0.08) {
        g.addEdge(transactionId, customerCif, {
          label: "",
          color: "#bbb",
          size: 0.5,
        });
      }
    };

    // Helper to process a single transaction
    const processTransaction = (
      transaction: any,
      index: number,
      baseType: NodeType,
      customerCif: string,
    ) => {
      const type = getTransactionType(baseType, transaction);
      if (!visibleTypes[type]) return; // skip if not visible

      const center = typeCenters[type];
      const id = `${type}_${transaction.no_kontrak || transaction.no_rekening || transaction.no_rek_bank || "N/A"}_${index}`;
      const val =
        transaction.nilai_up || transaction.nominal_trx || transaction.up || 0;
      const angle = seededRandom() * Math.PI * 2;
      const radius = randomInRange(50, 150);
      const x = center.x + Math.cos(angle) * radius + randomInRange(-10, 10);
      const y = center.y + Math.sin(angle) * radius + randomInRange(-10, 10);

      g.addNode(id, {
        label: `${transaction.no_kontrak || transaction.no_rekening || transaction.no_rek_bank || "N/A"} (${val})`,
        properties: { type, ...transaction },
        size: getTransactionSize(val),
        x,
        y,
        color: getNodeColor(type),
      });

      const { label: edgeLabel, color: edgeColor } = getEdgeDetails(type, val);

      if (g.hasNode(customerCif)) {
        addCustomerTransactionEdge(customerCif, id, edgeLabel, edgeColor);
      }

      addOutletIfNeeded(transaction, id);
    };

    // Helper to add transactions
    const addTransactions = (transactions: any[], baseType: NodeType) => {
      const customerCif = customer.cif;
      transactions.forEach((transaction, index) => {
        processTransaction(transaction, index, baseType, customerCif);
      });
    };

    if (creditTransactions?.length && visibleTypes["transaksi"]) {
      addTransactions(creditTransactions, "transaksi");
    }
    if (
      teTransactions?.length &&
      (visibleTypes["te_jual"] ||
        visibleTypes["te_beli"] ||
        visibleTypes["te_transfer"])
    ) {
      addTransactions(teTransactions, "te_transaction");
    }
    if (
      nonTunaiTransactions?.length &&
      visibleTypes["transaction_non_tunai"]
    ) {
      addTransactions(nonTunaiTransactions, "transaction_non_tunai");
    }

    graphRef.current = g;
    setNodeCount(g.order);
    setEdgeCount(g.size);

    return g;
  }, [customerData, evidenceGraphData, visibleTypes, creditTransactions, teTransactions, nonTunaiTransactions]);

  useEffect(() => {
    if (!containerRef.current || !customerData) return;

    if (sigmaRef.current) {
      sigmaRef.current.kill();
      sigmaRef.current = null;
    }

    const graph = buildGraphFromData();
    if (!graph) return;

    // Build a signature of the current data. If it changed since the cached
    // positions were computed, discard the cache so the fresh graph (which may
    // now include nodes that arrived from evidenceGraphData) is laid out from
    // scratch instead of snapping old nodes back and dropping the new ones.
    const currentSignature = JSON.stringify({
      cif: customerData?.customer?.cif,
      nodes: evidenceGraphData?.data?.nodes?.length ?? 0,
      links: evidenceGraphData?.data?.links
        ? Object.fromEntries(
            Object.entries(evidenceGraphData.data.links).map(([k, v]) => [
              k,
              v && typeof v === "object" ? Object.keys(v).length : 0,
            ]),
          )
        : null,
      visibleTypes,
    });

    if (positionsSignatureRef.current !== currentSignature) {
      originalPositionsRef.current = {};
      positionsSignatureRef.current = currentSignature;
    }

    const hasOriginal = Object.keys(originalPositionsRef.current).length > 0;

    if (!hasOriginal) {
      try {
        const settings = {
          iterations: 50,
          settings: {
            barnesHutOptimize: true,
            gravity: 0.5,
            strongGravityMode: true,
            scalingRatio: 1,
            jitterTolerance: 1,
          },
        };

        forceAtlas2.assign(graph, {
          settings: settings.settings,
          iterations: settings.iterations,
        });
      } catch (e) {
        console.warn("forceAtlas2 failed to run", e);
      }
    }

    // Reset to original positions if exist
    resetGraphNodePositions(graph, originalPositionsRef.current);

    // Helper to store original position
    const storeOriginalPosition = (node: string, graph: Graph) => {
      originalPositionsRef.current[node] = {
        x: graph.getNodeAttribute(node, "x"),
        y: graph.getNodeAttribute(node, "y"),
      };
    };

    // Store original positions if not stored
    if (!hasOriginal) {
      graph.nodes().forEach((node) => {
        storeOriginalPosition(node, graph);
      });
    }

    const sigma = new Sigma(graph, containerRef.current, {
      allowInvalidContainer: true,
      renderEdgeLabels: true,
      minCameraRatio: 0.05,
      maxCameraRatio: 10,

      defaultNodeType: "circle",

      nodeReducer: (node, data) => ({
        ...data,
        color: getNodeColor(data.properties?.type),
        size: data.size || getBaseSize(data.properties?.type),
      }),
    });

    // Cluster labels setup
    interface Cluster {
      label: string;
      x: number;
      y: number;
      color: string;
      positions: { x: number; y: number }[];
    }

    const nodeTypes: NodeType[] = Object.keys(colorMap) as NodeType[];

    const typeClusters: { [key: string]: Cluster } = {};
    nodeTypes.forEach((type) => {
      typeClusters[type] = {
        label: type,
        x: 0,
        y: 0,
        color: colorMap[type],
        positions: [],
      };
    });

    const resizeObserver = new ResizeObserver(() => {
      if (sigmaRef.current) {
        sigmaRef.current.refresh();
      }
    });
    resizeObserver.observe(containerRef.current);

    // Helper to add node position to cluster
    const addNodeToCluster = (
      node: string,
      atts: any,
      typeClusters: { [key: string]: Cluster },
    ) => {
      const type = atts.properties?.type;
      if (type && typeClusters[type]) {
        typeClusters[type].positions.push({ x: atts.x, y: atts.y });
      }
    };

    // Helper to calculate cluster center
    const calculateClusterCenter = (cluster: Cluster) => {
      if (cluster.positions.length > 0) {
        cluster.x =
          cluster.positions.reduce((acc, p) => acc + p.x, 0) /
          cluster.positions.length;
        cluster.y =
          cluster.positions.reduce((acc, p) => acc + p.y, 0) /
          cluster.positions.length;
      }
    };

    graph.forEachNode((node, atts) => {
      addNodeToCluster(node, atts, typeClusters);
    });

    for (const type in typeClusters) {
      calculateClusterCenter(typeClusters[type]);
    }

    let clustersLayer: HTMLDivElement | null = null;
    clustersLayer = document.createElement("div");
    clustersLayer.id = "clustersLayer";
    clustersLayer.style.position = "absolute";
    clustersLayer.style.top = "0";
    clustersLayer.style.left = "0";
    clustersLayer.style.width = "100%";
    clustersLayer.style.height = "100%";
    clustersLayer.style.pointerEvents = "none";
    // Cluster labels removed to avoid showing type names like id_number, phone_number
    clustersLayer.innerHTML = "";

    const container = containerRef.current;
    if (container) {
      container.insertBefore(
        clustersLayer,
        container.querySelector(".sigma-hovers"),
      );
    }

    // Helper to reset cluster positions
    const resetClusterPositions = (typeClusters: {
      [key: string]: Cluster;
    }) => {
      for (const type in typeClusters) {
        typeClusters[type].positions = [];
      }
    };

    // Helper to update cluster positions from graph nodes
    const updateClusterPositions = (
      graph: Graph,
      typeClusters: { [key: string]: Cluster },
    ) => {
      graph.forEachNode((node, atts) => {
        addNodeToCluster(node, atts, typeClusters);
      });
    };

    // Helper to calculate all cluster centers
    const calculateAllClusterCenters = (typeClusters: {
      [key: string]: Cluster;
    }) => {
      for (const type in typeClusters) {
        calculateClusterCenter(typeClusters[type]);
      }
    };

    // Helper to update label positions for clusters
    const updateClusterLabelPositions = (
      typeClusters: { [key: string]: Cluster },
      labels: NodeListOf<HTMLElement>,
      sigma: Sigma,
    ) => {
      let i = 0;
      for (const type in typeClusters) {
        const cluster = typeClusters[type];
        const label = labels[i];
        if (label) {
          const viewportPos = sigma.graphToViewport({
            x: cluster.x,
            y: cluster.y,
          } as Coordinates);
          label.style.top = `${viewportPos.y}px`;
          label.style.left = `${viewportPos.x}px`;
        }
        i++;
      }
    };

    sigma.on("afterRender", () => {
      resetClusterPositions(typeClusters);
      updateClusterPositions(graph, typeClusters);
      calculateAllClusterCenters(typeClusters);

      const labels = clustersLayer?.querySelectorAll(".clusterLabel") || [];
      updateClusterLabelPositions(
        typeClusters,
        labels as NodeListOf<HTMLElement>,
        sigma,
      );
    });

    sigmaRef.current = sigma;

    // Auto-fit the camera to the whole graph after the first render so every
    // node is visible without manual zooming.
    requestAnimationFrame(() => {
      if (sigmaRef.current) {
        sigmaRef.current.getCamera().animatedReset({ duration: 0 });
      }
    });

    // ======================= DRAG NODE PATCH ===========================
    let draggedNode: string | null = null;
    const mouse = sigma.getMouseCaptor();

    // Saat mouse menekan node → mulai drag
    sigma.on("downNode", (e) => {
      draggedNode = e.node;
      mouse.enabled = false; // kamera tidak geser saat drag
    });

    // Handle mouse move globally to allow dragging outside canvas
    const handleMouseMove = (event: MouseEvent) => {
      if (!draggedNode) return;

      const rect = containerRef.current!.getBoundingClientRect();
      const x = event.clientX - rect.left;
      const y = event.clientY - rect.top;
      const pos = sigma.viewportToGraph({ x, y });

      // Constrain position to prevent nodes from going outside reasonable bounds
      pos.x = Math.max(-300, Math.min(300, pos.x));
      pos.y = Math.max(-300, Math.min(300, pos.y));

      graph.setNodeAttribute(draggedNode, "x", pos.x);
      graph.setNodeAttribute(draggedNode, "y", pos.y);

      // Update visual rendering
      sigma.refresh();
    };

    // Ketika mouse dilepas → stop drag
    const release = () => {
      draggedNode = null;
      mouse.enabled = true;
    };

    globalThis.addEventListener("mousemove", handleMouseMove);
    globalThis.addEventListener("mouseup", release);

    sigma.on("clickNode", (e) => {
      const node = e.node;
      const nodeData = graph.getNodeAttributes(node);
      const type = nodeData.properties?.type;
      let additionalData = {};
      if (type?.includes("transaction")) {
        additionalData = { customer: customerData.customer };
      }
      setSelectedNode({
        id: node,
        ...nodeData,
        ...additionalData,
      });
    });

    // Helper to format position event message
    const formatPositionMessage = (
      event: string,
      coords: MouseCoords,
    ): string => {
      return `Event "${event}", x ${coords.x}, y ${coords.y}`;
    };

    // Helper to format node/edge event message
    const formatItemMessage = (
      event: string,
      itemType: "node" | "edge" | "positions",
      item: string | MouseCoords,
    ): string => {
      const label =
        itemType === "node"
          ? graph!.getNodeAttribute(item, "label")
          : graph!.getEdgeAttribute(item, "label");
      let message = `Event "${event}", ${itemType} ${label || "with no label"} (id "${item as string}")`;

      if (itemType === "edge") {
        message += `, source ${graph!.getSourceAttribute(item, "label")}, target: ${graph!.getTargetAttribute(item, "label")}`;
      }

      return message;
    };

    // Logging function for events
    function logEvent(
      event: string,
      itemType: "node" | "edge" | "positions",
      item: string | MouseCoords,
    ): void {
      if (!item || !itemType) return;

      if (itemType === "positions") {
        formatPositionMessage(event, item as MouseCoords);
      } else {
        formatItemMessage(event, itemType, item);
      }

    }

    // Stage events
    const stageEvents = [
      "downStage",
      "clickStage",
      "doubleClickStage",
      "wheelStage",
    ] as const;
    stageEvents.forEach((eventType) => {
      sigma.on(eventType, ({ event }) => {
        logEvent(eventType, "positions", event);
      });
    });

    return () => {
      if (clustersLayer) {
        clustersLayer.remove();
      }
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

  const handleRefresh = () => {
    if (graphRef.current && sigmaRef.current) {
      resetGraphNodePositions(graphRef.current, originalPositionsRef.current);
      sigmaRef.current.refresh();
    }
  };

  const handleZoomIn = () => {
    if (sigmaRef.current) {
      const camera = sigmaRef.current.getCamera();
      camera.animatedZoom({ duration: 600 });
    }
  };

  const handleZoomOut = () => {
    if (sigmaRef.current) {
      const camera = sigmaRef.current.getCamera();
      camera.animatedUnzoom({ duration: 600 });
    }
  };

  const handleResetZoom = () => {
    if (sigmaRef.current) {
      const camera = sigmaRef.current.getCamera();
      camera.animatedReset({ duration: 600 });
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

  useEffect(() => {
    const handleFullscreenChange = () => {
      setIsFullscreen(!!document.fullscreenElement);
    };
    document.addEventListener("fullscreenchange", handleFullscreenChange);
    return () =>
      document.removeEventListener("fullscreenchange", handleFullscreenChange);
  }, []);

  const handleTypeChange = useCallback((type: NodeType, checked: boolean) => {
    setVisibleTypes((prev) => ({ ...prev, [type]: checked }));
  }, []);

  if (!customerData) {
    return (
      <Box sx={{ display: "flex", justifyContent: "center", p: 4 }}>
        <CircularProgress size={60} />
        <Typography sx={{ ml: 2 }}>Loading evidence graph...</Typography>
      </Box>
    );
  }

  const buttonBackgroundColor = (() => {
    if (isFullscreen) {
      return backgroundTheme === "dark"
        ? "rgba(15, 23, 32, 0.8)"
        : "rgba(255, 255, 255, 0.8)";
    } else {
      return "transparent";
    }
  })();

  const themeButtonBackgroundColor = (() => {
    if (isFullscreen) {
      return backgroundTheme === "dark"
        ? "rgba(15, 23, 32, 0.8)"
        : "rgba(255, 255, 255, 0.8)";
    } else {
      return "transparent";
    }
  })();

  const legendTypes = Object.entries(colorMap).filter(([type]) =>
    availableTypes.has(type as NodeType),
  );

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
          sx={{ backgroundColor: themeButtonBackgroundColor }}
        >
          {backgroundTheme === "dark" ? "Light" : "Dark"}
        </Button>
        <Button
          variant="outlined"
          size="small"
          startIcon={isFullscreen ? <FullscreenExitIcon /> : <FullscreenIcon />}
          onClick={toggleFullscreen}
          sx={{ backgroundColor: themeButtonBackgroundColor }}
        >
          {isFullscreen ? "Exit Fullscreen" : "Fullscreen"}
        </Button>
        <Typography variant="caption" sx={{ ml: 2, color: "text.secondary" }}>
          {nodeCount} nodes, {edgeCount} relationships
        </Typography>
      </Box>

      <Box sx={{ display: "flex", gap: 2, alignItems: "flex-start" }}>
        <Box sx={{ flex: 1, position: "relative" }}>
          <div ref={containerRef} style={{ height: "600px" }} />
          <GraphZoomControls
            onZoomIn={handleZoomIn}
            onZoomOut={handleZoomOut}
            onResetZoom={handleResetZoom}
          />
        </Box>

        {/* Node Details Panel */}
        {selectedNode && (
          <Box sx={{ width: "300px" }}>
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
                  <Typography variant="h6">Node Details</Typography>
                  <Button size="small" onClick={() => setSelectedNode(null)}>
                    Close
                  </Button>
                </Box>
                <Box sx={{ mb: 1 }}>
                  <Typography variant="body2">
                    <strong>ID:</strong> {selectedNode.id}
                  </Typography>
                </Box>
                <Box sx={{ mb: 1 }}>
                  <Typography variant="body2">
                    <strong>Type:</strong>{" "}
                    {selectedNode.properties?.type || "N/A"}
                  </Typography>
                </Box>
                <Box sx={{ mb: 1 }}>
                  <Typography variant="body2">
                    <strong>Label:</strong> {selectedNode.label || "N/A"}
                  </Typography>
                </Box>

                {selectedNode.properties &&
                  Object.keys(selectedNode.properties).length > 0 && (
                    <>
                      <Typography variant="h6" sx={{ mt: 2, mb: 1 }}>
                        Properties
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
                          return (
                            <Box key={key} sx={{ mb: 1 }}>
                              <Typography variant="body2">
                                <strong>{key}:</strong> {displayValue}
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

      {/* Legend */}
      <Paper sx={{ mt: 2, p: 2 }}>
        <Typography variant="h6" gutterBottom>
          Legend
        </Typography>
        <Box sx={{ display: "flex", gap: 2, flexWrap: "wrap" }}>
          {legendTypes.map(([type, color]) => (
            <FormControlLabel
              key={type}
              control={
                <Switch
                  checked={visibleTypes[type as NodeType]}
                  onChange={(e) =>
                    handleTypeChange(type as NodeType, e.target.checked)
                  }
                />
              }
              label={
                <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                  <Box
                    sx={{
                      width: 16,
                      height: 16,
                      borderRadius: "50%",
                      bgcolor: color,
                    }}
                  />
                  <Typography variant="body2">
                    {type.replaceAll("_", " ").toUpperCase()}
                  </Typography>
                </Box>
              }
            />
          ))}
        </Box>

        <Typography variant="subtitle2" sx={{ mt: 2, mb: 1 }}>
          Relationship Types:
        </Typography>
        <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
          <Chip label="TRANSAKSI_KREDIT" variant="outlined" />
          <Chip label="KREDIT_VOLUME_TINGGI" variant="outlined" color="error" />
          <Chip label="JUAL" variant="outlined" color="error" />
          <Chip label="BELI" variant="outlined" />
          <Chip label="TRANSFER" variant="outlined" />
          <Chip label="TE_VOLUME_TINGGI" variant="outlined" color="error" />
          <Chip label="TRANSAKSI_NON_TUNAI" variant="outlined" />
          <Chip
            label="HIGH_VOLUME_NON_TUNAI"
            variant="outlined"
            color="error"
          />
          <Chip label="DI_PROSES" variant="outlined" />
          <Chip label="HP" variant="outlined" />
          <Chip label="KTP" variant="outlined" />
          <Chip label="NO_REK_BANK" variant="outlined" />
        </Box>
      </Paper>
    </Box>
  );
}
