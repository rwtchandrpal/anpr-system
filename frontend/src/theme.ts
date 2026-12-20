import { alpha, createTheme } from "@mui/material";

// Design tokens. Allow and Check colours are always paired with text and an icon (never colour alone).
const INK = "#0f172a"; // headings, sidebar
const MUTED = "#64748b";
const LINE = "#e2e8f0";
const CANVAS = "#f4f6fa";
const BRAND = "#1d4ed8";

/** Sidebar colours, used by AppShell. */
export const SIDEBAR = {
  bg: INK,
  text: "#cbd5e1",
  muted: "#64748b",
  hover: alpha("#ffffff", 0.06),
  active: alpha("#3b82f6", 0.18),
  activeText: "#ffffff",
  accent: "#60a5fa",
};

export const theme = createTheme({
  palette: {
    primary: { main: BRAND, dark: "#1e3a8a", light: "#3b82f6" },
    success: { main: "#15803d", light: "#dcfce7", dark: "#166534" },
    warning: { main: "#b45309", light: "#fef3c7", dark: "#92400e" },
    error: { main: "#b91c1c", light: "#fee2e2" },
    info: { main: "#0369a1", light: "#e0f2fe" },
    text: { primary: INK, secondary: MUTED },
    divider: LINE,
    background: { default: CANVAS, paper: "#ffffff" },
  },
  shape: { borderRadius: 10 },
  typography: {
    fontFamily:
      "Inter, 'Segoe UI Variable Text', 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif",
    h4: { fontWeight: 700, letterSpacing: -0.4 },
    h5: { fontWeight: 700, letterSpacing: -0.3 },
    h6: { fontWeight: 650, letterSpacing: -0.2, fontSize: "1.05rem" },
    subtitle2: { fontWeight: 600 },
    button: { textTransform: "none", fontWeight: 600, letterSpacing: 0 },
    overline: { fontWeight: 700, letterSpacing: 1.1, fontSize: "0.7rem" },
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        body: { WebkitFontSmoothing: "antialiased" },
        "details > summary": { cursor: "pointer", color: MUTED, fontSize: 14, fontWeight: 500 },
      },
    },
    MuiPaper: {
      defaultProps: { elevation: 0 },
      styleOverrides: { outlined: { borderColor: LINE } },
    },
    MuiCard: {
      defaultProps: { variant: "outlined" },
      styleOverrides: {
        root: {
          borderColor: LINE,
          borderRadius: 14,
          boxShadow: "0 1px 2px rgba(15, 23, 42, 0.04)",
        },
      },
    },
    MuiCardContent: {
      styleOverrides: { root: { padding: 20, "&:last-child": { paddingBottom: 20 } } },
    },
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: { borderRadius: 8, paddingInline: 14 },
        sizeLarge: { paddingBlock: 10, paddingInline: 20 },
        outlined: { borderColor: LINE, "&:hover": { borderColor: "#cbd5e1" } },
      },
    },
    MuiIconButton: { styleOverrides: { root: { borderRadius: 8 } } },
    MuiOutlinedInput: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          backgroundColor: "#ffffff",
          "& .MuiOutlinedInput-notchedOutline": { borderColor: "#cbd5e1" },
        },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: { fontWeight: 600, borderRadius: 6 },
        sizeSmall: { height: 24, fontSize: 12 },
      },
    },
    MuiTableHead: {
      styleOverrides: {
        root: {
          "& .MuiTableCell-head": {
            backgroundColor: "#f8fafc",
            color: MUTED,
            fontSize: 12,
            fontWeight: 700,
            textTransform: "uppercase",
            letterSpacing: 0.6,
            whiteSpace: "nowrap",
          },
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: { borderColor: LINE },
        sizeSmall: { paddingBlock: 10, paddingInline: 16 },
      },
    },
    MuiTableRow: {
      styleOverrides: {
        root: { "&.MuiTableRow-hover:hover": { backgroundColor: alpha(BRAND, 0.04) } },
      },
    },
    MuiTablePagination: { styleOverrides: { root: { borderTop: `1px solid ${LINE}` } } },
    MuiAlert: {
      styleOverrides: { root: { borderRadius: 10, alignItems: "center" } },
    },
    MuiDialog: {
      styleOverrides: { paper: { borderRadius: 16 } },
    },
    MuiDialogTitle: { styleOverrides: { root: { fontWeight: 700 } } },
    MuiDrawer: { styleOverrides: { paper: { borderColor: LINE } } },
    MuiTooltip: {
      styleOverrides: { tooltip: { backgroundColor: INK, fontSize: 12, borderRadius: 6 } },
    },
    MuiListItemButton: {
      styleOverrides: { root: { borderRadius: 8 } },
    },
  },
});

export const PLATE_FONT = "'Consolas', 'Roboto Mono', ui-monospace, monospace";
