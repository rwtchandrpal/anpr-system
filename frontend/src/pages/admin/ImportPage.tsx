import {
  Alert,
  Button,
  Card,
  CardContent,
  Chip,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";
import { ApiError, post, type ImportResult } from "../../api";
import PageHeader from "../../components/PageHeader";

export default function ImportPage() {
  const client = useQueryClient();
  const [file, setFile] = useState<File | null>(null);

  const run = useMutation({
    mutationFn: ({ dryRun }: { dryRun: boolean }) => {
      const form = new FormData();
      if (file) form.append("file", file);
      return post<ImportResult>(`/vehicles/import?dry_run=${dryRun}`, form);
    },
    onSuccess: (result) => {
      if (!result.dry_run) void client.invalidateQueries({ queryKey: ["vehicles"] });
    },
  });
  const result = run.data;
  const error = run.error instanceof ApiError ? run.error.message : null;

  return (
    <Stack spacing={2} sx={{ maxWidth: 1000 }}>
      <PageHeader
        title="Import vehicles"
        subtitle="Add or update many registered vehicles at once from a CSV or Excel file."
      />
      <Card>
        <CardContent>
          <Stack spacing={2}>
            <Typography>
              Upload a <b>.csv</b> (UTF-8) or <b>.xlsx</b> file with these columns:{" "}
              <code>plate</code> and <code>owner_name</code> (required), <code>category</code>{" "}
              (staff, student or other), <code>department</code>, <code>valid_until</code>{" "}
              (YYYY-MM-DD or DD-MM-YYYY) and <code>notes</code>. Check the preview first. Rows
              with errors are never imported.
            </Typography>
            <Stack direction="row" spacing={2} sx={{ alignItems: "center" }}>
              <Button variant="outlined" component="label">
                Choose file
                <input
                  type="file"
                  hidden
                  accept=".csv,.xlsx"
                  onChange={(e) => {
                    setFile(e.target.files?.[0] ?? null);
                    run.reset();
                  }}
                />
              </Button>
              <Typography>{file?.name ?? "No file chosen"}</Typography>
              <Button
                variant="contained"
                disabled={!file || run.isPending}
                onClick={() => run.mutate({ dryRun: true })}
              >
                Preview
              </Button>
            </Stack>
            {error && <Alert severity="error">{error}</Alert>}
          </Stack>
        </CardContent>
      </Card>

      {result && (
        <Card>
          <CardContent>
            <Stack spacing={2}>
              {result.dry_run ? (
                <Alert severity={result.error_rows ? "warning" : "success"}>
                  {result.ok_rows} of {result.total_rows} rows are ready to import.
                  {result.error_rows > 0 &&
                    ` ${result.error_rows} rows have errors and will be skipped.`}
                </Alert>
              ) : (
                <Alert severity="success">
                  Imported {result.imported} vehicles.{" "}
                  <Link to="/admin/vehicles">Back to vehicles</Link>
                </Alert>
              )}
              {result.dry_run && (
                <Button
                  variant="contained"
                  color="success"
                  disabled={result.ok_rows === 0 || run.isPending}
                  onClick={() => run.mutate({ dryRun: false })}
                  sx={{ alignSelf: "flex-start" }}
                >
                  Import {result.ok_rows} good rows
                </Button>
              )}
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Row</TableCell>
                    <TableCell>Plate</TableCell>
                    <TableCell>Owner</TableCell>
                    <TableCell>Result</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {result.rows.map((row) => (
                    <TableRow key={row.row}>
                      <TableCell>{row.row}</TableCell>
                      <TableCell>{row.plate}</TableCell>
                      <TableCell>{row.owner_name}</TableCell>
                      <TableCell>
                        {row.ok ? (
                          <Chip size="small" color="success" label="OK" />
                        ) : (
                          <Stack spacing={0.5}>
                            {row.errors.map((e) => (
                              <Typography key={e} variant="body2" color="error">
                                Error: {e}
                              </Typography>
                            ))}
                          </Stack>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Stack>
          </CardContent>
        </Card>
      )}
    </Stack>
  );
}
