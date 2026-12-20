import { alpha, Box, Typography } from "@mui/material";
import { ScanLine } from "lucide-react";
import { TOKENS } from "../theme";

/** App logo: icon tile plus name. `compact` shows the icon only. */
export default function BrandMark({ compact = false }: { compact?: boolean }) {
  return (
    <Box sx={{ display: "flex", alignItems: "center", gap: 1.25 }}>
      <Box
        aria-hidden
        sx={{
          width: 34,
          height: 34,
          flexShrink: 0,
          borderRadius: 2,
          display: "grid",
          placeItems: "center",
          color: TOKENS.accent,
          bgcolor: alpha(TOKENS.accent, 0.12),
          border: `1px solid ${alpha(TOKENS.accent, 0.35)}`,
        }}
      >
        <ScanLine size={19} strokeWidth={2.2} />
      </Box>
      <Box sx={{ lineHeight: 1.15, display: compact ? "none" : "block", whiteSpace: "nowrap" }}>
        <Typography component="div" sx={{ fontWeight: 700, fontSize: 15, color: "text.primary" }}>
          Gate Entry
        </Typography>
        <Typography
          component="div"
          sx={{ fontSize: 11, fontWeight: 500, color: "text.secondary", letterSpacing: 0.2 }}
        >
          Vehicle Entry System
        </Typography>
      </Box>
    </Box>
  );
}
