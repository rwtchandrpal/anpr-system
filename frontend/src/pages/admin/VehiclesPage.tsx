import { FileUp, Plus } from "lucide-react";
import {
  Button,
  Card,
  Chip,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
} from "@mui/material";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";
import { get, query, type Page, type Vehicle } from "../../api";
import Pager from "../../components/PagedTable";
import VehicleDialog from "../../components/VehicleDialog";
import { PLATE_FONT } from "../../theme";
import PageHeader from "../../components/PageHeader";

const STATUS_COLOR = { active: "success", inactive: "default", blocked: "error" } as const;

export default function VehiclesPage() {
  const client = useQueryClient();
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(25);
  const [editing, setEditing] = useState<Vehicle | "new" | null>(null);

  const vehicles = useQuery({
    queryKey: ["vehicles", q, status, page, rowsPerPage],
    queryFn: () =>
      get<Page<Vehicle>>(
        `/vehicles${query({ q, status, limit: rowsPerPage, offset: page * rowsPerPage })}`,
      ),
    placeholderData: keepPreviousData,
  });

  return (
    <Stack spacing={2}>
      <PageHeader
        title="Registered vehicles"
        subtitle="Only active vehicles on this list can get an Allow at the gate."
        actions={
          <>
            <Button
              variant="outlined"
              component={Link}
              to="/admin/vehicles/import"
              startIcon={<FileUp size={18} aria-hidden />}
            >
              Import CSV / Excel
            </Button>
            <Button variant="contained" startIcon={<Plus size={18} aria-hidden />} onClick={() => setEditing("new")}>
              Add vehicle
            </Button>
          </>
        }
      />
      <Stack direction="row" spacing={2}>
        <TextField
          label="Search plate or owner"
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setPage(0);
          }}
          size="small"
        />
        <TextField
          select
          label="Status"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(0);
          }}
          size="small"
          sx={{ width: 160 }}
        >
          <MenuItem value="">All</MenuItem>
          <MenuItem value="active">Active</MenuItem>
          <MenuItem value="inactive">Inactive</MenuItem>
          <MenuItem value="blocked">Blocked</MenuItem>
        </TextField>
      </Stack>
      <Card>
        <TableContainer sx={{ maxHeight: "calc(100vh - 260px)" }}>
          <Table size="small" stickyHeader>
            <TableHead>
              <TableRow>
                <TableCell>Plate</TableCell>
                <TableCell>Owner</TableCell>
                <TableCell>Category</TableCell>
                <TableCell>Department</TableCell>
                <TableCell>Valid until</TableCell>
                <TableCell>Status</TableCell>
                <TableCell />
              </TableRow>
            </TableHead>
            <TableBody>
              {vehicles.data?.items.map((v) => (
                <TableRow key={v.id} hover>
                  <TableCell sx={{ fontFamily: PLATE_FONT, fontSize: 14, fontWeight: 600 }}>{v.plate}</TableCell>
                  <TableCell>{v.owner_name}</TableCell>
                  <TableCell>{v.category}</TableCell>
                  <TableCell>{v.department}</TableCell>
                  <TableCell>{v.valid_until ?? "No expiry"}</TableCell>
                  <TableCell>
                    <Chip size="small" label={v.status} color={STATUS_COLOR[v.status]} />
                  </TableCell>
                  <TableCell align="right">
                    <Button size="small" onClick={() => setEditing(v)}>
                      Edit
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
              {vehicles.data?.items.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7}>No vehicles found.</TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
        <Pager
          total={vehicles.data?.total ?? 0}
          page={page}
          rowsPerPage={rowsPerPage}
          onChange={(p, r) => {
            setPage(p);
            setRowsPerPage(r);
          }}
        />
      </Card>
      {editing && (
        <VehicleDialog
          vehicle={editing === "new" ? null : editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            void client.invalidateQueries({ queryKey: ["vehicles"] });
          }}
        />
      )}
    </Stack>
  );
}
