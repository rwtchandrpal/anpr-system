import FactCheckOutlinedIcon from "@mui/icons-material/FactCheckOutlined";
import ShieldOutlinedIcon from "@mui/icons-material/ShieldOutlined";
import SpeedOutlinedIcon from "@mui/icons-material/SpeedOutlined";
import { Alert, Box, Button, Stack, TextField, Typography } from "@mui/material";
import { useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { Navigate, useNavigate } from "react-router";
import { ApiError, post, type User } from "../api";
import { homeFor, useMe } from "../auth";
import BrandMark from "../components/BrandMark";

const FEATURES = [
  [SpeedOutlinedIcon, "Plate read and checked in seconds"],
  [FactCheckOutlinedIcon, "Every entry recorded and searchable"],
  [ShieldOutlinedIcon, "Unknown or unsure plates always go to the guard"],
] as const;

export default function LoginPage() {
  const me = useMe();
  const navigate = useNavigate();
  const client = useQueryClient();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (me.data) return <Navigate to={homeFor(me.data.role)} replace />;

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const user = await post<User>("/auth/login", { username, password });
      client.setQueryData(["me"], user);
      navigate(homeFor(user.role), { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Login failed");
      setPassword("");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Box sx={{ minHeight: "100vh", display: "flex", bgcolor: "background.paper" }}>
      <Box
        sx={{
          flex: "0 0 46%",
          display: { xs: "none", md: "flex" },
          flexDirection: "column",
          justifyContent: "space-between",
          p: 6,
          color: "#fff",
          background:
            "radial-gradient(circle at 20% 15%, rgba(59,130,246,0.35), transparent 45%), linear-gradient(160deg, #0f172a 0%, #172554 100%)",
        }}
      >
        <BrandMark light />
        <Box sx={{ maxWidth: 440 }}>
          <Typography sx={{ fontSize: 34, fontWeight: 800, lineHeight: 1.2, letterSpacing: -0.6 }}>
            Faster, safer vehicle checks at the college gate.
          </Typography>
          <Typography sx={{ mt: 2, color: "#cbd5e1", fontSize: 16 }}>
            The camera reads each number plate and checks it against the registered vehicle
            list. The guard sees a clear Allow or Check and makes the final call.
          </Typography>
          <Stack spacing={1.5} sx={{ mt: 4 }}>
            {FEATURES.map(([Icon, text]) => (
              <Stack key={text} direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
                <Icon sx={{ color: "#60a5fa" }} />
                <Typography sx={{ color: "#e2e8f0" }}>{text}</Typography>
              </Stack>
            ))}
          </Stack>
        </Box>
        <Typography sx={{ fontSize: 13, color: "#64748b" }}>
          For authorised college staff only. All actions are logged.
        </Typography>
      </Box>

      <Box sx={{ flex: 1, display: "grid", placeItems: "center", p: 3 }}>
        <Stack component="form" spacing={2.5} onSubmit={submit} sx={{ width: "min(380px, 100%)" }}>
          <Box sx={{ display: { md: "none" }, mb: 2 }}>
            <BrandMark />
          </Box>
          <Box>
            <Typography variant="h4" component="h1">
              Log in
            </Typography>
            <Typography color="text.secondary" sx={{ mt: 0.75 }}>
              Use the account your administrator gave you.
            </Typography>
          </Box>
          {error && <Alert severity="error">{error}</Alert>}
          <TextField
            label="Username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            autoFocus
            required
            fullWidth
          />
          <TextField
            label="Password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
            fullWidth
          />
          <Button type="submit" variant="contained" size="large" disabled={busy} fullWidth>
            {busy ? "Logging in..." : "Log in"}
          </Button>
        </Stack>
      </Box>
    </Box>
  );
}
