import { Download, Search } from "lucide-react";
import {
  Box,
  Button,
  Card,
  InputAdornment,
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
import { get, query, type EntryPage, type Purpose } from "../../api";
import EntryDrawer from "../../components/EntryDrawer";
import Pager from "../../components/PagedTable";
import { OUTCOMES, formatDateTime, reasonText } from "../../text";
import { PLATE_FONT } from "../../theme";
import PageHeader from "../../components/PageHeader";

export default function EntriesPage() {
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [decision, setDecision] = useState("");
  const [entryType, setEntryType] = useState("");
  const [outcome, setOutcome] = useState("");
  const [q, setQ] = useState("");
  const [search, setSearch] = useState("");
  const [open, setOpen] = useState<number | null>(null);
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(50);

  const purposes = useQuery({ queryKey: ["purposes"], queryFn: () => get<Purpose[]>("/purposes") });
  const filters = { q: search, from, to, decision, entry_type: entryType, outcome };
  const entries = useQuery({
    queryKey: ["entries", "admin", search, from, to, decision, entryType, outcome, page, rowsPerPage],
    queryFn: () =>
      get<EntryPage>(
        `/entries${query({ ...filters, limit: rowsPerPage, offset: page * rowsPerPage })}`,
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
      <PageHeader
        title="Entries"
        subtitle="Every vehicle seen at the gate. Click a row to see the photo and history."
        actions={
          <>
            <Button
              variant="outlined"
              component="a"
              href={`/api/entries/export.csv${query(filters)}`}
              startIcon={<Download size={18} aria-hidden />}
            >
              Export CSV
            </Button>
            <Button
              variant="outlined"
              component="a"
              href={`/api/entries/export.csv${query({ ...filters, include_reads: "true" })}`}
              title="Adds raw and corrected reads, for picking training samples"
            >
              CSV with reads
            </Button>
          </>
        }
      />
      <Box
        sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}
        component="form"
        onSubmit={(e: React.FormEvent) => {
          e.preventDefault();
          setSearch(q.trim());
          setPage(0);
        }}
      >
        <TextField
          size="small"
          label="Search plate"
          placeholder="Full or part, e.g. MH12AB or a misread"
          value={q}
          onChange={(e) => setQ(e.target.value.toUpperCase())}
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <Search size={18} aria-hidden />
                </InputAdornment>
              ),
            },
          }}
          sx={{ flex: 1, maxWidth: 420 }}
        />
        <Button type="submit" variant="contained">
          Search
        </Button>
      </Box>
      {search && entries.data && (
        <Typography color="text.secondary">
          {entries.data.match === "exact" && `Exact matches for ${search}.`}
          {entries.data.match === "partial" && `Plates containing ${search}.`}
          {entries.data.match === "fuzzy" && `No exact match. Closest plates to ${search} (look-alike letters and digits count as close).`}
          {entries.data.match === "none" && `Nothing found for ${search}.`}
        </Typography>
      )}
      <Stack direction="row" sx={{ flexWrap: "wrap", gap: 2 }}>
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
        <TextField
          select
          label="Type"
          size="small"
          value={entryType}
          onChange={filter(setEntryType)}
          sx={{ width: 150 }}
        >
          <MenuItem value="">All</MenuItem>
          <MenuItem value="registered">Registered</MenuItem>
          <MenuItem value="visitor">Visitor</MenuItem>
          <MenuItem value="unknown">Unknown</MenuItem>
        </TextField>
        <TextField
          select
          label="Outcome"
          size="small"
          value={outcome}
          onChange={filter(setOutcome)}
          sx={{ width: 190 }}
        >
          <MenuItem value="">All</MenuItem>
          {Object.entries(OUTCOMES).map(([value, label]) => (
            <MenuItem key={value} value={value}>
              {label}
            </MenuItem>
          ))}
        </TextField>
      </Stack>
      <Card>
        <TableContainer sx={{ maxHeight: "calc(100vh - 260px)" }}>
          <Table size="small" stickyHeader>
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
                <TableRow
                  key={e.id}
                  hover
                  onClick={() => setOpen(e.id)}
                  sx={{ cursor: "pointer" }}
                  tabIndex={0}
                  onKeyDown={(ev) => ev.key === "Enter" && setOpen(e.id)}
                >
                  <TableCell sx={{ whiteSpace: "nowrap", color: "text.secondary" }}>
                    {formatDateTime(e.captured_at)}
                  </TableCell>
                  <TableCell sx={{ fontFamily: PLATE_FONT, fontSize: 14, fontWeight: 600 }}>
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
      <EntryDrawer id={open} onClose={() => setOpen(null)} />
    </Stack>
  );
}
