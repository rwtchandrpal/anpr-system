import CloseIcon from "@mui/icons-material/Close";
import {
  Alert,
  Box,
  Button,
  Chip,
  Divider,
  Drawer,
  IconButton,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableRow,
  TextField,
  Typography,
} from "@mui/material";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { ApiError, cropUrl, get, patch, type Entry, type EntryDetail } from "../api";
import { OUTCOMES, formatDateTime, reasonText } from "../text";
import { PLATE_FONT } from "../theme";

const pct = (n: number | null) => (n === null ? "—" : `${Math.round(n * 100)}%`);

/** Admin entry detail (ADM-05): every stored read, the decision, and the audit trail.
 * Opening the crop is audited by the server. */
export default function EntryDrawer({ id, onClose }: { id: number | null; onClose: () => void }) {
  const client = useQueryClient();
  const [plate, setPlate] = useState("");
  const detail = useQuery({
    queryKey: ["entry", id],
    queryFn: () => get<EntryDetail>(`/entries/${id}`),
    enabled: id !== null,
  });
  const correct = useMutation({
    mutationFn: (value: string) => patch<Entry>(`/entries/${id}/plate`, { plate: value }),
    onSuccess: () => {
      setPlate("");
      void client.invalidateQueries({ queryKey: ["entry", id] });
      void client.invalidateQueries({ queryKey: ["entries"] });
    },
  });
  const e = detail.data;
  const error =
    correct.error instanceof ApiError
      ? (correct.error.fields.plate ?? correct.error.message)
      : null;

  function onCorrect(event: FormEvent) {
    event.preventDefault();
    if (plate.trim()) correct.mutate(plate);
  }

  const rows: [string, React.ReactNode][] = e
    ? [
        ["Time", formatDateTime(e.captured_at)],
        ["Source", e.camera_id ? `${e.source} (camera ${e.camera_id})` : e.source],
        ["Plate used", <b style={{ fontFamily: PLATE_FONT }}>{e.plate ?? "—"}</b>],
        ["Raw OCR", <span style={{ fontFamily: PLATE_FONT }}>{e.plate_raw || "—"}</span>],
        ["Normalised", e.plate_normalized || "—"],
        [
          "Grammar correction",
          e.plate_auto_corrected
            ? `${e.plate_auto_corrected} (${(e.corrections ?? []).join(", ")})`
            : "—",
        ],
        ["Guard/admin correction", e.plate_guard_corrected || "—"],
        ["Format", `${e.plate_format ?? "—"}${e.format_valid ? " (valid)" : " (not valid)"}`],
        ["Confidence", pct(e.confidence)],
        ["Reason", reasonText(e.decision_reason)],
        ["Outcome", OUTCOMES[e.outcome]],
        ["Vehicle", e.vehicle ? `${e.vehicle.plate} · ${e.vehicle.owner_name}` : "—"],
        ["Suggested", e.suggested_vehicle ? e.suggested_vehicle.plate : "—"],
        ["Visit note", e.purpose_note || "—"],
        ["Model", e.model_version || "—"],
      ]
    : [];

  return (
    <Drawer anchor="right" open={id !== null} onClose={onClose}>
      <Box sx={{ width: { xs: "100vw", sm: 520 }, p: 2 }} role="region" aria-label="Entry detail">
        <Stack direction="row" sx={{ alignItems: "center", mb: 1 }}>
          <Typography variant="h6" component="h2" sx={{ flex: 1 }}>
            Entry {id}
          </Typography>
          <IconButton onClick={onClose} aria-label="Close">
            <CloseIcon />
          </IconButton>
        </Stack>
        {detail.isError && <Alert severity="error">Could not load this entry.</Alert>}
        {e && (
          <Stack spacing={2}>
            <Chip
              label={e.decision === "allow" ? "ALLOW" : "CHECK"}
              color={e.decision === "allow" ? "success" : "warning"}
              sx={{ alignSelf: "flex-start", fontWeight: 700 }}
            />
            {e.has_crop ? (
              <Box
                component="img"
                src={cropUrl(e)}
                alt={`Plate crop for entry ${e.id}`}
                sx={{ maxWidth: "100%", border: 1, borderColor: "divider" }}
              />
            ) : (
              <Typography color="text.secondary">No image (none saved, or deleted by retention).</Typography>
            )}
            <Table size="small">
              <TableBody>
                {rows.map(([label, value]) => (
                  <TableRow key={label}>
                    <TableCell component="th" sx={{ width: 170, color: "text.secondary" }}>
                      {label}
                    </TableCell>
                    <TableCell>{value}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>

            <Box component="form" onSubmit={onCorrect} sx={{ display: "flex", gap: 1 }}>
              <TextField
                size="small"
                label="Correct plate"
                value={plate}
                onChange={(ev) => setPlate(ev.target.value.toUpperCase())}
                error={!!error}
                helperText={error ?? "Re-checks the decision; the raw read is kept."}
                sx={{ flex: 1 }}
              />
              <Button type="submit" variant="outlined" disabled={!plate.trim() || correct.isPending}>
                Save
              </Button>
            </Box>

            <Divider />
            <Typography variant="subtitle1" component="h3">
              Audit trail
            </Typography>
            {e.audit?.length ? (
              <Stack spacing={1}>
                {e.audit.map((a) => (
                  <Box key={a.id} sx={{ fontSize: 14 }}>
                    <b>{a.action}</b> by {a.username ?? "system"} · {formatDateTime(a.at)}
                    {a.after && (
                      <Typography
                        component="pre"
                        variant="caption"
                        sx={{ m: 0, whiteSpace: "pre-wrap", color: "text.secondary" }}
                      >
                        {JSON.stringify(a.after)}
                      </Typography>
                    )}
                  </Box>
                ))}
              </Stack>
            ) : (
              <Typography color="text.secondary">No changes recorded.</Typography>
            )}
          </Stack>
        )}
      </Box>
    </Drawer>
  );
}
