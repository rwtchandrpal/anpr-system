import { alpha, createTheme } from "@mui/material";
import { CircleAlert, CircleCheck, Info, TriangleAlert } from "lucide-react";
import { createElement } from "react";

// Light institutional theme: off-white page, white cards with 1px slate borders, one deep
// navy accent for primary actions, active navigation and focus. Green, amber and red only
// ever mean Allow/success, Check/warning and blocked/offline/error. Every text/background
// pair below meets WCAG AA (4.5:1) or better. Allow and Check are always shown with text and
// an icon too (never colour alone).
export const TOKENS = {
  bg: "#f8fafc", // page
  surface: "#ffffff", // cards, sidebar, top bar
  raised: "#f1f5f9", // table heads, subtle panels
  hover: "#f1f5f9", // row and item hover
  line: "#e2e8f0", // hairlines
  lineStrong: "#cbd5e1", // input and button borders
  ink: "#0f172a", // 17.8:1 on white
  inkSecondary: "#475569", // 7.6:1 on white
  inkMuted: "#64748b", // 4.8:1 on white
  accent: "#1e3a5f", // deep navy: text, icons, focus, active nav (11.5:1)
  accentFill: "#1e3a5f", // primary button fill, white text 11.5:1
  accentFillHover: "#16304f",
  accentSoft: "#e8eef6", // selected/active background
  success: "#15803d", // Allow (white text 5.0:1)
  successSoft: "#dcfce7",
  warning: "#b45309", // Check (white text 5.0:1)
  warningSoft: "#fef3c7",
  error: "#b91c1c", // blocked, offline, errors (white text 6.5:1)
  errorSoft: "#fee2e2",
};

/** Sidebar colours, used by AppShell. */
export const SIDEBAR = {
  bg: TOKENS.surface,
  text: TOKENS.inkSecondary,
  muted: TOKENS.inkMuted,
  hover: TOKENS.hover,
  active: TOKENS.accentSoft,
  activeText: TOKENS.accent,
  accent: TOKENS.accent,
  line: TOKENS.line,
};

/**
 * Chart chrome for Recharts. Series colours are muted institutional blues and slate (in stack
 * order), kept well apart from the green/amber/red status colours.
 */
export const CHART = {
  series: { registered: "#1e3a5f", visitor: "#5b86b5", unknown: "#a3b3c6" },
  single: "#1e3a5f",
  axis: TOKENS.inkSecondary,
  grid: TOKENS.line,
  baseline: TOKENS.lineStrong,
  text: TOKENS.ink,
  cursor: alpha(TOKENS.accent, 0.05),
};

export const PLATE_FONT =
  "'JetBrains Mono Variable', 'JetBrains Mono', Consolas, 'Roboto Mono', ui-monospace, monospace";

const icon = (component: typeof Info) => createElement(component, { size: 20, strokeWidth: 2 });

const RADIUS = 6;

export const theme = createTheme({
  palette: {
    mode: "light",
    primary: {
      main: TOKENS.accent,
      dark: TOKENS.accentFillHover,
      light: "#3b5b85",
      contrastText: "#ffffff",
    },
    secondary: { main: TOKENS.inkSecondary, contrastText: "#ffffff" },
    success: { main: TOKENS.success, light: TOKENS.successSoft, contrastText: "#ffffff" },
    warning: { main: TOKENS.warning, light: TOKENS.warningSoft, contrastText: "#ffffff" },
    error: { main: TOKENS.error, light: TOKENS.errorSoft, contrastText: "#ffffff" },
    info: { main: TOKENS.accent, contrastText: "#ffffff" },
    text: { primary: TOKENS.ink, secondary: TOKENS.inkSecondary, disabled: "#94a3b8" },
    divider: TOKENS.line,
    background: { default: TOKENS.bg, paper: TOKENS.surface },
    action: {
      hover: TOKENS.hover,
      selected: TOKENS.accentSoft,
      disabledBackground: "#e2e8f0",
    },
  },
  shape: { borderRadius: RADIUS },
  typography: {
    fontFamily: "'Inter Variable', Inter, 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif",
    h4: { fontWeight: 650, letterSpacing: -0.4, fontSize: "1.75rem" },
    h5: { fontWeight: 650, letterSpacing: -0.2, fontSize: "1.25rem" },
    h6: { fontWeight: 600, fontSize: "0.9375rem" },
    subtitle1: { fontWeight: 600, fontSize: "0.9375rem" },
    subtitle2: { fontWeight: 600 },
    body1: { fontSize: "0.9375rem" },
    body2: { fontSize: "0.875rem" },
    button: { textTransform: "none", fontWeight: 600, letterSpacing: 0 },
    overline: { fontWeight: 600, letterSpacing: 0.8, fontSize: "0.6875rem" },
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        body: {
          WebkitFontSmoothing: "antialiased",
          fontFeatureSettings: "'cv11', 'ss01'",
          colorScheme: "light",
        },
        "details > summary": {
          cursor: "pointer",
          color: TOKENS.inkSecondary,
          fontSize: 13,
          fontWeight: 500,
        },
        "*:focus-visible": { outline: `2px solid ${TOKENS.accent}`, outlineOffset: 2 },
        "::selection": { backgroundColor: alpha(TOKENS.accent, 0.18) },
        "*::-webkit-scrollbar": { width: 10, height: 10 },
        "*::-webkit-scrollbar-thumb": {
          backgroundColor: TOKENS.lineStrong,
          borderRadius: RADIUS,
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
      styleOverrides: { root: { borderColor: TOKENS.line, borderRadius: RADIUS } },
    },
    MuiCardContent: {
      styleOverrides: { root: { padding: 16, "&:last-child": { paddingBottom: 16 } } },
    },
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: { borderRadius: 4, paddingInline: 14, gap: 2 },
        sizeSmall: { paddingInline: 10 },
        sizeLarge: { paddingBlock: 10, paddingInline: 20 },
        outlined: {
          borderColor: TOKENS.lineStrong,
          color: TOKENS.ink,
          backgroundColor: TOKENS.surface,
          "&:hover": { borderColor: "#94a3b8", backgroundColor: TOKENS.hover },
        },
      },
    },
    MuiIconButton: { styleOverrides: { root: { borderRadius: 4 } } },
    MuiOutlinedInput: {
      styleOverrides: {
        root: {
          borderRadius: 4,
          backgroundColor: TOKENS.surface,
          "& .MuiOutlinedInput-notchedOutline": { borderColor: TOKENS.lineStrong },
          "&:hover .MuiOutlinedInput-notchedOutline": { borderColor: "#94a3b8" },
        },
      },
    },
    MuiInputLabel: { styleOverrides: { root: { color: TOKENS.inkSecondary } } },
    MuiFormHelperText: { styleOverrides: { root: { marginInline: 2 } } },
    MuiChip: {
      styleOverrides: {
        root: {
          fontWeight: 600,
          borderRadius: 4,
          letterSpacing: 0.2,
          // Status badges: soft tint with dark text (filled) or a tinted outline.
          variants: (
            [
              ["success", TOKENS.success, TOKENS.successSoft],
              ["warning", TOKENS.warning, TOKENS.warningSoft],
              ["error", TOKENS.error, TOKENS.errorSoft],
            ] as const
          ).flatMap(([color, main, soft]) => [
            {
              props: { color, variant: "filled" },
              style: { backgroundColor: soft, color: main, border: `1px solid ${alpha(main, 0.25)}` },
            },
            {
              props: { color, variant: "outlined" },
              style: { borderColor: alpha(main, 0.4), color: main, backgroundColor: TOKENS.surface },
            },
          ]),
        },
        sizeSmall: { height: 22, fontSize: 11.5 },
        outlined: { borderColor: TOKENS.lineStrong },
      },
    },
    MuiTableContainer: {
      styleOverrides: { root: { backgroundColor: TOKENS.surface } },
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
            letterSpacing: 0.6,
            whiteSpace: "nowrap",
            borderBottom: `1px solid ${TOKENS.lineStrong}`,
          },
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: { borderColor: TOKENS.line, fontVariantNumeric: "tabular-nums" },
        sizeSmall: { paddingBlock: 7, paddingInline: 12, fontSize: 13.5 },
      },
    },
    MuiTableRow: {
      styleOverrides: {
        root: {
          "&:last-child td": { borderBottom: 0 },
          "&.MuiTableRow-hover:hover": { backgroundColor: TOKENS.hover },
        },
      },
    },
    MuiTablePagination: {
      styleOverrides: {
        root: { borderTop: `1px solid ${TOKENS.line}`, color: TOKENS.inkSecondary },
        toolbar: { minHeight: 44 },
      },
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
          borderRadius: RADIUS,
          alignItems: "center",
          border: "1px solid",
          variants: (
            [
              ["success", TOKENS.success, TOKENS.successSoft],
              ["info", TOKENS.accent, TOKENS.accentSoft],
              ["warning", TOKENS.warning, TOKENS.warningSoft],
              ["error", TOKENS.error, TOKENS.errorSoft],
            ] as const
          ).map(([severity, colour, soft]) => ({
            props: { severity, variant: "standard" },
            style: {
              borderColor: alpha(colour, 0.3),
              backgroundColor: soft,
              color: TOKENS.ink,
              "& .MuiAlert-icon": { color: colour },
            },
          })),
        },
      },
    },
    MuiDialog: {
      styleOverrides: {
        paper: {
          borderRadius: RADIUS,
          border: `1px solid ${TOKENS.line}`,
          boxShadow: "0 8px 24px rgba(15, 23, 42, 0.12)",
        },
      },
    },
    MuiDialogTitle: {
      styleOverrides: {
        root: { fontWeight: 650, fontSize: "1.0625rem", borderBottom: `1px solid ${TOKENS.line}` },
      },
    },
    MuiDialogContent: { styleOverrides: { root: { paddingTop: "16px !important" } } },
    MuiDialogActions: {
      styleOverrides: {
        root: { padding: "12px 24px", borderTop: `1px solid ${TOKENS.line}`, backgroundColor: TOKENS.bg },
      },
    },
    MuiDrawer: {
      styleOverrides: {
        paper: {
          borderColor: TOKENS.line,
          backgroundColor: TOKENS.surface,
          boxShadow: "-4px 0 16px rgba(15, 23, 42, 0.08)",
        },
      },
    },
    MuiBackdrop: {
      styleOverrides: { root: { "&:not(.MuiBackdrop-invisible)": { backgroundColor: alpha(TOKENS.ink, 0.35) } } },
    },
    MuiMenu: {
      styleOverrides: {
        paper: {
          border: `1px solid ${TOKENS.line}`,
          boxShadow: "0 4px 12px rgba(15, 23, 42, 0.08)",
        },
      },
    },
    MuiPopover: { styleOverrides: { paper: { backgroundImage: "none" } } },
    MuiTooltip: {
      styleOverrides: {
        tooltip: {
          backgroundColor: TOKENS.ink,
          color: "#ffffff",
          fontSize: 12,
          borderRadius: 4,
        },
        arrow: { color: TOKENS.ink },
      },
    },
    MuiListItemButton: {
      styleOverrides: {
        root: {
          borderRadius: 4,
          "&:hover": { backgroundColor: TOKENS.hover },
          "&.Mui-selected": { backgroundColor: TOKENS.accentSoft },
          "&.Mui-selected:hover": { backgroundColor: "#dce6f1" },
        },
      },
    },
    MuiDivider: { styleOverrides: { root: { borderColor: TOKENS.line } } },
    MuiAvatar: {
      styleOverrides: {
        root: { color: "#ffffff", backgroundColor: TOKENS.accent },
      },
    },
  },
});
