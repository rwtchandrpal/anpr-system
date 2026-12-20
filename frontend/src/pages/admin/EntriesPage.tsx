import {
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
  Typography,
} from "@mui/material";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { get, query, type Entry, type Page, type Purpose } from "../../api";
import Pager from "../../components/PagedTable";
import { OUTCOMES, formatDateTime, reasonText } from "../../text";
import { PLATE_FONT } from "../../theme";

export default function EntriesPage() {
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [decision, setDecision] = useState("");
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(50);

  const purposes = useQuery({ queryKey: ["purposes"], queryFn: () => get<Purpose[]>("/purposes") });
  const entries = useQuery({
    queryKey: ["entries", "admin", from, to, decision, page, rowsPerPage],
    queryFn: () =>
      get<Page<Entry>>(
        `/entries${query({ from, to, decision, limit: rowsPerPage, offset: page * rowsPerPage })}`,
      ),
    placeholderData: keepPreviousData,
  });
  const purposeLabel = (id: number | null) =>
    purposes.data?.find((p) => p.id === id)?.label ?? (id ? `#${id}` : "");

  const filter = (setter: (value: string) => void) => (e: { target: { value: string } }) => {
    setter(e.target.value);
    setPage(0);
  };

  return (
    <Stack spacing={2}>
      <Typography variant="h5" component="h1">
        Entries
      </Typography>
      <Stack direction="row" spacing={2} sx={{ flexWrap: "wrap" }}>
        <TextField
          label="From"
          type="date"
          size="small"
          value={from}
          onChange={filter(setFrom)}
          slotProps={{ inputLabel: { shrink: true } }}
        />
        <TextField
          label="To"
          type="date"
          size="small"
          value={to}
          onChange={filter(setTo)}
          slotProps={{ inputLabel: { shrink: true } }}
        />
        <TextField
          select
          label="Decision"
          size="small"
          value={decision}
          onChange={filter(setDecision)}
          sx={{ width: 150 }}
        >
          <MenuItem value="">All</MenuItem>
          <MenuItem value="allow">Allow</MenuItem>
          <MenuItem value="check">Check</MenuItem>
        </TextField>
      </Stack>
      <Card>
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Time</TableCell>
                <TableCell>Plate</TableCell>
                <TableCell>Decision</TableCell>
                <TableCell>Reason</TableCell>
                <TableCell>Outcome</TableCell>
                <TableCell>Purpose</TableCell>
                <TableCell>Confidence</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {entries.data?.items.map((e) => (
                <TableRow key={e.id} hover>
                  <TableCell>{formatDateTime(e.captured_at)}</TableCell>
                  <TableCell sx={{ fontFamily: PLATE_FONT, fontSize: 16 }}>
                    {e.plate ?? "—"}
                    {e.plate_guard_corrected && (
                      <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                        read as {e.plate_raw || "nothing"}
                      </Typography>
                    )}
                  </TableCell>
                  <TableCell>
                    <Chip
                      size="small"
                      label={e.decision === "allow" ? "ALLOW" : "CHECK"}
                      color={e.decision === "allow" ? "success" : "warning"}
                    />
                  </TableCell>
                  <TableCell>{reasonText(e.decision_reason)}</TableCell>
                  <TableCell>{OUTCOMES[e.outcome]}</TableCell>
                  <TableCell>
                    {purposeLabel(e.purpose_id)}
                    {e.purpose_note ? `: ${e.purpose_note}` : ""}
                  </TableCell>
                  <TableCell>
                    {e.confidence === null ? "" : `${Math.round(e.confidence * 100)}%`}
                  </TableCell>
                </TableRow>
              ))}
              {entries.data?.items.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7}>No entries found.</TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
        <Pager
          total={entries.data?.total ?? 0}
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
