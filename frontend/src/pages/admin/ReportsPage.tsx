import { Download } from "lucide-react";
import {
  Box,
  Button,
  Card,
  CardContent,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { get, query, type DailyRow, type HourRow, type PurposeRow, type Summary } from "../../api";
import { OUTCOMES } from "../../text";
import { CHART, TOKENS } from "../../theme";
import PageHeader from "../../components/PageHeader";

// Muted institutional series colours (navy, steel blue, slate), fixed by entity.
const COLORS = CHART.series;
const SINGLE = CHART.single;
const AXIS = { fontSize: 12, fill: CHART.axis };
const GRID = CHART.grid;
const TEXT = CHART.text;
/** Tooltip box for every chart. */
const TIP = {
  contentStyle: {
    background: TOKENS.surface,
    border: `1px solid ${TOKENS.lineStrong}`,
    borderRadius: 4,
    boxShadow: "0 2px 8px rgba(15, 23, 42, 0.08)",
    color: TOKENS.ink,
    fontSize: 13,
  },
  labelStyle: { color: TOKENS.ink, fontWeight: 600 },
  itemStyle: { color: TOKENS.ink },
};

function isoDay(d: Date) {
  return d.toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
}

function shortDay(day: string) {
  return new Date(`${day}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
}

function Tile({ label, value }: { label: string; value: number | string }) {
  return (
    <Card sx={{ flex: "1 1 150px" }}>
      <CardContent sx={{ py: 1.5, "&:last-child": { pb: 1.5 } }}>
        <Typography
          sx={{
            fontSize: 11,
            fontWeight: 600,
            color: "text.secondary",
            textTransform: "uppercase",
            letterSpacing: 0.6,
          }}
        >
          {label}
        </Typography>
        <Typography
          sx={{ fontSize: 26, fontWeight: 650, mt: 0.25, fontVariantNumeric: "tabular-nums" }}
        >
          {value}
        </Typography>
      </CardContent>
    </Card>
  );
}

function Section({
  title,
  csv,
  children,
  table,
}: {
  title: string;
  csv: string;
  children: React.ReactNode;
  table: React.ReactNode;
}) {
  return (
    <Card>
      <Stack
        direction="row"
        sx={{
          alignItems: "center",
          px: 2,
          py: 1,
          borderBottom: 1,
          borderColor: "divider",
          bgcolor: TOKENS.raised,
        }}
      >
        <Typography variant="h6" component="h2" sx={{ flex: 1 }}>
          {title}
        </Typography>
        <Button
          size="small"
          variant="outlined"
          component="a"
          href={csv}
          startIcon={<Download size={16} aria-hidden />}
        >
          CSV
        </Button>
      </Stack>
      <CardContent>
        {children}
        <Box component="details" sx={{ mt: 1 }}>
          <summary>Show as table</summary>
          {table}
        </Box>
      </CardContent>
    </Card>
  );
}

export default function ReportsPage() {
  const today = new Date();
  const [to, setTo] = useState(isoDay(today));
  const [from, setFrom] = useState(isoDay(new Date(today.getTime() - 29 * 86_400_000)));
  const range = query({ from, to });
  const csv = (name: string) => `/api/reports/${name}${query({ from, to, format: "csv" })}`;

  const summary = useQuery({
    queryKey: ["reports", "summary", from, to],
    queryFn: () => get<Summary>(`/reports/summary${range}`),
  });
  const daily = useQuery({
    queryKey: ["reports", "daily", from, to],
    queryFn: () => get<DailyRow[]>(`/reports/daily${range}`),
  });
  const hourly = useQuery({
    queryKey: ["reports", "hourly", from, to],
    queryFn: () => get<HourRow[]>(`/reports/hourly${range}`),
  });
  const purposes = useQuery({
    queryKey: ["reports", "purposes", from, to],
    queryFn: () => get<PurposeRow[]>(`/reports/purposes${range}`),
  });
  const s = summary.data;

  return (
    <Stack spacing={2}>
      <PageHeader
        title="Reports"
        subtitle="Traffic at the gate over the chosen dates."
        actions={
          <Stack direction="row" spacing={1.5}>
            <TextField
              label="From"
              type="date"
              size="small"
              value={from}
              onChange={(e) => setFrom(e.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
            />
            <TextField
              label="To"
              type="date"
              size="small"
              value={to}
              onChange={(e) => setTo(e.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
            />
          </Stack>
        }
      />
      {(summary.isError || daily.isError) && (
        <Typography color="error">Could not load reports for this range.</Typography>
      )}

      <Stack direction="row" sx={{ flexWrap: "wrap", gap: 2 }}>
        <Tile label="All entries" value={s?.total ?? "—"} />
        <Tile label="Registered" value={s?.by_type.registered ?? 0} />
        <Tile label="Visitors" value={s?.by_type.visitor ?? 0} />
        <Tile label="Checks" value={s?.by_decision.check ?? 0} />
        <Tile label={OUTCOMES.turned_away} value={s?.by_outcome.turned_away ?? 0} />
        <Tile label={OUTCOMES.unresolved} value={s?.by_outcome.unresolved ?? 0} />
      </Stack>

      <Section
        title="Entries per day"
        csv={csv("daily")}
        table={
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Day</TableCell>
                <TableCell align="right">Registered</TableCell>
                <TableCell align="right">Visitor</TableCell>
                <TableCell align="right">Unknown</TableCell>
                <TableCell align="right">Total</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {daily.data?.map((r) => (
                <TableRow key={r.day}>
                  <TableCell>{r.day}</TableCell>
                  <TableCell align="right">{r.registered}</TableCell>
                  <TableCell align="right">{r.visitor}</TableCell>
                  <TableCell align="right">{r.unknown}</TableCell>
                  <TableCell align="right">{r.total}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        }
      >
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={daily.data ?? []} barCategoryGap="20%">
            <CartesianGrid vertical={false} stroke={GRID} strokeDasharray="3 3" />
            <XAxis dataKey="day" tick={AXIS} tickLine={false} axisLine={{ stroke: CHART.baseline }} tickFormatter={shortDay} minTickGap={16} />
            <YAxis allowDecimals={false} tick={AXIS} tickLine={false} axisLine={false} width={36} />
            <Tooltip {...TIP} cursor={{ fill: CHART.cursor }} />
            <Legend
              itemSorter={null}
              // Text stays in the normal text colour; the swatch carries the series colour.
              formatter={(value: string) => <span style={{ color: TEXT }}>{value}</span>}
            />
            <Bar dataKey="registered" name="Registered" stackId="a" fill={COLORS.registered} stroke={TOKENS.surface} strokeWidth={1} />
            <Bar dataKey="visitor" name="Visitor" stackId="a" fill={COLORS.visitor} stroke={TOKENS.surface} strokeWidth={1} />
            <Bar dataKey="unknown" name="Unknown" stackId="a" fill={COLORS.unknown} stroke={TOKENS.surface} strokeWidth={1} radius={[2, 2, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </Section>

      <Section
        title="Busy hours (all days in range)"
        csv={csv("hourly")}
        table={
          <Table size="small">
            <TableBody>
              {hourly.data?.map((r) => (
                <TableRow key={r.hour}>
                  <TableCell>{String(r.hour).padStart(2, "0")}:00</TableCell>
                  <TableCell align="right">{r.count}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        }
      >
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={hourly.data ?? []}>
            <CartesianGrid vertical={false} stroke={GRID} strokeDasharray="3 3" />
            <XAxis dataKey="hour" tick={AXIS} tickLine={false} axisLine={{ stroke: CHART.baseline }} tickFormatter={(h: number) => `${h}`} />
            <YAxis allowDecimals={false} tick={AXIS} tickLine={false} axisLine={false} width={36} />
            <Tooltip
              {...TIP}
              cursor={{ fill: CHART.cursor }}
              labelFormatter={(h) => `${String(h).padStart(2, "0")}:00 to ${String(h).padStart(2, "0")}:59`}
              formatter={(v) => [v, "Entries"]}
            />
            <Bar dataKey="count" name="Entries" fill={SINGLE} radius={[2, 2, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </Section>

      <Section
        title="Visitors let in, by purpose"
        csv={csv("purposes")}
        table={
          <Table size="small">
            <TableBody>
              {purposes.data?.map((r) => (
                <TableRow key={r.purpose}>
                  <TableCell>{r.purpose}</TableCell>
                  <TableCell align="right">{r.count}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        }
      >
        {purposes.data?.length === 0 ? (
          <Typography color="text.secondary">No visitors let in during this range.</Typography>
        ) : (
          <ResponsiveContainer width="100%" height={40 + 36 * (purposes.data?.length ?? 1)}>
            <BarChart data={purposes.data ?? []} layout="vertical" margin={{ left: 24 }}>
              <CartesianGrid horizontal={false} stroke={GRID} strokeDasharray="3 3" />
              <XAxis type="number" allowDecimals={false} tick={AXIS} tickLine={false} axisLine={false} />
              <YAxis type="category" dataKey="purpose" tick={AXIS} tickLine={false} axisLine={{ stroke: CHART.baseline }} width={140} />
              <Tooltip {...TIP} cursor={{ fill: CHART.cursor }} formatter={(v) => [v, "Visitors"]} />
              <Bar dataKey="count" name="Visitors" fill={SINGLE} radius={[0, 2, 2, 0]} barSize={18} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </Section>
    </Stack>
  );
}
