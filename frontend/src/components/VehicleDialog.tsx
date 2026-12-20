import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  Stack,
  TextField,
} from "@mui/material";
import { useMutation } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { ApiError, patch, post, type Category, type Vehicle, type VehicleStatus } from "../api";

interface Props {
  vehicle: Vehicle | null; // null = add new
  onClose: () => void;
  onSaved: () => void;
}

interface Form {
  plate: string;
  owner_name: string;
  category: Category;
  department: string;
  valid_until: string;
  status: VehicleStatus;
  block_reason: string;
  notes: string;
}

const empty: Form = {
  plate: "",
  owner_name: "",
  category: "staff",
  department: "",
  valid_until: "",
  status: "active",
  block_reason: "",
  notes: "",
};

function toForm(vehicle: Vehicle | null): Form {
  if (!vehicle) return empty;
  return {
    plate: vehicle.plate,
    owner_name: vehicle.owner_name,
    category: vehicle.category,
    department: vehicle.department ?? "",
    valid_until: vehicle.valid_until ?? "",
    status: vehicle.status,
    block_reason: vehicle.block_reason ?? "",
    notes: vehicle.notes ?? "",
  };
}

export default function VehicleDialog({ vehicle, onClose, onSaved }: Props) {
  const [form, setForm] = useState<Form>(() => toForm(vehicle));

  const save = useMutation({
    mutationFn: () => {
      const body = {
        ...form,
        department: form.department || null,
        valid_until: form.valid_until || null,
        block_reason: form.block_reason || null,
        notes: form.notes || null,
      };
      return vehicle ? patch(`/vehicles/${vehicle.id}`, body) : post("/vehicles", body);
    },
    onSuccess: onSaved,
  });

  const error = save.error instanceof ApiError ? save.error : null;
  const fieldError = (name: keyof Form) => error?.fields[name];
  const set = (name: keyof Form) => (e: { target: { value: string } }) =>
    setForm({ ...form, [name]: e.target.value });

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate();
  }

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="sm">
      <form onSubmit={submit}>
        <DialogTitle>{vehicle ? `Edit ${vehicle.plate}` : "Add vehicle"}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {error && Object.keys(error.fields).length === 0 && (
              <Alert severity="error">{error.message}</Alert>
            )}
            <TextField
              label="Plate number"
              value={form.plate}
              onChange={(e) => setForm({ ...form, plate: e.target.value.toUpperCase() })}
              error={Boolean(fieldError("plate"))}
              helperText={fieldError("plate") ?? "For example MH12AB1234 or 22BH1234AA"}
              required
            />
            <TextField
              label="Owner name"
              value={form.owner_name}
              onChange={set("owner_name")}
              error={Boolean(fieldError("owner_name"))}
              helperText={fieldError("owner_name")}
              required
            />
            <Stack direction="row" spacing={2}>
              <TextField
                select
                label="Category"
                value={form.category}
                onChange={set("category")}
                sx={{ flex: 1 }}
              >
                <MenuItem value="staff">Staff</MenuItem>
                <MenuItem value="student">Student</MenuItem>
                <MenuItem value="other">Other</MenuItem>
              </TextField>
              <TextField
                label="Department"
                value={form.department}
                onChange={set("department")}
                sx={{ flex: 1 }}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                label="Valid until"
                type="date"
                value={form.valid_until}
                onChange={set("valid_until")}
                error={Boolean(fieldError("valid_until"))}
                helperText={fieldError("valid_until") ?? "Leave empty for no expiry"}
                slotProps={{ inputLabel: { shrink: true } }}
                sx={{ flex: 1 }}
              />
              <TextField
                select
                label="Status"
                value={form.status}
                onChange={set("status")}
                sx={{ flex: 1 }}
              >
                <MenuItem value="active">Active</MenuItem>
                <MenuItem value="inactive">Inactive</MenuItem>
                <MenuItem value="blocked">Blocked</MenuItem>
              </TextField>
            </Stack>
            {form.status === "blocked" && (
              <TextField
                label="Reason for blocking"
                value={form.block_reason}
                onChange={set("block_reason")}
                error={Boolean(fieldError("block_reason"))}
                helperText={fieldError("block_reason") ?? "Shown to the guard"}
                required
              />
            )}
            <TextField
              label="Notes"
              value={form.notes}
              onChange={set("notes")}
              multiline
              minRows={2}
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={onClose}>Cancel</Button>
          <Button type="submit" variant="contained" disabled={save.isPending}>
            Save
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
}
