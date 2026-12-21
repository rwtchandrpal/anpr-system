import { Alert, Box, Button, Card, Stack, TextField, Typography } from "@mui/material";
import { useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { Navigate, useNavigate } from "react-router";
import { ApiError, post, type User } from "../api";
import { homeFor, useMe } from "../auth";
import BrandMark from "../components/BrandMark";
import { TOKENS } from "../theme";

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
    <Box
      sx={{
        minHeight: "100vh",
        display: "grid",
        placeItems: "center",
        bgcolor: "background.default",
        p: 2,
      }}
    >
      <Box sx={{ width: "min(400px, 100%)" }}>
        <Card>
          <Box
            sx={{
              px: 3,
              py: 2.5,
              borderBottom: `1px solid ${TOKENS.line}`,
              borderTop: `4px solid ${TOKENS.accent}`,
              borderRadius: "6px 6px 0 0",
            }}
          >
            <BrandMark />
          </Box>
          <Stack component="form" spacing={2} onSubmit={submit} sx={{ p: 3 }}>
            <Box>
              <Typography variant="h5" component="h1">
                Sign in
              </Typography>
              <Typography color="text.secondary" sx={{ mt: 0.5, fontSize: 14 }}>
                Authorised college staff only.
              </Typography>
            </Box>
            {error && <Alert severity="error">{error}</Alert>}
            <TextField
              label="Username"
              size="small"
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
              size="small"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
              fullWidth
            />
            <Button type="submit" variant="contained" disabled={busy} fullWidth sx={{ py: 1 }}>
              {busy ? "Logging in..." : "Log in"}
            </Button>
          </Stack>
        </Card>
        <Typography sx={{ mt: 2, fontSize: 12, color: "text.secondary", textAlign: "center" }}>
          All actions are logged. The system advises; the guard decides.
        </Typography>
      </Box>
    </Box>
  );
}
