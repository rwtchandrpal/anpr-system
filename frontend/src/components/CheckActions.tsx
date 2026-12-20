import { Alert, Button, Chip, Divider, Stack, TextField, Typography } from "@mui/material";
import { useMutation, useQuery } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { ApiError, get, patch, post, type Entry, type Purpose } from "../api";

interface Props {
  entry: Entry;
  onChange: (entry: Entry) => void;
}

/** Guard actions on a Check: fix the plate, pick a visitor purpose, Allowed / Turned away. */
export default function CheckActions({ entry, onChange }: Props) {
  const purposes = useQuery({ queryKey: ["purposes"], queryFn: () => get<Purpose[]>("/purposes") });
  const [plate, setPlate] = useState("");
  const [purposeId, setPurposeId] = useState<number | null>(entry.purpose_id);
  const [note, setNote] = useState("");

  const correct = useMutation({
    mutationFn: (value: string) => patch<Entry>(`/entries/${entry.id}/plate`, { plate: value }),
    onSuccess: (updated) => {
      setPlate("");
      onChange(updated);
    },
  });
  const resolve = useMutation({
    mutationFn: (outcome: "allowed" | "turned_away") =>
      post<Entry>(`/entries/${entry.id}/resolve`, {
        outcome,
        purpose_id: purposeId,
        purpose_note: note || null,
      }),
    onSuccess: onChange,
  });

  function submitPlate(event: FormEvent) {
    event.preventDefault();
    if (plate.trim()) correct.mutate(plate);
  }

  const resolveError = resolve.error instanceof ApiError ? resolve.error.message : null;
  const plateError =
    correct.error instanceof ApiError ? (correct.error.fields.plate ?? correct.error.message) : null;
  const needsPurpose = entry.entry_type !== "registered";

  return (
    <Stack spacing={2} sx={{ mt: 2 }}>
      <Divider />
      <Stack component="form" direction="row" spacing={1} onSubmit={submitPlate}>
        <TextField
          label="Correct plate (if misread)"
          value={plate}
          onChange={(e) => setPlate(e.target.value.toUpperCase())}
          error={Boolean(plateError)}
          helperText={plateError ?? "Type the number as shown on the vehicle"}
          slotProps={{ htmlInput: { maxLength: 20, style: { fontSize: 24 } } }}
          sx={{ flex: 1 }}
        />
        <Button type="submit" variant="outlined" size="large" disabled={!plate.trim()}>
          Re-check
        </Button>
      </Stack>

      {needsPurpose && (
        <>
          <Typography sx={{ fontSize: 20, fontWeight: 600 }}>Visitor purpose</Typography>
          <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1 }} role="radiogroup">
            {purposes.data?.map((p) => (
              <Chip
                key={p.id}
                label={p.label}
                role="radio"
                aria-checked={purposeId === p.id}
                color={purposeId === p.id ? "primary" : "default"}
                variant={purposeId === p.id ? "filled" : "outlined"}
                onClick={() => setPurposeId(purposeId === p.id ? null : p.id)}
                sx={{ fontSize: 20, height: 48, px: 1 }}
              />
            ))}
          </Stack>
          <TextField
            label="Note (optional)"
            value={note}
            onChange={(e) => setNote(e.target.value)}
            slotProps={{ htmlInput: { maxLength: 200 } }}
          />
        </>
      )}

      {resolveError && <Alert severity="error">{resolveError}</Alert>}
      <Stack direction="row" spacing={2}>
        <Button
          variant="contained"
          color="success"
          size="large"
          sx={{ flex: 1, fontSize: 22, py: 1.5 }}
          disabled={resolve.isPending || (needsPurpose && purposeId === null)}
          onClick={() => resolve.mutate("allowed")}
        >
          Allowed
        </Button>
        <Button
          variant="contained"
          color="error"
          size="large"
          sx={{ flex: 1, fontSize: 22, py: 1.5 }}
          disabled={resolve.isPending}
          onClick={() => resolve.mutate("turned_away")}
        >
          Turned away
        </Button>
      </Stack>
    </Stack>
  );
}
