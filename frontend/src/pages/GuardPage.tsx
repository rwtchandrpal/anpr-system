import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Divider,
  List,
  ListItemButton,
  ListItemText,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Camera,
  CircleCheck,
  Keyboard,
  ScanLine,
  TriangleAlert,
  Video,
  VideoOff,
  Volume2,
} from "lucide-react";
import { type ChangeEvent, type FormEvent, useEffect, useReducer, useRef, useState } from "react";
import { enableSound, playCheckAlert, soundBlocked } from "../alert";
import { ApiError, get, post, type CameraStatus, type Entry, type Health, type Page } from "../api";
import CheckActions from "../components/CheckActions";
import DecisionCard from "../components/DecisionCard";
import { TopBarItem } from "../components/TopBar";
import { useLiveEvents } from "../live";
import { OUTCOMES, formatTime } from "../text";
import { PLATE_FONT, TOKENS } from "../theme";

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

/**
 * Camera status for the top bar: icon plus a short label (never colour alone); hover, focus or
 * a tap shows the full message. Nothing shows when no camera is set up (photo upload only).
 */
function CameraStatusPill({ cameras }: { cameras: CameraStatus[] }) {
  if (cameras.length === 0) return null;
  const offline = cameras.filter((c) => !c.online);
  const down = offline.length > 0;
  const label = !down
    ? cameras.length === 1
      ? "Camera on"
      : `${cameras.length} cameras on`
    : cameras.length === 1
      ? "Camera offline"
      : `${offline.length} of ${cameras.length} cameras offline`;
  const detail = down
    ? `${offline.map((c) => `Camera "${c.name}"`).join(", ")} ${
        offline.length === 1 ? "is" : "are"
      } offline. Check every vehicle manually.`
    : `${cameras.map((c) => `"${c.name}"`).join(", ")} working.`;
  return (
    <Tooltip title={detail} enterTouchDelay={0} arrow>
      <Chip
        role="status"
        aria-live="polite"
        aria-label={detail}
        tabIndex={0}
        icon={down ? <VideoOff size={17} aria-hidden /> : <Video size={17} aria-hidden />}
        label={label}
        color={down ? "error" : "success"}
        variant={down ? "filled" : "outlined"}
        sx={{
          fontWeight: 700,
          "& .MuiChip-icon": { ml: 1, color: "inherit" },
          // Offline is urgent: solid red with white text, not the soft badge tint.
          ...(down && { bgcolor: "error.main", color: "error.contrastText", borderColor: "error.main" }),
        }}
      />
    </Tooltip>
  );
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
  const stale = live.state === "stale";
  const uploadError = recognise.error instanceof ApiError ? recognise.error.message : null;
  const manualError =
    manual.error instanceof ApiError
      ? (manual.error.fields.plate ?? manual.error.message)
      : null;
  const big = { fontSize: 20 };

  return (
    <Stack spacing={2}>
      <TopBarItem>
        <CameraStatusPill cameras={[...live.cameras.values()]} />
      </TopBarItem>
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
              startIcon={<Volume2 size={20} aria-hidden />}
              onClick={() => void enableSound().then(setSoundOn)}
            >
              Turn on sound
            </Button>
          }
        >
          Sound is off. Turn it on to hear an alert for every Check.
        </Alert>
      )}

      <Box
        sx={{
          display: "grid",
          gap: 2,
          gridTemplateColumns: { xs: "1fr", lg: "minmax(0, 1fr) 380px" },
          alignItems: "start",
        }}
      >
        <Stack spacing={2} sx={{ minWidth: 0 }}>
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
                borderRadius: "6px",
                "@keyframes checkFlash": {
                  "0%, 100%": { boxShadow: "0 0 0 0 rgba(180,83,9,0)" },
                  "50%": { boxShadow: "0 0 0 8px rgba(180,83,9,0.35)" },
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
            <Card sx={{ borderStyle: "dashed", borderColor: TOKENS.lineStrong }}>
              <CardContent sx={{ py: 8, textAlign: "center" }}>
                <Box
                  sx={{
                    width: 72,
                    height: 72,
                    mx: "auto",
                    mb: 2,
                    borderRadius: 1,
                    color: TOKENS.accent,
                    bgcolor: TOKENS.accentSoft,
                    display: "grid",
                    placeItems: "center",
                  }}
                >
                  <ScanLine size={34} aria-hidden />
                </Box>
                <Typography sx={{ fontSize: 22, fontWeight: 650 }}>
                  {live.cameras.size > 0 ? "Waiting for the next vehicle" : "Ready to check a vehicle"}
                </Typography>
                <Typography sx={{ fontSize: 18, mt: 1 }} color="text.secondary">
                  {live.cameras.size > 0
                    ? "The result will show here as soon as the camera reads a plate."
                    : "Take or upload a photo of the vehicle to check its plate."}
                </Typography>
              </CardContent>
            </Card>
          )}
        </Stack>

        <Stack spacing={2} sx={{ minWidth: 0 }}>
          <Card>
            <Box
              sx={{ px: 2, py: 1.25, borderBottom: 1, borderColor: "divider", bgcolor: TOKENS.raised }}
            >
              <Typography variant="h6" component="h2">
                Check a vehicle
              </Typography>
            </Box>
            <CardContent>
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
                fullWidth
                startIcon={
                  recognise.isPending ? (
                    <CircularProgress size={22} color="inherit" aria-label="Reading plate" />
                  ) : (
                    <Camera size={22} aria-hidden />
                  )
                }
                onClick={() => fileInput.current?.click()}
                disabled={recognise.isPending}
                sx={{ fontSize: 18, py: 1.25 }}
              >
                {recognise.isPending ? "Reading plate…" : "Take / upload photo"}
              </Button>
              <Divider sx={{ my: 2, color: "text.secondary", fontSize: 12 }}>
                or type the plate
              </Divider>
              <Box component="form" onSubmit={onManual} sx={{ display: "flex", gap: 1 }}>
                <TextField
                  label="Plate number"
                  placeholder="MH12AB1234"
                  value={typedPlate}
                  onChange={(e) => setTypedPlate(e.target.value.toUpperCase())}
                  error={!!manualError}
                  helperText={manualError ?? "Use when the camera missed it."}
                  slotProps={{
                    htmlInput: { maxLength: 20, style: { fontFamily: PLATE_FONT, fontSize: 20 } },
                  }}
                  sx={{ flex: 1 }}
                />
                <Button
                  type="submit"
                  variant="outlined"
                  size="large"
                  startIcon={<Keyboard size={18} aria-hidden />}
                  disabled={manual.isPending || !typedPlate.trim()}
                  sx={{ alignSelf: "flex-start", height: 56 }}
                >
                  Save
                </Button>
              </Box>
            </CardContent>
          </Card>

          <Card>
            <Stack
              direction="row"
              spacing={1}
              sx={{
                alignItems: "center",
                px: 2,
                py: 1.25,
                borderBottom: 1,
                borderColor: "divider",
                bgcolor: TOKENS.raised,
              }}
            >
              <Typography variant="h6" component="h2" sx={{ flex: 1 }}>
                Today
              </Typography>
              <Chip
                size="small"
                icon={
                  <Box
                    component="span"
                    aria-hidden
                    sx={{ width: 8, height: 8, borderRadius: "50%", bgcolor: "currentColor", ml: "8px !important" }}
                  />
                }
                color={live.state === "live" ? "success" : "warning"}
                variant="outlined"
                label={
                  live.state === "live" ? "Live" : live.state === "stale" ? "Not live" : "Connecting"
                }
              />
            </Stack>
            {today.data?.items.length === 0 && (
              <Typography color="text.secondary" sx={{ p: 2 }}>
                No entries yet today.
              </Typography>
            )}
            <List dense sx={{ maxHeight: 520, overflowY: "auto", p: 1 }}>
              {today.data?.items.map((entry) => {
                const ok = entry.decision === "allow";
                return (
                  <ListItemButton
                    key={entry.id}
                    selected={current?.id === entry.id}
                    onClick={() => dispatch({ type: "select", entry })}
                    sx={{ py: 0.5, gap: 1.5 }}
                  >
                    {ok ? (
                      <Box component={CircleCheck} aria-hidden sx={{ color: "success.main", flexShrink: 0, width: 18, height: 18 }} />
                    ) : (
                      <Box component={TriangleAlert} aria-hidden sx={{ color: "warning.main", flexShrink: 0, width: 18, height: 18 }} />
                    )}
                    <ListItemText
                      primary={entry.plate || "—"}
                      secondary={`${formatTime(entry.captured_at)} · ${OUTCOMES[entry.outcome]}`}
                      slotProps={{
                        primary: { sx: { fontFamily: PLATE_FONT, fontSize: 16, fontWeight: 700 } },
                        secondary: { sx: { fontVariantNumeric: "tabular-nums", fontSize: 12.5 } },
                      }}
                    />
                    <Chip
                      size="small"
                      label={ok ? "ALLOW" : "CHECK"}
                      color={ok ? "success" : "warning"}
                    />
                  </ListItemButton>
                );
              })}
            </List>
          </Card>
        </Stack>
      </Box>
    </Stack>
  );
}
