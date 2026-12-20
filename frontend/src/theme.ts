import { alpha, createTheme } from "@mui/material";
import { CircleAlert, CircleCheck, Info, TriangleAlert } from "lucide-react";
import { createElement } from "react";

// Dark console theme. Every text/background pair below meets WCAG AA (4.5:1) or better.
// Allow and Check colours are always paired with text and an icon (never colour alone).
export const TOKENS = {
  bg: "#0b0f16", // page
  surface: "#121823", // cards, sidebar, top bar
  raised: "#18202d", // table heads, inputs, hover
  line: "#232c3b", // hairlines
  lineStrong: "#2f3a4b", // input borders
  ink: "#e6edf5", // 15:1 on surface
  inkSecondary: "#9aa7b8", // 7.3:1 on surface
  inkMuted: "#7d8a9c", // 5.1:1 on surface
  accent: "#5aa2ff",
  cyan: "#38d0f0",
};

/** Sidebar colours, used by AppShell. */
export const SIDEBAR = {
  bg: TOKENS.surface,
  text: TOKENS.inkSecondary,
  muted: TOKENS.inkMuted,
  hover: alpha("#ffffff", 0.04),
  active: alpha(TOKENS.accent, 0.12),
  activeText: TOKENS.ink,
  accent: TOKENS.accent,
  line: TOKENS.line,
};

/** Chart chrome for Recharts (dark slots validated against the surface, all >= 3:1). */
export const CHART = {
  series: { registered: "#338ced", visitor: "#e76624", unknown: "#00a888" },
  single: "#338ced",
  axis: TOKENS.inkSecondary,
  grid: TOKENS.line,
  baseline: "#3a4556",
  text: TOKENS.ink,
  cursor: alpha("#ffffff", 0.04),
};

const icon = (component: typeof Info) => createElement(component, { size: 20, strokeWidth: 2 });

export const theme = createTheme({
  palette: {
    mode: "dark",
    primary: { main: TOKENS.accent, contrastText: "#04121f" },
    secondary: { main: TOKENS.cyan, contrastText: "#03161b" },
    success: { main: "#3ccf7a", contrastText: "#04210f" },
    warning: { main: "#f5a524", contrastText: "#1f1300" },
    error: { main: "#ff7b7b", contrastText: "#2a0606" },
    info: { main: TOKENS.cyan, contrastText: "#03161b" },
    text: { primary: TOKENS.ink, secondary: TOKENS.inkSecondary, disabled: "#5b6778" },
    divider: TOKENS.line,
    background: { default: TOKENS.bg, paper: TOKENS.surface },
    action: {
      hover: alpha("#ffffff", 0.04),
      selected: alpha(TOKENS.accent, 0.12),
      disabledBackground: alpha("#ffffff", 0.06),
    },
  },
  shape: { borderRadius: 8 },
  typography: {
    fontFamily: "'Inter Variable', Inter, 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif",
    h4: { fontWeight: 650, letterSpacing: -0.5 },
    h5: { fontWeight: 650, letterSpacing: -0.3, fontSize: "1.45rem" },
    h6: { fontWeight: 600, letterSpacing: -0.1, fontSize: "1rem" },
    subtitle2: { fontWeight: 600 },
    body2: { fontSize: "0.875rem" },
    button: { textTransform: "none", fontWeight: 600, letterSpacing: 0 },
    overline: { fontWeight: 600, letterSpacing: 1, fontSize: "0.6875rem" },
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        body: {
          WebkitFontSmoothing: "antialiased",
          fontFeatureSettings: "'cv11', 'ss01'",
          colorScheme: "dark",
        },
        "input[type=date]::-webkit-calendar-picker-indicator": { filter: "invert(0.8)" },
        "details > summary": {
          cursor: "pointer",
          color: TOKENS.inkSecondary,
          fontSize: 14,
          fontWeight: 500,
        },
        "*:focus-visible": { outline: `2px solid ${TOKENS.accent}`, outlineOffset: 2 },
        "::selection": { backgroundColor: alpha(TOKENS.accent, 0.35) },
        "*::-webkit-scrollbar": { width: 10, height: 10 },
        "*::-webkit-scrollbar-thumb": {
          backgroundColor: TOKENS.lineStrong,
          borderRadius: 8,
          border: `2px solid ${TOKENS.bg}`,
        },
        "*::-webkit-scrollbar-track": { backgroundColor: "transparent" },
      },
    },
    MuiPaper: {
      defaultProps: { elevation: 0 },
      styleOverrides: { root: { backgroundImage: "none" }, outlined: { borderColor: TOKENS.line } },
    },
    MuiCard: {
      defaultProps: { variant: "outlined" },
      styleOverrides: { root: { borderColor: TOKENS.line, borderRadius: 12 } },
    },
    MuiCardContent: {
      styleOverrides: { root: { padding: 20, "&:last-child": { paddingBottom: 20 } } },
    },
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: { borderRadius: 8, paddingInline: 14, gap: 2 },
        sizeLarge: { paddingBlock: 10, paddingInline: 20 },
        outlined: {
          borderColor: TOKENS.lineStrong,
          color: TOKENS.ink,
          "&:hover": { borderColor: "#41506a", backgroundColor: alpha("#ffffff", 0.04) },
        },
      },
    },
    MuiIconButton: { styleOverrides: { root: { borderRadius: 8 } } },
    MuiOutlinedInput: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          backgroundColor: TOKENS.raised,
          "& .MuiOutlinedInput-notchedOutline": { borderColor: TOKENS.lineStrong },
          "&:hover .MuiOutlinedInput-notchedOutline": { borderColor: "#41506a" },
        },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: { fontWeight: 600, borderRadius: 6, letterSpacing: 0.2 },
        sizeSmall: { height: 24, fontSize: 12 },
        outlined: { borderColor: TOKENS.lineStrong },
      },
    },
    MuiTableHead: {
      styleOverrides: {
        root: {
          "& .MuiTableCell-head": {
            backgroundColor: TOKENS.raised,
            color: TOKENS.inkSecondary,
            fontSize: 11,
            fontWeight: 600,
            textTransform: "uppercase",
            letterSpacing: 0.8,
            whiteSpace: "nowrap",
          },
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: { borderColor: TOKENS.line },
        sizeSmall: { paddingBlock: 11, paddingInline: 16 },
      },
    },
    MuiTableRow: {
      styleOverrides: {
        root: { "&.MuiTableRow-hover:hover": { backgroundColor: alpha("#ffffff", 0.03) } },
      },
    },
    MuiTablePagination: {
      styleOverrides: { root: { borderTop: `1px solid ${TOKENS.line}`, color: TOKENS.inkSecondary } },
    },
    MuiAlert: {
      defaultProps: {
        iconMapping: {
          success: icon(CircleCheck),
          info: icon(Info),
          warning: icon(TriangleAlert),
          error: icon(CircleAlert),
        },
      },
      styleOverrides: {
        root: {
          borderRadius: 10,
          alignItems: "center",
          border: "1px solid",
          // Tinted panel with a matching border; text keeps MUI's light tone of the colour.
          variants: (
            [
              ["success", "#3ccf7a"],
              ["info", TOKENS.cyan],
              ["warning", "#f5a524"],
              ["error", "#ff7b7b"],
            ] as const
          ).map(([severity, colour]) => ({
            props: { severity, variant: "standard" },
            style: { borderColor: alpha(colour, 0.32), backgroundColor: alpha(colour, 0.08) },
          })),
        },
      },
    },
    MuiDialog: {
      styleOverrides: { paper: { borderRadius: 14, border: `1px solid ${TOKENS.line}` } },
    },
    MuiDialogTitle: { styleOverrides: { root: { fontWeight: 650 } } },
    MuiDrawer: {
      styleOverrides: { paper: { borderColor: TOKENS.line, backgroundColor: TOKENS.surface } },
    },
    MuiMenu: {
      styleOverrides: {
        paper: { border: `1px solid ${TOKENS.line}`, backgroundColor: TOKENS.raised },
      },
    },
    MuiPopover: { styleOverrides: { paper: { backgroundImage: "none" } } },
    MuiTooltip: {
      styleOverrides: {
        tooltip: {
          backgroundColor: "#1e2735",
          border: `1px solid ${TOKENS.lineStrong}`,
          color: TOKENS.ink,
          fontSize: 12,
          borderRadius: 6,
        },
        arrow: { color: "#1e2735" },
      },
    },
    MuiListItemButton: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          "&.Mui-selected": { backgroundColor: alpha(TOKENS.accent, 0.12) },
        },
      },
    },
    MuiDivider: { styleOverrides: { root: { borderColor: TOKENS.line } } },
    MuiAvatar: { styleOverrides: { root: { color: "#04121f" } } },
  },
});

export const PLATE_FONT = "'Consolas', 'Roboto Mono', ui-monospace, monospace";
