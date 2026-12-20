import { TablePagination } from "@mui/material";

interface Props {
  total: number;
  page: number;
  rowsPerPage: number;
  onChange: (page: number, rowsPerPage: number) => void;
}

/** Pagination footer shared by the admin tables. */
export default function Pager({ total, page, rowsPerPage, onChange }: Props) {
  return (
    <TablePagination
      component="div"
      count={total}
      page={page}
      onPageChange={(_, p) => onChange(p, rowsPerPage)}
      rowsPerPage={rowsPerPage}
      onRowsPerPageChange={(e) => onChange(0, Number(e.target.value))}
      rowsPerPageOptions={[25, 50, 100]}
    />
  );
}
