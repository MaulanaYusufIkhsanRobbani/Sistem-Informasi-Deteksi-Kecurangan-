import React from "react";
import { Box, Card, CardContent, Grid, Typography } from "@mui/material";

interface StatCardProps {
  title: string;
  value: string | number;
  isLoading?: boolean;
  hasSearched: boolean;
}

const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  isLoading,
  hasSearched,
}) => {
  const renderValue = () => {
    if (!hasSearched) {
      return (
        <Typography variant="h4" color="textSecondary">
          ------
        </Typography>
      );
    }
    if (isLoading) {
      return (
        <Typography variant="h4">--</Typography>
      );
    }
    return (
      <Typography variant="h4">{value}</Typography>
    );
    
  };

  return (
    <Grid item xs={12} sm={6} md={4}>
      <Card>
        <CardContent>
          <Box
            sx={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
            }}
          >
            <Typography color="textSecondary" gutterBottom>
              {title}
            </Typography>
          </Box>
          {renderValue()}
        </CardContent>
      </Card>
    </Grid>
  );
};

export default StatCard;