import KeyboardIcon from "@mui/icons-material/Keyboard";
import PhotoCameraIcon from "@mui/icons-material/PhotoCamera";
import VideocamOffIcon from "@mui/icons-material/VideocamOff";
import VolumeUpIcon from "@mui/icons-material/VolumeUp";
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
  TextField,
  Typography,
} from "@mui/material";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type ChangeEvent, type FormEvent, useEffect, useReducer, useRef, useState } from "react";
import { enableSound, playCheckAlert, soundBlocked } from "../alert";
import { ApiError, get, post, type CameraStatus, type Entry, type Health, type Page } from "../api";
import CheckActions from "../components/CheckActions";
import DecisionCard from "../components/DecisionCard";
import { useLiveEvents } from "../live";
import { OUTCOMES, formatTime } from "../text";
import { PLATE_FONT } from "../theme";

/** A Check the guard has not handled yet. */
const needsGuard = (e: Entry | null): e is Entry =>
  !!e && e.decision === "check" && e.outcome === "pending";
/** Same test as a plain boolean (a type guard would narrow a handled Entry to never). */
const waiting = (e: Entry): boolean => needsGuard(e);

/**
 * Outcomes only move one way (waiting → handled), so a "waiting" copy of an entry is never
 * newer than a handled one. This stops a slow list refetch from bringing a Check back.
 */
const fresher = (old: Entry, incoming: Entry) =>
  !needsGuard(old) && needsGuard(incoming) ? old : incoming;

interface Screen {
  current: Entry | null;
  /** Checks that arrived while the guard was handling another one (oldest first). */
  queue: Entry[];
  /** An Allow that arrived while the guard was busy with a Check. */
  passed: Entry | null;
}

type Action =
  | { type: "arrive"; entry: Entry }
  | { type: "update"; entry: Entry }
  | { type: "select"; entry: Entry }
  | { type: "next" };

function screen(state: Screen, action: Action): Screen {
  const { current, queue } = state;
  switch (action.type) {
    case "arrive": {
      const entry = action.entry;
      if (current?.id === entry.id) return { ...state, current: fresher(current, entry) };
      if (needsGuard(current)) {
        // Never replace a Check the guard is handling: queue new Checks, note Allows.
        if (needsGuard(entry)) {
          return queue.some((q) => q.id === entry.id)
            ? state
            : { ...state, queue: [...queue, entry] };
        }
        return { ...state, passed: entry };
      }
      return { current: entry, queue, passed: null };
    }
    case "update": {
      const entry = action.entry;
      return {
        current: current?.id === entry.id ? fresher(current, entry) : current,
        queue: queue.map((q) => (q.id === entry.id ? fresher(q, entry) : q)).filter(needsGuard),
        passed: state.passed?.id === entry.id ? fresher(state.passed, entry) : state.passed,
      };
    }
    case "select": {
      const keep = needsGuard(current) && current.id !== action.entry.id ? [current] : [];
      return {
        current: action.entry,
        queue: [...keep, ...queue.filter((q) => q.id !== action.entry.id)],
        passed: null,
      };
    }
    case "next":
      return queue.length
        ? { current: queue[0], queue: queue.slice(1), passed: null }
        : state;
  }
}

export default function GuardPage() {
  const client = useQueryClient();
  const fileInput = useRef<HTMLInputElement>(null);
  const [{ current, queue, passed }, dispatch] = useReducer(screen, {
    current: null,
    queue: [],
    passed: null,
  });
  const alerted = useRef(new Set<number>());
  /** Entries seen handled; a stale "waiting" copy of these is ignored. */
  const handled = useRef(new Set<number>());
  const [soundOn, setSoundOn] = useState(() => !soundBlocked());
  const [typedPlate, setTypedPlate] = useState("");

  function arrive(entry: Entry) {
    if (waiting(entry) && handled.current.has(entry.id)) return;
    if (!waiting(entry)) handled.current.add(entry.id);
    if (waiting(entry) && !alerted.current.has(entry.id)) {
      alerted.current.add(entry.id); // sound once per new Check
      playCheckAlert();
    }
    dispatch({ type: "arrive", entry });
  }

  function update(entry: Entry) {
    if (!waiting(entry)) handled.current.add(entry.id);
    dispatch({ type: "update", entry });
  }

  const live = useLiveEvents({
    onEntry: (entry, kind) => (kind === "created" ? arrive(entry) : update(entry)),
  });

  const health = useQuery({
    queryKey: ["health"],
    queryFn: () => get<Health>("/health"),
    refetchInterval: 30_000,
  });
  const cameras = useQuery({
    queryKey: ["cameras"],
    queryFn: () => get<CameraStatus[]>("/cameras"),
    refetchInterval: 30_000,
  });
  const { setCameras } = live;
  useEffect(() => {
    if (cameras.data) setCameras(cameras.data);
  }, [cameras.data]);
  const today = useQuery({
    queryKey: ["entries", "today"],
    queryFn: () => get<Page<Entry>>("/entries?limit=30"),
    refetchInterval: 60_000, // live events do the work; this is only a fallback
  });

  // Catch up from the list: Checks still waiting (after a reload, or sent while the live
  // stream was down) go on screen or into the queue, oldest first. Alert only for new ones
  // seen after the first load.
  const firstLoad = useRef(true);
  useEffect(() => {
    if (!today.data) return;
    for (const entry of today.data.items) if (!waiting(entry)) update(entry);
    const pending = today.data.items.filter(waiting).reverse();
    for (const entry of pending) {
      if (firstLoad.current) alerted.current.add(entry.id);
      arrive(entry);
    }
    firstLoad.current = false;
  }, [today.data]);

  // When the current Check is handled, move on to the next waiting one.
  useEffect(() => {
    if (needsGuard(current) || queue.length === 0) return;
    const timer = window.setTimeout(() => dispatch({ type: "next" }), 1500);
    return () => window.clearTimeout(timer);
  }, [current, queue.length]);

  const recognise = useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append("photo", file);
      return post<Entry>("/recognitions", form);
    },
    onSuccess: (entry) => {
      arrive(entry);
      void client.invalidateQueries({ queryKey: ["entries"] });
    },
  });

  const manual = useMutation({
    mutationFn: (plate: string) => post<Entry>("/entries/manual", { plate }),
    onSuccess: (entry) => {
      setTypedPlate("");
      arrive(entry);
      void client.invalidateQueries({ queryKey: ["entries"] });
    },
  });

  function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) recognise.mutate(file);
  }

  function onManual(event: FormEvent) {
    event.preventDefault();
    if (typedPlate.trim()) manual.mutate(typedPlate);
  }

  function onEntryChange(entry: Entry) {
    update(entry);
    void client.invalidateQueries({ queryKey: ["entries"] });
  }

  const modelsDown = health.data && !health.data.models.loaded;
  const offline = [...live.cameras.values()].filter((c) => !c.online);
  const stale = live.state === "stale";
  const uploadError = recognise.error instanceof ApiError ? recognise.error.message : null;
  const manualError =
    manual.error instanceof ApiError
      ? (manual.error.fields.plate ?? manual.error.message)
      : null;
  const big = { fontSize: 20 };

  return (
    <Stack spacing={2} sx={{ maxWidth: 1200, mx: "auto" }}>
      {offline.map((camera) => (
        <Alert key={camera.camera_id} severity="error" icon={<VideocamOffIcon />} sx={big}>
          Camera "{camera.name}" is offline. Check every vehicle manually.
        </Alert>
      ))}
      {modelsDown && (
        <Alert severity="error" sx={big}>
          Plate recognition is not available. Check every vehicle manually.
        </Alert>
      )}
      {stale && (
        <Alert severity="warning" sx={big}>
          Live updates stopped. Reconnecting… The screen may be out of date.
        </Alert>
      )}
      {(today.isError || health.isError) && !stale && (
        <Alert severity="error" sx={big}>
          Cannot reach the server. The screen may be out of date.
        </Alert>
      )}
      {!soundOn && (
        <Alert
          severity="info"
          sx={big}
          action={
            <Button
              color="inherit"
              size="large"
              startIcon={<VolumeUpIcon />}
              onClick={() => void enableSound().then(setSoundOn)}
            >
              Turn on sound
            </Button>
          }
        >
          Sound is off. Turn it on to hear an alert for every Check.
        </Alert>
      )}

      <Stack direction={{ xs: "column", md: "row" }} spacing={2} sx={{ alignItems: "center" }}>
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
        <Box component="form" onSubmit={onManual} sx={{ display: "flex", gap: 1, flex: 1 }}>
          <TextField
            label="Type plate (camera missed it)"
            value={typedPlate}
            onChange={(e) => setTypedPlate(e.target.value.toUpperCase())}
            error={!!manualError}
            helperText={manualError ?? " "}
            slotProps={{ htmlInput: { maxLength: 20, style: { fontFamily: PLATE_FONT, fontSize: 22 } } }}
            sx={{ flex: 1 }}
          />
          <Button
            type="submit"
            variant="outlined"
            size="large"
            startIcon={<KeyboardIcon />}
            disabled={manual.isPending || !typedPlate.trim()}
            sx={{ alignSelf: "flex-start", py: 1.8 }}
          >
            Save
          </Button>
        </Box>
      </Stack>
      {uploadError && (
        <Alert severity="error" sx={big}>
          {uploadError}
        </Alert>
      )}

      {queue.length > 0 && (
        <Alert
          severity="warning"
          sx={big}
          action={
            !needsGuard(current) && (
              <Button color="inherit" size="large" onClick={() => dispatch({ type: "next" })}>
                Show next
              </Button>
            )
          }
        >
          {queue.length === 1 ? "1 more vehicle" : `${queue.length} more vehicles`} waiting
          for a check.
        </Alert>
      )}
      {passed && (
        <Alert severity="success" sx={big}>
          Also passed: <b style={{ fontFamily: PLATE_FONT }}>{passed.plate ?? "—"}</b>{" "}
          {passed.decision === "allow" ? "ALLOW" : "CHECK"} at {formatTime(passed.captured_at)}
        </Alert>
      )}

      {current ? (
        <Box
          sx={{
            opacity: stale ? 0.6 : 1,
            borderRadius: 1,
            "@keyframes checkFlash": {
              "0%, 100%": { boxShadow: "0 0 0 0 rgba(237,108,2,0)" },
              "50%": { boxShadow: "0 0 0 12px rgba(237,108,2,0.6)" },
            },
            animation: needsGuard(current) ? "checkFlash 1s ease-in-out 4" : "none",
            "@media (prefers-reduced-motion: reduce)": { animation: "none" },
          }}
        >
          <DecisionCard entry={current}>
            {needsGuard(current) && (
              <CheckActions key={current.id} entry={current} onChange={onEntryChange} />
            )}
          </DecisionCard>
        </Box>
      ) : (
        <Card>
          <CardContent>
            <Typography sx={{ fontSize: 22 }} color="text.secondary">
              {live.cameras.size > 0
                ? "Waiting for the next vehicle…"
                : "Take or upload a photo of the vehicle to check its plate."}
            </Typography>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardContent>
          <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
            <Typography variant="h6" component="h2">
              Today
            </Typography>
            <Chip
              size="small"
              variant="outlined"
              color={live.state === "live" ? "success" : "warning"}
              label={live.state === "live" ? "Live" : live.state === "stale" ? "Not live" : "Connecting"}
            />
          </Stack>
          {today.data?.items.length === 0 && (
            <Typography color="text.secondary">No entries yet today.</Typography>
          )}
          <List dense>
            {today.data?.items.map((entry) => (
              <ListItemButton
                key={entry.id}
                selected={current?.id === entry.id}
                onClick={() => dispatch({ type: "select", entry })}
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
