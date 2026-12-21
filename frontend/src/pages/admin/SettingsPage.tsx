import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Stack,
  Switch,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from "@mui/material";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useState } from "react";
import { ApiError, get, patch, post, type PurposeAdmin, type Settings } from "../../api";
import PageHeader from "../../components/PageHeader";

const FIELDS: { key: keyof Settings; label: string; help: string; step: number }[] = [
  {
    key: "confidence_threshold",
    label: "Confidence threshold",
    help: "0.50 to 0.99. Reads below this always give Check. Higher is safer.",
    step: 0.01,
  },
  {
    key: "duplicate_window_seconds",
    label: "Duplicate window (seconds)",
    help: "The same plate seen again within this time is not a new entry (0 to 3600).",
    step: 1,
  },
  {
    key: "unresolved_after_minutes",
    label: "Mark Check as not handled after (minutes)",
    help: "1 to 1440.",
    step: 1,
  },
  {
    key: "image_retention_days",
    label: "Keep images for (days)",
    help: "Older plate images are deleted; entry text is kept (0 to 365).",
    step: 1,
  },
];

function SettingsForm() {
  const client = useQueryClient();
  const settings = useQuery({ queryKey: ["settings"], queryFn: () => get<Settings>("/settings") });
  const [values, setValues] = useState<Record<string, string>>({});
  useEffect(() => {
    if (settings.data) {
      setValues(Object.fromEntries(Object.entries(settings.data).map(([k, v]) => [k, String(v)])));
    }
  }, [settings.data]);
  const save = useMutation({
    mutationFn: (body: Partial<Settings>) => patch<Settings>("/settings", body),
    onSuccess: (data) => client.setQueryData(["settings"], data),
  });
  const fields = save.error instanceof ApiError ? save.error.fields : {};

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    save.mutate(Object.fromEntries(FIELDS.map((f) => [f.key, Number(values[f.key])])));
  }

  return (
    <Card>
      <CardContent component="form" onSubmit={onSubmit}>
        <Typography variant="h6" component="h2" sx={{ mb: 2 }}>
          Recognition and data
        </Typography>
        <Stack spacing={2}>
          {FIELDS.map((f) => (
            <TextField
              key={f.key}
              label={f.label}
              type="number"
              value={values[f.key] ?? ""}
              onChange={(e) => setValues({ ...values, [f.key]: e.target.value })}
              error={!!fields[f.key]}
              helperText={fields[f.key] ?? f.help}
              slotProps={{ htmlInput: { step: f.step } }}
            />
          ))}
          {save.isSuccess && <Alert severity="success">Saved. Changes apply at once.</Alert>}
          {save.isError && !Object.keys(fields).length && (
            <Alert severity="error">Could not save the settings.</Alert>
          )}
          <Button type="submit" variant="contained" disabled={save.isPending} sx={{ alignSelf: "flex-start" }}>
            Save settings
          </Button>
        </Stack>
      </CardContent>
    </Card>
  );
}

function PurposeRow({ purpose }: { purpose: PurposeAdmin }) {
  const client = useQueryClient();
  const [label, setLabel] = useState(purpose.label);
  const [order, setOrder] = useState(String(purpose.sort_order));
  const update = useMutation({
    mutationFn: (body: Partial<PurposeAdmin>) => patch<PurposeAdmin>(`/purposes/${purpose.id}`, body),
    onSettled: () => {
      void client.invalidateQueries({ queryKey: ["purposes"] });
    },
  });
  const changed = label.trim() !== purpose.label || Number(order) !== purpose.sort_order;
  return (
    <TableRow>
      <TableCell>
        <TextField
          size="small"
          value={label}
          onChange={(e) => setLabel(e.target.value)}
          error={update.isError}
          helperText={update.error instanceof ApiError ? update.error.message : undefined}
          slotProps={{ htmlInput: { "aria-label": `Name of ${purpose.label}`, maxLength: 60 } }}
        />
      </TableCell>
      <TableCell>
        <TextField
          size="small"
          type="number"
          value={order}
          onChange={(e) => setOrder(e.target.value)}
          sx={{ width: 90 }}
          slotProps={{ htmlInput: { "aria-label": `Order of ${purpose.label}`, min: 0 } }}
        />
      </TableCell>
      <TableCell>
        <Switch
          checked={purpose.is_active}
          onChange={(e) => update.mutate({ is_active: e.target.checked })}
          slotProps={{ input: { "aria-label": `Show ${purpose.label} to guards` } }}
        />
        {purpose.is_active ? "Shown" : "Hidden"}
      </TableCell>
      <TableCell>
        <Button
          size="small"
          disabled={!changed || update.isPending}
          onClick={() => update.mutate({ label: label.trim(), sort_order: Number(order) })}
        >
          Save
        </Button>
      </TableCell>
    </TableRow>
  );
}

function Purposes() {
  const client = useQueryClient();
  const purposes = useQuery({
    queryKey: ["purposes", "all"],
    queryFn: () => get<PurposeAdmin[]>("/purposes/all"),
  });
  const [label, setLabel] = useState("");
  const add = useMutation({
    mutationFn: (value: string) =>
      post<PurposeAdmin>("/purposes", { label: value, sort_order: (purposes.data?.length ?? 0) * 10 }),
    onSuccess: () => {
      setLabel("");
      void client.invalidateQueries({ queryKey: ["purposes"] });
    },
  });

  return (
    <Card>
      <CardContent>
        <Typography variant="h6" component="h2">
          Visitor purposes
        </Typography>
        <Typography color="text.secondary" sx={{ mb: 2, fontSize: 14 }}>
          The pick-list guards see. Lower order numbers come first. Hide a purpose instead of
          deleting it, so old entries keep it.
        </Typography>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Order</TableCell>
              <TableCell>Guards see it</TableCell>
              <TableCell />
            </TableRow>
          </TableHead>
          <TableBody>
            {purposes.data?.map((p) => (
              <PurposeRow key={`${p.id}-${p.label}-${p.sort_order}`} purpose={p} />
            ))}
          </TableBody>
        </Table>
        <Box
          component="form"
          sx={{ mt: 2, display: "flex", gap: 1 }}
          onSubmit={(e: React.FormEvent) => {
            e.preventDefault();
            if (label.trim()) add.mutate(label.trim());
          }}
        >
          <TextField
            size="small"
            label="New purpose"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            error={add.isError}
            helperText={add.error instanceof ApiError ? add.error.message : " "}
            slotProps={{ htmlInput: { maxLength: 60 } }}
          />
          <Button type="submit" variant="outlined" disabled={!label.trim() || add.isPending} sx={{ alignSelf: "flex-start" }}>
            Add
          </Button>
        </Box>
      </CardContent>
    </Card>
  );
}

export default function SettingsPage() {
  return (
    <Stack spacing={2}>
      <PageHeader title="Settings" subtitle="Recognition, data keeping and visitor purposes." />
      <Box
        sx={{
          display: "grid",
          gap: 2,
          gridTemplateColumns: { xs: "1fr", lg: "minmax(0, 5fr) minmax(0, 7fr)" },
          alignItems: "start",
        }}
      >
        <SettingsForm />
        <Purposes />
      </Box>
    </Stack>
  );
}
