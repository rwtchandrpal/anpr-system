import { alpha, createTheme } from "@mui/material";
import { CircleAlert, CircleCheck, Info, TriangleAlert } from "lucide-react";
import { createElement } from "react";

// Neutral graphite control-room theme. Every text/background pair below meets WCAG AA
// (4.5:1) or better. Blue is kept for primary actions, active navigation and focus; green,
// amber and red only ever mean success, warning and error. Allow and Check are always shown
// with text and an icon too (never colour alone).
export const TOKENS = {
  bg: "#0f1012", // page (charcoal)
  surface: "#16181b", // cards, sidebar, top bar (graphite)
  raised: "#1d2024", // table heads, inputs, menus
  hover: "#22262b", // row and item hover
  line: "#2a2d32", // hairlines
  lineStrong: "#3a3e45", // input and button borders
  ink: "#e8e9eb", // 14.6:1 on surface
  inkSecondary: "#a4a8b0", // 7.5:1 on surface
  inkMuted: "#878c94", // 5.3:1 on surface
  accent: "#86a8d8", // muted steel blue for text, icons, focus (7.3:1)
  accentFill: "#3d659f", // primary button fill, white text 5.9:1
  accentFillHover: "#4672b0",
  success: "#4fbf83",
  warning: "#e3a93f",
  error: "#ef7a7a",
};

/** Sidebar colours, used by AppShell. */
export const SIDEBAR = {
  bg: TOKENS.surface,
  text: TOKENS.inkSecondary,
  muted: TOKENS.inkMuted,
  hover: alpha("#ffffff", 0.04),
  active: alpha(TOKENS.accent, 0.1),
  activeText: TOKENS.ink,
  accent: TOKENS.accent,
  line: TOKENS.line,
};

/**
 * Chart chrome for Recharts. Series colours are the validated dark categorical slots blue,
 * magenta and violet (in stack order), chosen to stay clear of the status colours.
 */
export const CHART = {
  series: { registered: "#338ced", visitor: "#e24d8b", unknown: "#9887ef" },
  single: "#338ced",
  axis: TOKENS.inkSecondary,
  grid: TOKENS.line,
  baseline: "#41454c",
  text: TOKENS.ink,
  cursor: alpha("#ffffff", 0.04),
};

const icon = (component: typeof Info) => createElement(component, { size: 20, strokeWidth: 2 });

export const theme = createTheme({
  palette: {
    mode: "dark",
    primary: { main: TOKENS.accent, dark: TOKENS.accentFill, contrastText: "#0c1522" },
    secondary: { main: TOKENS.inkSecondary, contrastText: TOKENS.bg },
    success: { main: TOKENS.success, contrastText: "#062414" },
    warning: { main: TOKENS.warning, contrastText: "#1f1500" },
    error: { main: TOKENS.error, contrastText: "#2a0707" },
    info: { main: TOKENS.accent, contrastText: "#0c1522" },
    text: { primary: TOKENS.ink, secondary: TOKENS.inkSecondary, disabled: "#5f646c" },
    divider: TOKENS.line,
    background: { default: TOKENS.bg, paper: TOKENS.surface },
    action: {
      hover: alpha("#ffffff", 0.04),
      selected: alpha(TOKENS.accent, 0.1),
      disabledBackground: alpha("#ffffff", 0.06),
    },
  },
  shape: { borderRadius: 8 },
  typography: {
    fontFamily: "'Inter Variable', Inter, 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif",
    h4: { fontWeight: 650, letterSpacing: -0.5 },
    h5: { fontWeight: 650, letterSpacing: -0.3, fontSize: "1.375rem" },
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
        root: {
          borderRadius: 8,
          paddingInline: 14,
          gap: 2,
          variants: [
            {
              // Primary buttons: muted steel fill with white text (5.9:1).
              props: { variant: "contained", color: "primary" },
              style: {
                backgroundColor: TOKENS.accentFill,
                color: "#ffffff",
                "&:hover": { backgroundColor: TOKENS.accentFillHover },
              },
            },
          ],
        },
        sizeLarge: { paddingBlock: 10, paddingInline: 20 },
        outlined: {
          borderColor: TOKENS.lineStrong,
          color: TOKENS.ink,
          "&:hover": { borderColor: "#4a4f57", backgroundColor: alpha("#ffffff", 0.04) },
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
          "&:hover .MuiOutlinedInput-notchedOutline": { borderColor: "#4a4f57" },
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
        root: { "&.MuiTableRow-hover:hover": { backgroundColor: TOKENS.hover } },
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
              ["success", TOKENS.success],
              ["info", TOKENS.accent],
              ["warning", TOKENS.warning],
              ["error", TOKENS.error],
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
          backgroundColor: "#24272c",
          border: `1px solid ${TOKENS.lineStrong}`,
          color: TOKENS.ink,
          fontSize: 12,
          borderRadius: 6,
        },
        arrow: { color: "#24272c" },
      },
    },
    MuiListItemButton: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          "&:hover": { backgroundColor: TOKENS.hover },
          "&.Mui-selected": { backgroundColor: alpha(TOKENS.accent, 0.1) },
          "&.Mui-selected:hover": { backgroundColor: alpha(TOKENS.accent, 0.14) },
        },
      },
    },
    MuiDivider: { styleOverrides: { root: { borderColor: TOKENS.line } } },
    MuiAvatar: {
      styleOverrides: {
        root: { color: TOKENS.ink, backgroundColor: "#2c3036", border: `1px solid ${TOKENS.lineStrong}` },
      },
    },
  },
});

export const PLATE_FONT = "'Consolas', 'Roboto Mono', ui-monospace, monospace";
