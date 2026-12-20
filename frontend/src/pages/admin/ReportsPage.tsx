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

// Validated categorical slots 1-3 (dataviz default palette, dark steps checked against the
// card surface), fixed by entity.
const COLORS = CHART.series;
const SINGLE = CHART.single;
const AXIS = { fontSize: 12, fill: CHART.axis };
const GRID = CHART.grid;
const TEXT = CHART.text;
/** Dark tooltip box for every chart. */
const TIP = {
  contentStyle: {
    background: TOKENS.raised,
    border: `1px solid ${TOKENS.lineStrong}`,
    borderRadius: 8,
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
    <Card sx={{ flex: "1 1 160px" }}>
      <CardContent>
        <Typography sx={{ fontSize: 13, fontWeight: 600, color: "text.secondary" }}>
          {label}
        </Typography>
        <Typography sx={{ fontSize: 32, fontWeight: 750, letterSpacing: -0.5, mt: 0.5 }}>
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
      <CardContent>
        <Stack direction="row" sx={{ alignItems: "center", mb: 1 }}>
          <Typography variant="h6" component="h2" sx={{ flex: 1 }}>
            {title}
          </Typography>
          <Button size="small" component="a" href={csv} startIcon={<Download size={18} aria-hidden />}>
            CSV
          </Button>
        </Stack>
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
            <CartesianGrid vertical={false} stroke={GRID} />
            <XAxis dataKey="day" tick={AXIS} tickLine={false} axisLine={{ stroke: CHART.baseline }} tickFormatter={shortDay} minTickGap={16} />
            <YAxis allowDecimals={false} tick={AXIS} tickLine={false} axisLine={false} width={36} />
            <Tooltip {...TIP} cursor={{ fill: CHART.cursor }} />
            <Legend
              itemSorter={null}
              // Text stays in the normal text colour; the swatch carries the series colour.
              formatter={(value: string) => <span style={{ color: TEXT }}>{value}</span>}
            />
            <Bar dataKey="registered" name="Registered" stackId="a" fill={COLORS.registered} stroke={TOKENS.surface} strokeWidth={2} />
            <Bar dataKey="visitor" name="Visitor" stackId="a" fill={COLORS.visitor} stroke={TOKENS.surface} strokeWidth={2} />
            <Bar dataKey="unknown" name="Unknown" stackId="a" fill={COLORS.unknown} stroke={TOKENS.surface} strokeWidth={2} radius={[4, 4, 0, 0]} />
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
            <CartesianGrid vertical={false} stroke={GRID} />
            <XAxis dataKey="hour" tick={AXIS} tickLine={false} axisLine={{ stroke: CHART.baseline }} tickFormatter={(h: number) => `${h}`} />
            <YAxis allowDecimals={false} tick={AXIS} tickLine={false} axisLine={false} width={36} />
            <Tooltip
              {...TIP}
              cursor={{ fill: CHART.cursor }}
              labelFormatter={(h) => `${String(h).padStart(2, "0")}:00 to ${String(h).padStart(2, "0")}:59`}
              formatter={(v) => [v, "Entries"]}
            />
            <Bar dataKey="count" name="Entries" fill={SINGLE} radius={[4, 4, 0, 0]} />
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
              <CartesianGrid horizontal={false} stroke={GRID} />
              <XAxis type="number" allowDecimals={false} tick={AXIS} tickLine={false} axisLine={false} />
              <YAxis type="category" dataKey="purpose" tick={AXIS} tickLine={false} axisLine={{ stroke: CHART.baseline }} width={140} />
              <Tooltip {...TIP} cursor={{ fill: CHART.cursor }} formatter={(v) => [v, "Visitors"]} />
              <Bar dataKey="count" name="Visitors" fill={SINGLE} radius={[0, 4, 4, 0]} barSize={20} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </Section>
    </Stack>
  );
}
