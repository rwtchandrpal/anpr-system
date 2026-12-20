import DirectionsCarFilledIcon from "@mui/icons-material/DirectionsCarFilled";
import { Box, Typography } from "@mui/material";

/** App logo: icon tile plus name. `light` is for dark backgrounds; `compact` shows the icon only. */
export default function BrandMark({ light = false, compact = false }: { light?: boolean; compact?: boolean }) {
  return (
    <Box sx={{ display: "flex", alignItems: "center", gap: 1.25 }}>
      <Box
        aria-hidden
        sx={{
          width: 36,
          height: 36,
          borderRadius: 2,
          display: "grid",
          placeItems: "center",
          color: "#fff",
          background: "linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%)",
          boxShadow: "0 4px 12px rgba(29, 78, 216, 0.35)",
        }}
      >
        <DirectionsCarFilledIcon sx={{ fontSize: 20 }} />
      </Box>
      <Box sx={{ lineHeight: 1.1, display: compact ? "none" : "block", whiteSpace: "nowrap" }}>
        <Typography
          component="div"
          sx={{ fontWeight: 800, fontSize: 16, color: light ? "#fff" : "text.primary" }}
        >
          Gate Entry
        </Typography>
        <Typography
          component="div"
          sx={{ fontSize: 11, fontWeight: 500, color: light ? "#94a3b8" : "text.secondary" }}
        >
          Vehicle Entry System
        </Typography>
      </Box>
    </Box>
  );
}
