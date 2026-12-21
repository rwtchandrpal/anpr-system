import {
  Box,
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
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { get, query, type AuditItem, type Page, type User } from "../../api";
import Pager from "../../components/PagedTable";
import { formatDateTime } from "../../text";
import { PLATE_FONT } from "../../theme";
import PageHeader from "../../components/PageHeader";

const ACTIONS = [
  ["", "All actions"],
  ["login", "Logins (and failed)"],
  ["logout", "Logouts"],
  ["user.", "Users"],
  ["vehicle.", "Vehicles"],
  ["entry.correct_plate", "Plate corrections"],
  ["entry.resolve", "Check resolutions"],
  ["entry.manual", "Manual entries"],
  ["entry.unresolved", "Checks not handled"],
  ["image.view", "Image views"],
  ["entry.search", "Searches"],
  ["entry.export", "Exports"],
  ["report.", "Report downloads"],
  ["settings.", "Settings"],
  ["purpose.", "Purposes"],
  ["retention.", "Image retention"],
] as const;

const short = (value: Record<string, unknown> | null) =>
  value ? JSON.stringify(value).slice(0, 160) : "";

export default function AuditPage() {
  const [action, setAction] = useState("");
  const [userId, setUserId] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(50);
  const users = useQuery({ queryKey: ["users"], queryFn: () => get<User[]>("/users") });
  const audit = useQuery({
    queryKey: ["audit", action, userId, from, to, page, rowsPerPage],
    queryFn: () =>
      get<Page<AuditItem>>(
        `/audit${query({ action, user_id: userId, from, to, limit: rowsPerPage, offset: page * rowsPerPage })}`,
      ),
    placeholderData: keepPreviousData,
  });
  const set = (setter: (v: string) => void) => (e: { target: { value: string } }) => {
    setter(e.target.value);
    setPage(0);
  };

  return (
    <Stack spacing={2}>
      <PageHeader
        title="Audit log"
        subtitle="Who did what and when: logins, corrections, exports and settings changes."
      />
      <Stack direction="row" sx={{ flexWrap: "wrap", gap: 2 }}>
        <TextField select size="small" label="Action" value={action} onChange={set(setAction)} sx={{ width: 200 }}>
          {ACTIONS.map(([value, label]) => (
            <MenuItem key={value} value={value}>
              {label}
            </MenuItem>
          ))}
        </TextField>
        <TextField select size="small" label="User" value={userId} onChange={set(setUserId)} sx={{ width: 200 }}>
          <MenuItem value="">All users</MenuItem>
          {users.data?.map((u) => (
            <MenuItem key={u.id} value={String(u.id)}>
              {u.username}
            </MenuItem>
          ))}
        </TextField>
        <TextField label="From" type="date" size="small" value={from} onChange={set(setFrom)} slotProps={{ inputLabel: { shrink: true } }} />
        <TextField label="To" type="date" size="small" value={to} onChange={set(setTo)} slotProps={{ inputLabel: { shrink: true } }} />
      </Stack>
      <Card>
        <TableContainer sx={{ maxHeight: "calc(100vh - 260px)" }}>
          <Table size="small" stickyHeader>
            <TableHead>
              <TableRow>
                <TableCell>Time</TableCell>
                <TableCell>User</TableCell>
                <TableCell>Action</TableCell>
                <TableCell>Item</TableCell>
                <TableCell>Change</TableCell>
                <TableCell>IP</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {audit.data?.items.map((a) => (
                <TableRow key={a.id}>
                  <TableCell sx={{ whiteSpace: "nowrap", color: "text.secondary" }}>
                    {formatDateTime(a.at)}
                  </TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>{a.username ?? "system"}</TableCell>
                  <TableCell>
                    <Chip size="small" variant="outlined" label={a.action} />
                  </TableCell>
                  <TableCell>{a.entity ? `${a.entity} ${a.entity_id ?? ""}` : ""}</TableCell>
                  <TableCell
                    sx={{
                      fontFamily: PLATE_FONT,
                      fontSize: 12,
                      color: "text.secondary",
                      minWidth: 260,
                      maxWidth: 520,
                      wordBreak: "break-word",
                    }}
                  >
                    {a.before && (
                      <div>
                        <Box component="span" sx={{ color: "text.disabled", mr: 1 }}>before</Box>
                        {short(a.before)}
                      </div>
                    )}
                    {a.after && (
                      <Box sx={{ mt: a.before ? 0.5 : 0 }}>
                        {a.before && (
                          <Box component="span" sx={{ color: "text.disabled", mr: 1 }}>after</Box>
                        )}
                        <Box component="span" sx={{ color: "text.primary" }}>{short(a.after)}</Box>
                      </Box>
                    )}
                  </TableCell>
                  <TableCell sx={{ color: "text.secondary", fontFamily: PLATE_FONT, fontSize: 12 }}>
                    {a.ip}
                  </TableCell>
                </TableRow>
              ))}
              {audit.data?.items.length === 0 && (
                <TableRow>
                  <TableCell colSpan={6}>No audit rows match.</TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
        <Pager
          total={audit.data?.total ?? 0}
          page={page}
          rowsPerPage={rowsPerPage}
          onChange={(p, r) => {
            setPage(p);
            setRowsPerPage(r);
          }}
        />
      </Card>
    </Stack>
  );
}
