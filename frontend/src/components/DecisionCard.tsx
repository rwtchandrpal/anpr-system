import { Box, Card, CardContent, Typography } from "@mui/material";
import { CircleCheck, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";
import { cropUrl, type Entry } from "../api";
import { OUTCOMES, formatTime, reasonText } from "../text";
import { PLATE_FONT } from "../theme";

/** The big Allow / Check card. Colour, icon and words all say the same thing. */
export default function DecisionCard({ entry, children }: { entry: Entry; children?: ReactNode }) {
  const allow = entry.decision === "allow";
  const color = allow ? "success" : "warning";
  const Icon = allow ? CircleCheck : TriangleAlert;
  const vehicle = entry.vehicle;

  return (
    <Card
      sx={{ borderWidth: 2, borderColor: `${color}.main`, overflow: "hidden" }}
      role="status"
      aria-live="assertive"
      aria-label={`${allow ? "Allow" : "Check"}: ${reasonText(entry.decision_reason)}`}
    >
      <Box
        sx={{
          bgcolor: `${color}.main`,
          color: `${color}.contrastText`,
          display: "flex",
          alignItems: "center",
          gap: 2.5,
          px: { xs: 2.5, md: 4 },
          py: { xs: 2, md: 2.5 },
        }}
      >
        <Box
          sx={{
            width: { xs: 64, md: 84 },
            height: { xs: 64, md: 84 },
            borderRadius: "50%",
            bgcolor: "rgba(255,255,255,0.16)",
            border: "2px solid rgba(255,255,255,0.5)",
            display: "grid",
            placeItems: "center",
            flexShrink: 0,
          }}
        >
          <Icon aria-hidden strokeWidth={2.4} size="58%" />
        </Box>
        <Box sx={{ minWidth: 0 }}>
          <Typography sx={{ fontSize: { xs: 44, md: 64 }, fontWeight: 800, lineHeight: 1, letterSpacing: 2 }}>
            {allow ? "ALLOW" : "CHECK"}
          </Typography>
          <Typography sx={{ fontSize: { xs: 18, md: 22 }, fontWeight: 600, mt: 0.5 }}>
            {reasonText(entry.decision_reason)}
          </Typography>
        </Box>
        <Box sx={{ flexGrow: 1 }} />
        <Box sx={{ textAlign: "right", display: { xs: "none", sm: "block" } }}>
          <Typography sx={{ fontSize: 12, fontWeight: 700, textTransform: "uppercase", letterSpacing: 1 }}>
            Captured
          </Typography>
          <Typography sx={{ fontSize: 26, fontWeight: 700, fontFamily: PLATE_FONT }}>
            {formatTime(entry.captured_at)}
          </Typography>
        </Box>
      </Box>
      {/* The card body is a size container: the plate font follows the card's width. */}
      <CardContent sx={{ p: { xs: 2.5, md: 4 }, containerType: "inline-size" }}>
        {/* The photo moves below the plate when both do not fit side by side. */}
        <Box sx={{ display: "flex", flexWrap: "wrap", gap: 4, alignItems: "center" }}>
          <Box sx={{ flex: "1 1 340px", minWidth: 0 }}>
            <Typography variant="overline" color="text.secondary" component="div">
              Number plate
            </Typography>
            <Box
              sx={{
                display: "inline-flex",
                alignItems: "stretch",
                border: "3px solid #0f172a",
                borderRadius: 1,
                bgcolor: "#fff",
                overflow: "hidden",
                maxWidth: "100%",
                mt: 0.5,
              }}
            >
              <Box
                aria-hidden
                sx={{
                  bgcolor: "#1d4ed8",
                  color: "#fff",
                  fontWeight: 800,
                  fontSize: 14,
                  px: 1,
                  display: "flex",
                  alignItems: "flex-end",
                  pb: 1,
                }}
              >
                IND
              </Box>
              <Typography
                sx={{
                  fontFamily: PLATE_FONT,
                  // A real plate is black on white, whatever the app theme.
                  color: "#0b0f16",
                  // Sized to the card so a full plate always fits on one line.
                  fontSize: "clamp(28px, 6.5cqi, 56px)",
                  fontWeight: 700,
                  letterSpacing: "0.08em",
                  px: { xs: 1.25, md: 2.5 },
                  py: 0.25,
                  whiteSpace: "nowrap",
                }}
              >
                {entry.plate || "— — —"}
              </Typography>
            </Box>
            {vehicle && (
              <Box sx={{ mt: 2.5 }}>
                <Typography sx={{ fontSize: 24, fontWeight: 700 }}>{vehicle.owner_name}</Typography>
                <Typography sx={{ fontSize: 20, textTransform: "capitalize" }} color="text.secondary">
                  {vehicle.category}
                  {vehicle.department ? ` · ${vehicle.department}` : ""}
                </Typography>
                {vehicle.block_reason && (
                  <Typography sx={{ fontSize: 20, color: "error.main", fontWeight: 600, mt: 0.5 }}>
                    Reason: {vehicle.block_reason}
                  </Typography>
                )}
              </Box>
            )}
            {entry.suggested_vehicle && (
              <Typography sx={{ fontSize: 22, mt: 2 }}>
                Did you mean <b style={{ fontFamily: PLATE_FONT }}>{entry.suggested_vehicle.plate}</b>?
              </Typography>
            )}
            {entry.decision === "check" && (
              <Typography sx={{ fontSize: 18, mt: 1.5 }} color="text.secondary">
                Status: <b>{OUTCOMES[entry.outcome]}</b>
              </Typography>
            )}
          </Box>
          {entry.has_crop && (
            <Box
              component="img"
              src={cropUrl(entry)}
              alt={`Plate photo, read as ${entry.plate ?? "unreadable"}`}
              sx={{
                flex: "0 1 320px",
                minWidth: 0,
                maxWidth: 380,
                objectFit: "contain",
                borderRadius: 1,
                border: 1,
                borderColor: "divider",
                bgcolor: "background.default",
              }}
            />
          )}
        </Box>
        {children}
      </CardContent>
    </Card>
  );
}
