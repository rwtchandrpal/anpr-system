import { CssBaseline, ThemeProvider } from "@mui/material";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Navigate, RouterProvider, createBrowserRouter } from "react-router";
import { ApiError } from "./api";
import { RequireRole } from "./auth";
import AppShell from "./components/AppShell";
import GuardPage from "./pages/GuardPage";
import LoginPage from "./pages/LoginPage";
import EntriesPage from "./pages/admin/EntriesPage";
import ImportPage from "./pages/admin/ImportPage";
import UsersPage from "./pages/admin/UsersPage";
import VehiclesPage from "./pages/admin/VehiclesPage";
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
