import { createTheme } from "@mui/material";

// Allow and Check colours are always paired with text and an icon (never colour alone).
export const theme = createTheme({
  palette: {
    success: { main: "#1b7f3b" },
    warning: { main: "#b45309" },
  },
  typography: {
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
  },
});

export const PLATE_FONT = "'Consolas', 'Roboto Mono', ui-monospace, monospace";
