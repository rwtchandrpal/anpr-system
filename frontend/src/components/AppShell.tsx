import AssessmentOutlinedIcon from "@mui/icons-material/AssessmentOutlined";
import DirectionsCarOutlinedIcon from "@mui/icons-material/DirectionsCarOutlined";
import HistoryOutlinedIcon from "@mui/icons-material/HistoryOutlined";
import LogoutIcon from "@mui/icons-material/Logout";
import MenuIcon from "@mui/icons-material/Menu";
import PeopleOutlineIcon from "@mui/icons-material/PeopleOutlined";
import ReceiptLongOutlinedIcon from "@mui/icons-material/ReceiptLongOutlined";
import SettingsOutlinedIcon from "@mui/icons-material/SettingsOutlined";
import VideocamOutlinedIcon from "@mui/icons-material/VideocamOutlined";
import {
  AppBar,
  Avatar,
  Box,
  Button,
  CircularProgress,
  Divider,
  Drawer,
  IconButton,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Menu,
  MenuItem,
  Toolbar,
  Typography,
  useMediaQuery,
  useTheme,
} from "@mui/material";
import { type ReactNode, Suspense, useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router";
import { useLogout, useMe } from "../auth";
import { SIDEBAR } from "../theme";
import BrandMark from "./BrandMark";

const SIDEBAR_WIDTH = 248;

interface Link {
  to: string;
  label: string;
  icon: ReactNode;
}

const ADMIN_NAV: { heading: string; links: Link[] }[] = [
  {
    heading: "Gate",
    links: [{ to: "/guard", label: "Guard screen", icon: <VideocamOutlinedIcon /> }],
  },
  {
    heading: "Records",
    links: [
      { to: "/admin/entries", label: "Entries", icon: <ReceiptLongOutlinedIcon /> },
      { to: "/admin/vehicles", label: "Vehicles", icon: <DirectionsCarOutlinedIcon /> },
      { to: "/admin/reports", label: "Reports", icon: <AssessmentOutlinedIcon /> },
    ],
  },
  {
    heading: "Administration",
    links: [
      { to: "/admin/users", label: "Users", icon: <PeopleOutlineIcon /> },
      { to: "/admin/settings", label: "Settings", icon: <SettingsOutlinedIcon /> },
      { to: "/admin/audit", label: "Audit log", icon: <HistoryOutlinedIcon /> },
    ],
  },
];

function initials(name: string) {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");
}

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <Box
      sx={{
        height: "100%",
        bgcolor: SIDEBAR.bg,
        color: SIDEBAR.text,
        display: "flex",
        flexDirection: "column",
      }}
    >
      <Box sx={{ px: 2.5, py: 2.5 }}>
        <BrandMark light />
      </Box>
      <Box component="nav" aria-label="Main" sx={{ flex: 1, overflowY: "auto", px: 1.5, pb: 2 }}>
        {ADMIN_NAV.map((group) => (
          <Box key={group.heading} sx={{ mt: 1.5 }}>
            <Typography
              variant="overline"
              component="div"
              sx={{ px: 1.5, color: SIDEBAR.muted, lineHeight: 2.4 }}
            >
              {group.heading}
            </Typography>
            <List disablePadding>
              {group.links.map((link) => (
                <ListItemButton
                  key={link.to}
                  component={NavLink}
                  to={link.to}
                  onClick={onNavigate}
                  sx={{
                    mb: 0.25,
                    py: 0.9,
                    color: SIDEBAR.text,
                    "&:hover": { bgcolor: SIDEBAR.hover },
                    "& .MuiListItemIcon-root": { color: SIDEBAR.muted, minWidth: 36 },
                    "&.active": {
                      bgcolor: SIDEBAR.active,
                      color: SIDEBAR.activeText,
                      "& .MuiListItemIcon-root": { color: SIDEBAR.accent },
                    },
                  }}
                >
                  <ListItemIcon>{link.icon}</ListItemIcon>
                  <ListItemText
                    primary={link.label}
                    slotProps={{ primary: { sx: { fontSize: 14, fontWeight: 500 } } }}
                  />
                </ListItemButton>
              ))}
            </List>
          </Box>
        ))}
      </Box>
      <Box sx={{ px: 2.5, py: 2, borderTop: "1px solid rgba(255,255,255,0.08)" }}>
        <Typography sx={{ fontSize: 12, color: SIDEBAR.muted }}>
          The system advises. The guard decides.
        </Typography>
      </Box>
    </Box>
  );
}

function Clock() {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 30_000);
    return () => window.clearInterval(timer);
  }, []);
  return (
    <Typography
      sx={{ fontSize: 14, color: "text.secondary", display: { xs: "none", sm: "block" } }}
    >
      {now.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" })}
      {" · "}
      {now.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" })}
    </Typography>
  );
}

export default function AppShell() {
  const me = useMe();
  const logout = useLogout();
  const user = me.data;
  const location = useLocation();
  const theme = useTheme();
  const wide = useMediaQuery(theme.breakpoints.up("lg"));
  const [mobileOpen, setMobileOpen] = useState(false);
  const [menuAnchor, setMenuAnchor] = useState<HTMLElement | null>(null);

  const isAdmin = user?.role === "admin";
  const name = user?.display_name || user?.username || "";
  const group = ADMIN_NAV.find((g) => g.links.some((l) => location.pathname.startsWith(l.to)));
  const current = group?.links.find((link) => location.pathname.startsWith(link.to));
  const title = isAdmin ? (current?.label ?? "") : "Guard screen";

  return (
    <Box sx={{ minHeight: "100vh", display: "flex", bgcolor: "background.default" }}>
      {isAdmin &&
        (wide ? (
          <Box
            component="aside"
            sx={{ width: SIDEBAR_WIDTH, flexShrink: 0, position: "sticky", top: 0, height: "100vh" }}
          >
            <Sidebar />
          </Box>
        ) : (
          <Drawer
            open={mobileOpen}
            onClose={() => setMobileOpen(false)}
            slotProps={{ paper: { sx: { width: SIDEBAR_WIDTH, border: 0 } } }}
          >
            <Sidebar onNavigate={() => setMobileOpen(false)} />
          </Drawer>
        ))}

      <Box sx={{ flex: 1, minWidth: 0, display: "flex", flexDirection: "column" }}>
        <AppBar
          position="sticky"
          color="inherit"
          elevation={0}
          sx={{
            borderBottom: 1,
            borderColor: "divider",
            bgcolor: "rgba(255,255,255,0.85)",
            backdropFilter: "blur(8px)",
          }}
        >
          <Toolbar sx={{ gap: 2, minHeight: { xs: 60, sm: 64 } }}>
            {isAdmin && !wide && (
              <IconButton edge="start" aria-label="Open menu" onClick={() => setMobileOpen(true)}>
                <MenuIcon />
              </IconButton>
            )}
            {!isAdmin && <BrandMark />}
            {!isAdmin && <Divider orientation="vertical" flexItem sx={{ my: 2 }} />}
            <Typography sx={{ fontSize: 14 }} component="div" color="text.secondary">
              {isAdmin && group && (
                <>
                  {group.heading}
                  <Box component="span" sx={{ mx: 1, color: "divider" }}>
                    /
                  </Box>
                </>
              )}
              <Box component="span" sx={{ color: "text.primary", fontWeight: 600 }}>
                {title}
              </Box>
            </Typography>
            <Box sx={{ flexGrow: 1 }} />
            <Clock />
            {user && (
              <>
                <Button
                  onClick={(e) => setMenuAnchor(e.currentTarget)}
                  aria-label="Account menu"
                  sx={{ color: "text.primary", gap: 1, pl: 0.75, pr: 1.25 }}
                >
                  <Avatar
                    sx={{ width: 32, height: 32, fontSize: 13, fontWeight: 700, bgcolor: "primary.main" }}
                  >
                    {initials(name)}
                  </Avatar>
                  <Box sx={{ textAlign: "left", display: { xs: "none", md: "block" } }}>
                    <Typography sx={{ fontSize: 14, fontWeight: 600, lineHeight: 1.2 }}>
                      {name}
                    </Typography>
                    <Typography
                      sx={{ fontSize: 12, color: "text.secondary", textTransform: "capitalize" }}
                    >
                      {user.role}
                    </Typography>
                  </Box>
                </Button>
                <Menu
                  anchorEl={menuAnchor}
                  open={!!menuAnchor}
                  onClose={() => setMenuAnchor(null)}
                  anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
                  transformOrigin={{ vertical: "top", horizontal: "right" }}
                  slotProps={{ paper: { sx: { mt: 1, minWidth: 200, border: 1, borderColor: "divider" } } }}
                >
                  <Box sx={{ px: 2, py: 1 }}>
                    <Typography sx={{ fontWeight: 600 }}>{name}</Typography>
                    <Typography sx={{ fontSize: 13, color: "text.secondary" }}>
                      Signed in as {user.username}
                    </Typography>
                  </Box>
                  <Divider />
                  <MenuItem onClick={logout} sx={{ mt: 0.5 }}>
                    <ListItemIcon>
                      <LogoutIcon fontSize="small" />
                    </ListItemIcon>
                    Log out
                  </MenuItem>
                </Menu>
              </>
            )}
          </Toolbar>
        </AppBar>
        <Box
          component="main"
          sx={{ flex: 1, p: { xs: 2, md: 3, lg: 4 }, width: "100%", maxWidth: 1440, mx: "auto" }}
        >
          <Suspense
            fallback={
              <Box sx={{ display: "grid", placeItems: "center", py: 10 }}>
                <CircularProgress aria-label="Loading page" />
              </Box>
            }
          >
            <Outlet />
          </Suspense>
        </Box>
      </Box>
    </Box>
  );
}
