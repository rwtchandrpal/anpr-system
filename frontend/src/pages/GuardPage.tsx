import PhotoCameraIcon from "@mui/icons-material/PhotoCamera";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  List,
  ListItemButton,
  ListItemText,
  Stack,
  Typography,
} from "@mui/material";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type ChangeEvent, useRef, useState } from "react";
import { ApiError, get, post, type Entry, type Health, type Page } from "../api";
import CheckActions from "../components/CheckActions";
import DecisionCard from "../components/DecisionCard";
import { OUTCOMES, formatTime } from "../text";
import { PLATE_FONT } from "../theme";

export default function GuardPage() {
  const client = useQueryClient();
  const fileInput = useRef<HTMLInputElement>(null);
  const [current, setCurrent] = useState<Entry | null>(null);

  const health = useQuery({
    queryKey: ["health"],
    queryFn: () => get<Health>("/health"),
    refetchInterval: 30_000,
  });
  const today = useQuery({
    queryKey: ["entries", "today"],
    queryFn: () => get<Page<Entry>>("/entries?limit=30"),
    refetchInterval: 15_000,
  });

  const recognise = useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append("photo", file);
      return post<Entry>("/recognitions", form);
    },
    onSuccess: (entry) => {
      setCurrent(entry);
      void client.invalidateQueries({ queryKey: ["entries"] });
    },
  });

  function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) recognise.mutate(file);
  }

  function onEntryChange(entry: Entry) {
    setCurrent(entry);
    void client.invalidateQueries({ queryKey: ["entries"] });
  }

  const modelsDown = health.data && !health.data.models.loaded;
  const uploadError = recognise.error instanceof ApiError ? recognise.error.message : null;

  return (
    <Stack spacing={2} sx={{ maxWidth: 1200, mx: "auto" }}>
      {modelsDown && (
        <Alert severity="error" sx={{ fontSize: 20 }}>
          Plate recognition is not available. Check every vehicle manually.
        </Alert>
      )}
      {(today.isError || health.isError) && (
        <Alert severity="error" sx={{ fontSize: 20 }}>
          Cannot reach the server. The screen may be out of date.
        </Alert>
      )}

      <Stack direction="row" spacing={2} sx={{ alignItems: "center" }}>
        <input
          ref={fileInput}
          type="file"
          accept="image/jpeg,image/png"
          capture="environment"
          hidden
          onChange={onFile}
        />
        <Button
          variant="contained"
          size="large"
          startIcon={<PhotoCameraIcon />}
          onClick={() => fileInput.current?.click()}
          disabled={recognise.isPending}
          sx={{ fontSize: 22, py: 1.5, px: 3 }}
        >
          Take / upload photo
        </Button>
        {recognise.isPending && <CircularProgress aria-label="Reading plate" />}
      </Stack>
      {uploadError && (
        <Alert severity="error" sx={{ fontSize: 20 }}>
          {uploadError}
        </Alert>
      )}

      {current ? (
        <DecisionCard entry={current}>
          {current.decision === "check" && current.outcome === "pending" && (
            <CheckActions key={current.id} entry={current} onChange={onEntryChange} />
          )}
        </DecisionCard>
      ) : (
        <Card>
          <CardContent>
            <Typography sx={{ fontSize: 22 }} color="text.secondary">
              Take or upload a photo of the vehicle to check its plate.
            </Typography>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardContent>
          <Typography variant="h6" component="h2">
            Today
          </Typography>
          {today.data?.items.length === 0 && (
            <Typography color="text.secondary">No entries yet today.</Typography>
          )}
          <List dense>
            {today.data?.items.map((entry) => (
              <ListItemButton
                key={entry.id}
                selected={current?.id === entry.id}
                onClick={() => setCurrent(entry)}
              >
                <ListItemText
                  primary={
                    <Box component="span" sx={{ display: "flex", gap: 2, alignItems: "center" }}>
                      <Box component="span" sx={{ width: 90 }}>
                        {formatTime(entry.captured_at)}
                      </Box>
                      <Box component="span" sx={{ fontFamily: PLATE_FONT, fontSize: 18, width: 150 }}>
                        {entry.plate || "—"}
                      </Box>
                      <Chip
                        size="small"
                        label={entry.decision === "allow" ? "ALLOW" : "CHECK"}
                        color={entry.decision === "allow" ? "success" : "warning"}
                      />
                      <Box component="span">{OUTCOMES[entry.outcome]}</Box>
                    </Box>
                  }
                />
              </ListItemButton>
            ))}
          </List>
        </CardContent>
      </Card>
    </Stack>
  );
}
