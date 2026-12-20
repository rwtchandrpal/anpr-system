import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import WarningAmberIcon from "@mui/icons-material/WarningAmber";
import { Box, Card, CardContent, Stack, Typography } from "@mui/material";
import type { ReactNode } from "react";
import { cropUrl, type Entry } from "../api";
import { OUTCOMES, formatTime, reasonText } from "../text";
import { PLATE_FONT } from "../theme";

/** The big Allow / Check card. Colour, icon and words all say the same thing. */
export default function DecisionCard({ entry, children }: { entry: Entry; children?: ReactNode }) {
  const allow = entry.decision === "allow";
  const color = allow ? "success" : "warning";
  const Icon = allow ? CheckCircleIcon : WarningAmberIcon;
  const vehicle = entry.vehicle;

  return (
    <Card
      sx={{ border: 6, borderColor: `${color}.main` }}
      role="status"
      aria-live="assertive"
      aria-label={`${allow ? "Allow" : "Check"}: ${reasonText(entry.decision_reason)}`}
    >
      <Box
        sx={{
          bgcolor: `${color}.main`,
          color: "common.white",
          display: "flex",
          alignItems: "center",
          gap: 2,
          px: 3,
          py: 2,
        }}
      >
        <Icon sx={{ fontSize: 72 }} />
        <Typography sx={{ fontSize: { xs: 48, md: 72 }, fontWeight: 800, lineHeight: 1 }}>
          {allow ? "ALLOW" : "CHECK"}
        </Typography>
        <Box sx={{ flexGrow: 1 }} />
        <Typography sx={{ fontSize: 24 }}>{formatTime(entry.captured_at)}</Typography>
      </Box>
      <CardContent>
        <Stack direction={{ xs: "column", md: "row" }} spacing={3} sx={{ alignItems: "center" }}>
          <Box sx={{ flex: 1, minWidth: 0 }}>
            <Typography
              sx={{
                fontFamily: PLATE_FONT,
                fontSize: { xs: 44, md: 64 },
                fontWeight: 700,
                letterSpacing: 4,
              }}
            >
              {entry.plate || "— — —"}
            </Typography>
            <Typography sx={{ fontSize: 28, fontWeight: 600 }}>
              {reasonText(entry.decision_reason)}
            </Typography>
            {vehicle && (
              <Typography sx={{ fontSize: 22 }} color="text.secondary">
                {vehicle.owner_name} · {vehicle.category}
                {vehicle.department ? ` · ${vehicle.department}` : ""}
                {vehicle.block_reason ? ` · Reason: ${vehicle.block_reason}` : ""}
              </Typography>
            )}
            {entry.suggested_vehicle && (
              <Typography sx={{ fontSize: 22 }}>
                Did you mean <b>{entry.suggested_vehicle.plate}</b>?
              </Typography>
            )}
            {entry.decision === "check" && (
              <Typography sx={{ fontSize: 18, mt: 1 }} color="text.secondary">
                Status: {OUTCOMES[entry.outcome]}
              </Typography>
            )}
          </Box>
          {entry.has_crop && (
            <Box
              component="img"
              src={cropUrl(entry)}
              alt={`Plate photo, read as ${entry.plate ?? "unreadable"}`}
              sx={{ maxWidth: 360, width: "100%", border: 1, borderColor: "grey.400" }}
            />
          )}
        </Stack>
        {children}
      </CardContent>
    </Card>
  );
}
