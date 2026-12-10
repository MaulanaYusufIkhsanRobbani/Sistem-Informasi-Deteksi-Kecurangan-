import React from "react";
import { Box, Button } from "@mui/material";
import { CenterFocusStrong as ResetZoomIcon } from "@mui/icons-material";

export interface GraphZoomControlsProps {
  onZoomIn: () => void;
  onZoomOut: () => void;
  onResetZoom: () => void;
}

export const GraphZoomControls: React.FC<GraphZoomControlsProps> = ({
  onZoomIn,
  onZoomOut,
  onResetZoom,
}) => (
  <Box
    sx={{
      position: "absolute",
      bottom: 10,
      left: 10,
      display: "flex",
      flexDirection: "column",
      gap: 1,
    }}
  >
    <Button
      variant="outlined"
      size="medium"
      onClick={onZoomIn}
      sx={{
        backgroundColor: "rgba(255, 255, 255, 0.8)",
        width: 40,
        height: 40,
        minWidth: "auto",
        fontSize: "20px",
      }}
    >
      +
    </Button>
    <Button
      variant="outlined"
      size="medium"
      onClick={onZoomOut}
      sx={{
        backgroundColor: "rgba(255, 255, 255, 0.8)",
        width: 40,
        height: 40,
        minWidth: "auto",
        fontSize: "20px",
      }}
    >
      -
    </Button>
    <Button
      variant="outlined"
      size="medium"
      onClick={onResetZoom}
      sx={{
        backgroundColor: "rgba(255, 255, 255, 0.8)",
        width: 40,
        height: 40,
        minWidth: "auto",
      }}
    >
      <ResetZoomIcon />
    </Button>
  </Box>
);

export interface NodePosition {
  x: number;
  y: number;
}

export const resetGraphNodePositions = (
  graph: any,
  originalPositions: Record<string, NodePosition>,
) => {
  if (!graph) return;
  graph.nodes().forEach((node: string) => {
    const position = originalPositions[node];
    if (position) {
      graph.setNodeAttribute(node, "x", position.x);
      graph.setNodeAttribute(node, "y", position.y);
    }
  });
};
