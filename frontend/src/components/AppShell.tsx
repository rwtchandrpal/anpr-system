import {
  CarFront,
  ChartColumn,
  Cctv,
  History,
  LogOut,
  Menu as MenuIcon,
  PanelLeftClose,
  PanelLeftOpen,
  ReceiptText,
  Settings,
  Users,
} from "lucide-react";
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
  Tooltip,
  Typography,
  useMediaQuery,
  useTheme,
} from "@mui/material";
import { type ReactNode, Suspense, useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router";
import { useLogout, useMe } from "../auth";
import { PLATE_FONT, SIDEBAR, TOKENS } from "../theme";
import BrandMark from "./BrandMark";
import { TopBarSlotContext } from "./TopBar";

const SIDEBAR_WIDTH = 248;
const RAIL_WIDTH = 76;
/** Browser setting (not personal data): whether the admin sidebar is collapsed. */
const COLLAPSED_KEY = "gate.sidebarCollapsed";

interface Link {
  to: string;
  label: string;
  icon: ReactNode;
}

const ADMIN_NAV: { heading: string; links: Link[] }[] = [
  {
    heading: "Gate",
    links: [{ to: "/guard", label: "Guard screen", icon: <Cctv size={19} strokeWidth={1.9} aria-hidden /> }],
  },
  {
    heading: "Records",
    links: [
      { to: "/admin/entries", label: "Entries", icon: <ReceiptText size={19} strokeWidth={1.9} aria-hidden /> },
      { to: "/admin/vehicles", label: "Vehicles", icon: <CarFront size={19} strokeWidth={1.9} aria-hidden /> },
      { to: "/admin/reports", label: "Reports", icon: <ChartColumn size={19} strokeWidth={1.9} aria-hidden /> },
    ],
  },
  {
    heading: "Administration",
    links: [
      { to: "/admin/users", label: "Users", icon: <Users size={19} strokeWidth={1.9} aria-hidden /> },
      { to: "/admin/settings", label: "Settings", icon: <Settings size={19} strokeWidth={1.9} aria-hidden /> },
      { to: "/admin/audit", label: "Audit log", icon: <History size={19} strokeWidth={1.9} aria-hidden /> },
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

interface SidebarProps {
  onNavigate?: () => void;
  /** Icons only, labels in tooltips. */
  collapsed?: boolean;
  /** The open/close button at the top of the sidebar. */
  onToggle?: () => void;
  /** Words for that button: "Collapse menu", "Expand menu" or "Close menu". */
  toggleLabel?: string;
}

/** The sidebar's open/close button. */
function ToggleButton({
  label,
  open,
  onClick,
}: {
  label: string;
  open: boolean;
  onClick: () => void;
}) {
  return (
    <Tooltip title={label} placement="right">
      <IconButton
        onClick={onClick}
        aria-label={label}
        aria-expanded={open}
        sx={{
          width: 34,
          height: 34,
          color: SIDEBAR.text,
          border: `1px solid ${SIDEBAR.line}`,
          flexShrink: 0,
          "&:hover": { bgcolor: SIDEBAR.hover, color: SIDEBAR.activeText },
        }}
      >
        {open ? <PanelLeftClose size={18} aria-hidden /> : <PanelLeftOpen size={18} aria-hidden />}
      </IconButton>
    </Tooltip>
  );
}

function Sidebar({ onNavigate, collapsed = false, onToggle, toggleLabel }: SidebarProps) {
  return (
    <Box
      sx={{
        height: "100%",
        bgcolor: SIDEBAR.bg,
        color: SIDEBAR.text,
        borderRight: `1px solid ${SIDEBAR.line}`,
        display: "flex",
        flexDirection: "column",
        overflowX: "hidden",
      }}
    >
      {/* Logo with the open/close button beside it (stacked when collapsed). */}
      <Box
        sx={{
          pl: collapsed ? 0 : 2.5,
          pr: collapsed ? 0 : 1.5,
          py: 2,
          minHeight: 64,
          display: "flex",
          flexDirection: collapsed ? "column" : "row",
          alignItems: "center",
          justifyContent: collapsed ? "center" : "space-between",
          gap: 1.5,
          borderBottom: `1px solid ${SIDEBAR.line}`,
        }}
      >
        <BrandMark compact={collapsed} />
        {onToggle && toggleLabel && (
          <ToggleButton label={toggleLabel} open={!collapsed} onClick={onToggle} />
        )}
      </Box>
      <Box
        component="nav"
        aria-label="Main"
        sx={{ flex: 1, overflowY: "auto", overflowX: "hidden", px: 1.5, pb: 2 }}
      >
        {ADMIN_NAV.map((group, index) => (
          <Box key={group.heading} sx={{ mt: 1.5 }}>
            {collapsed ? (
              index > 0 && (
                <Divider sx={{ mx: 1, mb: 1.5 }} />
              )
            ) : (
              <Typography
                variant="overline"
                component="div"
                sx={{ px: 1.5, color: SIDEBAR.muted, lineHeight: 2.4, whiteSpace: "nowrap" }}
              >
                {group.heading}
              </Typography>
            )}
            <List disablePadding>
              {group.links.map((link) => (
                <Tooltip
                  key={link.to}
                  title={collapsed ? link.label : ""}
                  placement="right"
                  disableInteractive
                >
                  <ListItemButton
                    component={NavLink}
                    to={link.to}
                    onClick={onNavigate}
                    aria-label={collapsed ? link.label : undefined}
                    sx={{
                      mb: 0.25,
                      py: 0.75,
                      justifyContent: collapsed ? "center" : "flex-start",
                      color: SIDEBAR.text,
                      "& .MuiListItemIcon-root": { color: SIDEBAR.muted, minWidth: 36 },
                      position: "relative",
                      "&:hover": { bgcolor: SIDEBAR.hover, color: SIDEBAR.activeText },
                      fontWeight: 500,
                      "&.active": {
                        fontWeight: 600,
                        bgcolor: SIDEBAR.active,
                        color: SIDEBAR.activeText,
                        "& .MuiListItemIcon-root": { color: SIDEBAR.accent },
                        "&::before": {
                          content: '""',
                          position: "absolute",
                          left: -12,
                          top: 6,
                          bottom: 6,
                          width: 3,
                          borderRadius: "0 2px 2px 0",
                          bgcolor: SIDEBAR.accent,
                        },
                      },
                    }}
                  >
                    <ListItemIcon sx={collapsed ? { minWidth: "0 !important" } : undefined}>
                      {link.icon}
                    </ListItemIcon>
                    {!collapsed && (
                      <ListItemText
                        primary={link.label}
                        slotProps={{
                          primary: { sx: { fontSize: 14, fontWeight: "inherit", whiteSpace: "nowrap" } },
                        }}
                      />
                    )}
                  </ListItemButton>
                </Tooltip>
              ))}
            </List>
          </Box>
        ))}
      </Box>
      {!collapsed && (
        <Box sx={{ px: 2.5, py: 2, borderTop: `1px solid ${SIDEBAR.line}` }}>
          <Typography sx={{ fontSize: 12, color: SIDEBAR.muted }}>
            The system advises. The guard decides.
          </Typography>
        </Box>
      )}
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
      sx={{
        fontSize: 13,
        color: "text.secondary",
        fontFamily: PLATE_FONT,
        display: { xs: "none", sm: "block" },
      }}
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
  const [slot, setSlot] = useState<HTMLElement | null>(null);
  const [collapsed, setCollapsed] = useState(
    () => window.localStorage.getItem(COLLAPSED_KEY) === "1",
  );
  const toggleSidebar = () =>
    setCollapsed((was) => {
      window.localStorage.setItem(COLLAPSED_KEY, was ? "0" : "1");
      return !was;
    });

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
            sx={{
              width: collapsed ? RAIL_WIDTH : SIDEBAR_WIDTH,
              flexShrink: 0,
              position: "sticky",
              top: 0,
              height: "100vh",
              transition: "width 200ms ease",
              "@media (prefers-reduced-motion: reduce)": { transition: "none" },
            }}
          >
            <Sidebar
              collapsed={collapsed}
              onToggle={toggleSidebar}
              toggleLabel={collapsed ? "Expand menu" : "Collapse menu"}
            />
          </Box>
        ) : (
          <Drawer
            open={mobileOpen}
            onClose={() => setMobileOpen(false)}
            slotProps={{ paper: { sx: { width: SIDEBAR_WIDTH, border: 0 } } }}
          >
            <Sidebar
              onNavigate={() => setMobileOpen(false)}
              onToggle={() => setMobileOpen(false)}
              toggleLabel="Close menu"
            />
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
            bgcolor: TOKENS.surface,
            backgroundImage: "none",
          }}
        >
          <Toolbar sx={{ gap: 2, minHeight: { xs: 56, sm: 60 } }}>
            {isAdmin && !wide && (
              <Tooltip title="Open menu">
                <IconButton
                  edge="start"
                  aria-label="Open menu"
                  aria-expanded={mobileOpen}
                  onClick={() => setMobileOpen(true)}
                  sx={{ border: `1px solid ${TOKENS.lineStrong}`, width: 36, height: 36 }}
                >
                  <MenuIcon size={19} aria-hidden />
                </IconButton>
              </Tooltip>
            )}
            {!isAdmin && <BrandMark />}
            {!isAdmin && <Divider orientation="vertical" flexItem sx={{ my: 2 }} />}
            <Typography sx={{ fontSize: 14, whiteSpace: "nowrap" }} component="div" color="text.secondary">
              {isAdmin && group && (
                <Box component="span" sx={{ display: { xs: "none", sm: "inline" } }}>
                  {group.heading}
                  <Box component="span" sx={{ mx: 1, color: "text.disabled" }}>
                    /
                  </Box>
                </Box>
              )}
              <Box component="span" sx={{ color: "text.primary", fontWeight: 600 }}>
                {title}
              </Box>
            </Typography>
            <Box sx={{ flexGrow: 1 }} />
            <Box ref={setSlot} sx={{ display: "flex", alignItems: "center", gap: 1 }} />
            <Clock />
            {user && (
              <>
                <Button
                  onClick={(e) => setMenuAnchor(e.currentTarget)}
                  aria-label="Account menu"
                  sx={{ color: "text.primary", gap: 1, pl: 0.75, pr: 1.25 }}
                >
                  <Avatar
                    sx={{ width: 30, height: 30, fontSize: 12, fontWeight: 700 }}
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
                      <LogOut size={18} aria-hidden />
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
          sx={{ flex: 1, p: { xs: 2, md: 2.5, lg: 3 }, width: "100%", maxWidth: 1440, mx: "auto" }}
        >
          <Suspense
            fallback={
              <Box sx={{ display: "grid", placeItems: "center", py: 10 }}>
                <CircularProgress aria-label="Loading page" />
              </Box>
            }
          >
            <TopBarSlotContext.Provider value={slot}>
              <Outlet />
            </TopBarSlotContext.Provider>
          </Suspense>
        </Box>
      </Box>
    </Box>
  );
}
