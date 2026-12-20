// Plain-English labels shown to guards and admins.

export const REASONS: Record<string, string> = {
  REGISTERED: "Registered vehicle",
  NOT_REGISTERED: "Not registered: visitor",
  LOW_CONFIDENCE: "Plate not read clearly: check the plate",
  INVALID_FORMAT: "Plate text is not a valid number: check the plate",
  UNREADABLE: "No plate read: check the vehicle",
  BLOCKED: "Blocked vehicle",
  INACTIVE: "Registration is inactive",
  EXPIRED: "Registration has expired",
  SYSTEM_ERROR: "System error: check the vehicle manually",
};

export const OUTCOMES: Record<string, string> = {
  auto_allowed: "Allowed (registered)",
  pending: "Waiting for guard",
  allowed: "Allowed by guard",
  turned_away: "Turned away",
  unresolved: "Not handled",
};

export const reasonText = (reason: string) => REASONS[reason] ?? reason;

const timeFormat = new Intl.DateTimeFormat("en-IN", {
  timeZone: "Asia/Kolkata",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
});
const dateTimeFormat = new Intl.DateTimeFormat("en-IN", {
  timeZone: "Asia/Kolkata",
  dateStyle: "medium",
  timeStyle: "short",
});

export const formatTime = (iso: string) => timeFormat.format(new Date(iso));
export const formatDateTime = (iso: string) => dateTimeFormat.format(new Date(iso));
