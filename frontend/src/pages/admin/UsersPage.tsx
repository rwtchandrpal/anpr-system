import { Plus } from "lucide-react";
import {
  Alert,
  Button,
  Card,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
} from "@mui/material";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { ApiError, get, patch, post, type Role, type User } from "../../api";
import { useMe } from "../../auth";
import { formatDateTime } from "../../text";
import PageHeader from "../../components/PageHeader";

function CreateUserDialog({ onClose }: { onClose: () => void }) {
  const client = useQueryClient();
  const [form, setForm] = useState({
    username: "",
    display_name: "",
    password: "",
    role: "guard" as Role,
  });
  const create = useMutation({
    mutationFn: () => post<User>("/users", { ...form, display_name: form.display_name || null }),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ["users"] });
      onClose();
    },
  });
  const error = create.error instanceof ApiError ? create.error : null;
  const submit = (e: FormEvent) => {
    e.preventDefault();
    create.mutate();
  };

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="xs">
      <form onSubmit={submit}>
        <DialogTitle>Add user</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {error && Object.keys(error.fields).length === 0 && (
              <Alert severity="error">{error.message}</Alert>
            )}
            <TextField
              label="Username"
              value={form.username}
              onChange={(e) => setForm({ ...form, username: e.target.value.toLowerCase() })}
              error={Boolean(error?.fields.username)}
              helperText={error?.fields.username ?? "3-32 lowercase letters, digits, _ . -"}
              required
            />
            <TextField
              label="Full name"
              value={form.display_name}
              onChange={(e) => setForm({ ...form, display_name: e.target.value })}
            />
            <TextField
              label="Password"
              type="password"
              autoComplete="new-password"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              error={Boolean(error?.fields.password)}
              helperText={error?.fields.password ?? "At least 8 characters"}
              required
            />
            <TextField
              select
              label="Role"
              value={form.role}
              onChange={(e) => setForm({ ...form, role: e.target.value as Role })}
            >
              <MenuItem value="guard">Guard</MenuItem>
              <MenuItem value="admin">Admin</MenuItem>
            </TextField>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={onClose}>Cancel</Button>
          <Button type="submit" variant="contained" disabled={create.isPending}>
            Add
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
}

function ResetPasswordDialog({ user, onClose }: { user: User; onClose: () => void }) {
  const [password, setPassword] = useState("");
  const reset = useMutation({
    mutationFn: () => patch<User>(`/users/${user.id}`, { password }),
    onSuccess: onClose,
  });
  const error =
    reset.error instanceof ApiError ? (reset.error.fields.password ?? reset.error.message) : null;
  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="xs">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          reset.mutate();
        }}
      >
        <DialogTitle>Reset password for {user.username}</DialogTitle>
        <DialogContent>
          <TextField
            label="New password"
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={Boolean(error)}
            helperText={error ?? "At least 8 characters. The user is logged out everywhere."}
            fullWidth
            required
            sx={{ mt: 1 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={onClose}>Cancel</Button>
          <Button type="submit" variant="contained" disabled={reset.isPending}>
            Reset
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
}

export default function UsersPage() {
  const client = useQueryClient();
  const me = useMe();
  const users = useQuery({ queryKey: ["users"], queryFn: () => get<User[]>("/users") });
  const [creating, setCreating] = useState(false);
  const [resetting, setResetting] = useState<User | null>(null);
  const toggle = useMutation({
    mutationFn: (user: User) => patch<User>(`/users/${user.id}`, { is_active: !user.is_active }),
    onSuccess: () => void client.invalidateQueries({ queryKey: ["users"] }),
  });

  return (
    <Stack spacing={2} sx={{ maxWidth: 1000 }}>
      <PageHeader
        title="Users"
        subtitle="Guard and admin accounts. Turn off an account instead of sharing passwords."
        actions={
          <Button variant="contained" startIcon={<Plus size={18} aria-hidden />} onClick={() => setCreating(true)}>
            Add user
          </Button>
        }
      />
      {toggle.error instanceof ApiError && <Alert severity="error">{toggle.error.message}</Alert>}
      <Card>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Username</TableCell>
              <TableCell>Name</TableCell>
              <TableCell>Role</TableCell>
              <TableCell>Status</TableCell>
              <TableCell>Last login</TableCell>
              <TableCell />
            </TableRow>
          </TableHead>
          <TableBody>
            {users.data?.map((u) => (
              <TableRow key={u.id}>
                <TableCell>{u.username}</TableCell>
                <TableCell>{u.display_name}</TableCell>
                <TableCell>{u.role}</TableCell>
                <TableCell>
                  <Chip
                    size="small"
                    label={u.is_active ? "Active" : "Deactivated"}
                    color={u.is_active ? "success" : "default"}
                  />
                </TableCell>
                <TableCell>{u.last_login_at ? formatDateTime(u.last_login_at) : "Never"}</TableCell>
                <TableCell align="right">
                  <Button size="small" onClick={() => setResetting(u)}>
                    Reset password
                  </Button>
                  {u.id !== me.data?.id && (
                    <Button
                      size="small"
                      color={u.is_active ? "error" : "primary"}
                      onClick={() => toggle.mutate(u)}
                    >
                      {u.is_active ? "Deactivate" : "Activate"}
                    </Button>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
      {creating && <CreateUserDialog onClose={() => setCreating(false)} />}
      {resetting && <ResetPasswordDialog user={resetting} onClose={() => setResetting(null)} />}
    </Stack>
  );
}
