// Small API client. All calls go to relative /api/... and use the session cookie
// (HttpOnly, set by the server). No tokens are kept in the browser.

export type Role = "guard" | "admin";

export interface User {
  id: number;
  username: string;
  display_name: string | null;
  role: Role;
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
}

export interface VehicleSummary {
  id: number;
  plate: string;
  owner_name: string;
  category: string;
  department: string | null;
  status: string;
  block_reason: string | null;
}

export interface Entry {
  id: number;
  captured_at: string;
  source: string;
  camera_id: number | null;
  plate: string | null;
  plate_raw: string | null;
  plate_normalized: string | null;
  plate_auto_corrected: string | null;
  plate_guard_corrected: string | null;
  corrections: string[] | null;
  plate_format: string | null;
  format_valid: boolean | null;
  confidence: number | null;
  entry_type: "registered" | "visitor" | "unknown";
  decision: "allow" | "check";
  decision_reason: string;
  outcome: "auto_allowed" | "pending" | "allowed" | "turned_away" | "unresolved";
  vehicle: VehicleSummary | null;
  suggested_vehicle: VehicleSummary | null;
  purpose_id: number | null;
  purpose_note: string | null;
  resolved_by: number | null;
  resolved_at: string | null;
  has_crop: boolean;
  model_version: string | null;
}

export interface Purpose {
  id: number;
  label: string;
  sort_order: number;
}

export type VehicleStatus = "active" | "inactive" | "blocked";
export type Category = "staff" | "student" | "other";

export interface Vehicle {
  id: number;
  plate: string;
  owner_name: string;
  category: Category;
  department: string | null;
  valid_until: string | null;
  status: VehicleStatus;
  block_reason: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface Page<T> {
  items: T[];
  total: number;
}

export interface ImportRow {
  row: number;
  plate: string | null;
  owner_name: string | null;
  ok: boolean;
  errors: string[];
}

export interface ImportResult {
  dry_run: boolean;
  total_rows: number;
  ok_rows: number;
  error_rows: number;
  imported: number;
  rows: ImportRow[];
}

export interface CameraStatus {
  camera_id: number;
  name: string;
  online: boolean;
  fps: number | null;
  queue_size: number | null;
  last_heartbeat_at: string | null;
}

export interface Health {
  status: "ok" | "degraded";
  db: boolean;
  models: { loaded: boolean; version: string | null; error: string | null };
}

interface ValidationItem {
  loc: (string | number)[];
  msg: string;
}

export class ApiError extends Error {
  readonly status: number;
  /** Messages keyed by request field name, from 422 validation errors. */
  readonly fields: Record<string, string>;

  constructor(status: number, message: string, fields: Record<string, string> = {}) {
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

function toError(status: number, body: unknown): ApiError {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (Array.isArray(detail)) {
    const fields: Record<string, string> = {};
    for (const item of detail as ValidationItem[]) {
      const name = String(item.loc[item.loc.length - 1] ?? "");
      fields[name] = item.msg.replace(/^Value error, /, "");
    }
    const first = Object.values(fields)[0] ?? "Please check the form";
    return new ApiError(status, first, fields);
  }
  if (typeof detail === "string") return new ApiError(status, detail);
  if (status >= 500) return new ApiError(status, "Server error. Try again.");
  return new ApiError(status, `Request failed (${status})`);
}

export async function api<T>(method: string, path: string, body?: unknown): Promise<T> {
  const init: RequestInit = { method, credentials: "same-origin", headers: {} };
  if (body instanceof FormData) {
    init.body = body;
  } else if (body !== undefined) {
    init.body = JSON.stringify(body);
    (init.headers as Record<string, string>)["Content-Type"] = "application/json";
  }
  let response: Response;
  try {
    response = await fetch(`/api${path}`, init);
  } catch {
    throw new ApiError(0, "Cannot reach the server. Check the network.");
  }
  if (response.status === 204) return undefined as T;
  const text = await response.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = null;
  }
  if (!response.ok) throw toError(response.status, data);
  return data as T;
}

export const get = <T,>(path: string) => api<T>("GET", path);
export const post = <T,>(path: string, body?: unknown) => api<T>("POST", path, body);
export const patch = <T,>(path: string, body?: unknown) => api<T>("PATCH", path, body);

export function query(params: Record<string, string | number | null | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== null && value !== undefined && value !== "") search.set(key, String(value));
  }
  const text = search.toString();
  return text ? `?${text}` : "";
}

export const cropUrl = (entry: Pick<Entry, "id">) => `/api/entries/${entry.id}/crop`;

export interface EntryPage extends Page<Entry> {
  match: "all" | "exact" | "partial" | "fuzzy" | "none";
}

export interface AuditItem {
  id: number;
  at: string;
  user_id: number | null;
  username: string | null;
  action: string;
  entity: string | null;
  entity_id: string | null;
  before: Record<string, unknown> | null;
  after: Record<string, unknown> | null;
  ip: string | null;
}

export interface EntryDetail extends Entry {
  audit: AuditItem[] | null;
}

export interface Settings {
  confidence_threshold: number;
  duplicate_window_seconds: number;
  image_retention_days: number;
  unresolved_after_minutes: number;
}

export interface PurposeAdmin {
  id: number;
  label: string;
  is_active: boolean;
  sort_order: number;
}

export interface Summary {
  total: number;
  by_type: Record<string, number>;
  by_decision: Record<string, number>;
  by_outcome: Record<string, number>;
  by_source: Record<string, number>;
}
export interface DailyRow {
  day: string;
  registered: number;
  visitor: number;
  unknown: number;
  total: number;
}
export interface HourRow {
  hour: number;
  count: number;
}
export interface PurposeRow {
  purpose: string;
  count: number;
}
