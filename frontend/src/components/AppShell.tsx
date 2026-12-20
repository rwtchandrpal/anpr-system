import LogoutIcon from "@mui/icons-material/Logout";
import { AppBar, Box, Button, CircularProgress, Stack, Toolbar, Typography } from "@mui/material";
import { Suspense } from "react";
import { NavLink, Outlet } from "react-router";
import { useLogout, useMe } from "../auth";

const ADMIN_LINKS = [
  { to: "/guard", label: "Guard screen" },
  { to: "/admin/entries", label: "Entries" },
  { to: "/admin/vehicles", label: "Vehicles" },
  { to: "/admin/reports", label: "Reports" },
  { to: "/admin/users", label: "Users" },
  { to: "/admin/settings", label: "Settings" },
  { to: "/admin/audit", label: "Audit" },
];

export default function AppShell() {
  const me = useMe();
  const logout = useLogout();
  const user = me.data;

  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "grey.100" }}>
      <AppBar position="static" color="default" elevation={1}>
        <Toolbar sx={{ gap: 2, flexWrap: "wrap" }}>
          <Typography variant="h6" component="div" sx={{ fontWeight: 700 }}>
            Gate Entry
          </Typography>
          {user?.role === "admin" && (
            <Stack direction="row" spacing={1} component="nav" aria-label="Main">
              {ADMIN_LINKS.map((link) => (
                <Button
                  key={link.to}
                  component={NavLink}
                  to={link.to}
                  sx={{ "&.active": { bgcolor: "action.selected" } }}
                >
                  {link.label}
                </Button>
              ))}
            </Stack>
          )}
          <Box sx={{ flexGrow: 1 }} />
          {user && (
            <Typography variant="body2" color="text.secondary">
              {user.display_name || user.username} ({user.role})
            </Typography>
          )}
          <Button startIcon={<LogoutIcon />} onClick={logout}>
            Log out
          </Button>
        </Toolbar>
      </AppBar>
      <Box component="main" sx={{ p: { xs: 1.5, md: 3 } }}>
        <Suspense fallback={<CircularProgress aria-label="Loading page" />}>
          <Outlet />
        </Suspense>
      </Box>
    </Box>
  );
}
