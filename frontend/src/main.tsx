import { CssBaseline, ThemeProvider } from "@mui/material";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode, lazy } from "react";
import { createRoot } from "react-dom/client";
import { Navigate, RouterProvider, createBrowserRouter } from "react-router";
import { ApiError } from "./api";
import { RequireRole } from "./auth";
import AppShell from "./components/AppShell";
import GuardPage from "./pages/GuardPage";
import LoginPage from "./pages/LoginPage";
// Admin pages load on demand, so the guard screen downloads less.
const EntriesPage = lazy(() => import("./pages/admin/EntriesPage"));
const ImportPage = lazy(() => import("./pages/admin/ImportPage"));
const UsersPage = lazy(() => import("./pages/admin/UsersPage"));
const VehiclesPage = lazy(() => import("./pages/admin/VehiclesPage"));
const ReportsPage = lazy(() => import("./pages/admin/ReportsPage"));
const SettingsPage = lazy(() => import("./pages/admin/SettingsPage"));
const AuditPage = lazy(() => import("./pages/admin/AuditPage"));
import "@fontsource-variable/inter";
import "@fontsource-variable/jetbrains-mono";
import { theme } from "./theme";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Don't retry client errors (401, 403, 404); retry server/network errors twice.
      retry: (count, error) =>
        !(error instanceof ApiError && error.status >= 400 && error.status < 500) && count < 2,
    },
  },
});

// A session that ends (logout elsewhere, deactivation, expiry) sends the user to /login.
queryClient.getQueryCache().subscribe((event) => {
  const error = event.query.state.error;
  if (error instanceof ApiError && error.status === 401 && event.query.queryKey[0] !== "me") {
    queryClient.setQueryData(["me"], null);
  }
});

const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  {
    path: "/guard",
    element: (
      <RequireRole roles={["guard", "admin"]}>
        <AppShell />
      </RequireRole>
    ),
    children: [{ index: true, element: <GuardPage /> }],
  },
  {
    path: "/admin",
    element: (
      <RequireRole roles={["admin"]}>
        <AppShell />
      </RequireRole>
    ),
    children: [
      { index: true, element: <Navigate to="/admin/entries" replace /> },
      { path: "entries", element: <EntriesPage /> },
      { path: "vehicles", element: <VehiclesPage /> },
      { path: "vehicles/import", element: <ImportPage /> },
      { path: "users", element: <UsersPage /> },
      { path: "reports", element: <ReportsPage /> },
      { path: "settings", element: <SettingsPage /> },
      { path: "audit", element: <AuditPage /> },
    ],
  },
  { path: "*", element: <Navigate to="/login" replace /> },
]);

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </ThemeProvider>
  </StrictMode>,
);
