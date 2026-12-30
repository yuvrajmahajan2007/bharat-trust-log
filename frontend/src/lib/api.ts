function resolveApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_URL?.trim();
  if (configured) {
    return configured.replace(/\/+$/, "");
  }
  if (process.env.NODE_ENV === "production") {
    return "";
  }
  return "http://localhost:8000/api/v1";
}

export const API_BASE_URL = resolveApiBaseUrl();

export interface HealthResponse {
  status: string;
  app_name: string;
  environment: string;
  database: string;
  timestamp: string;
}

export interface RecordCreatePayload {
  title: string;
  department: string;
  category: string;
  issued_by: string;
  recipient_name?: string;
  summary: string;
  metadata?: Record<string, string>;
  record_action?: "ISSUED" | "AMENDED" | "REVOKED";
  parent_record_number?: string;
  claimed_issue_date?: string;
}

export interface GovernmentRecord {
  id: string;
  record_number: string;
  log_index: number;
  title: string;
  department: string;
  category: string;
  issued_by: string;
  recipient_name: string | null;
  recipient_redacted?: boolean;
  summary: string;
  metadata: Record<string, unknown>;
  document_hash: string;
  previous_hash: string;
  merkle_root_at_issue: string;
  signature_hex: string;
  public_key_hex: string;
  record_action: string;
  version: number;
  parent_record_number: string | null;
  claimed_issue_date?: string | null;
  holder_token?: string | null;
  qr_verification_url?: string | null;
  status: string;
  created_at: string;
}

export interface MerkleProofStep {
  hash: string;
  position: "left" | "right";
}

export interface VerifyResponse {
  verified: boolean;
  verification_status?: "VALID" | "INVALID" | "UNABLE_TO_VERIFY";
  is_revoked?: boolean;
  witness_verified?: boolean;
  witness_checkpoint_seq?: number | null;
  witness_tree_size?: number | null;
  witness_accepted_at?: string | null;
  reason: string;
  integrity_disclaimer: string;
  record: GovernmentRecord | null;
  superseded_by: string | null;
  latest_version_action: string | null;
  current_merkle_root: string;
  signature_valid: boolean;
  merkle_inclusion_valid: boolean;
  chain_link_valid: boolean;
  date_verification_status?: string | null;
  date_discrepancy_days?: number | null;
  date_timestamp_source?: string | null;
  merkle_proof: MerkleProofStep[];
}

export interface IntegrityAlert {
  severity: "HIGH" | "MEDIUM" | "INFO";
  alert_type: string;
  record_number: string | null;
  log_index: number | null;
  claimed_issue_date?: string | null;
  trusted_log_date?: string | null;
  timestamp_source?: string | null;
  discrepancy_days?: number | null;
  message: string;
}

export interface AuditEvent {
  id: string;
  event_type: string;
  record_id: string | null;
  record_number: string | null;
  actor: string;
  details: string;
  merkle_root: string | null;
  created_at: string;
}

export interface CheckpointInfo {
  log_id: string;
  checkpoint_seq: number;
  tree_size: number;
  merkle_root: string;
  timestamp: string;
  checkpoint_hash: string;
  signature_hex: string;
  public_key_hex: string;
}

export interface WitnessCheckpointInfo {
  log_id: string;
  checkpoint_seq: number;
  tree_size: number;
  merkle_root: string;
  timestamp: string;
  checkpoint_hash: string;
  consistency_mode: string;
  accepted_at: string;
  receipt_hash?: string;
  witness_signature_hex?: string;
  witness_public_key_hex?: string;
  witness_key_fingerprint?: string;
}

export interface WitnessAlertInfo {
  severity: string;
  alert_type: string;
  message: string;
  checkpoint_seq: number | null;
  tree_size: number | null;
  created_at: string;
}

export interface DeliveryQueueItem {
  id: string;
  checkpoint_seq: number;
  tree_size: number;
  merkle_root: string;
  delivery_status: "PENDING" | "RETRYING" | "WITNESSED" | "FAILED";
  attempt_count: number;
  max_attempts: number;
  next_retry_at: string | null;
  last_attempt_at: string | null;
  witnessed_at: string | null;
  last_error: string | null;
  created_at: string;
}

export interface MonitorAlertItem {
  id: string;
  alert_type: string;
  affected_target: string;
  severity: string;
  evidence: string;
  detected_at: string;
  status: string;
}

export interface AuditSummary {
  total_records: number;
  total_departments: number;
  current_merkle_root: string;
  latest_record_number: string | null;
  public_key_hex: string;
  authority_key_fingerprint: string;
  witness_key_fingerprint: string | null;
  witness_base_url: string;
  witness_receipt_verified: boolean | null;
  integrity_status: "HEALTHY" | "COMPROMISED";
  witness_status: string;
  witness_health: string;
  witness_last_verified_at: string | null;
  pending_queue_count: number;
  failed_queue_count: number;
  last_successful_delivery_at: string | null;
  latest_authority_checkpoint: CheckpointInfo | null;
  latest_witnessed_checkpoint: WitnessCheckpointInfo | null;
  delivery_queue: DeliveryQueueItem[];
  witness_alerts: WitnessAlertInfo[];
  integrity_alerts: IntegrityAlert[];
  recent_events: AuditEvent[];
}

export interface RecordQrJson {
  record_number: string;
  document_hash: string;
  verification_url: string;
  qr_data_uri: string;
}

const AUTH_TOKEN_STORAGE_KEY = "btl_session_token";

export function setStoredAuthToken(token: string | null): void {
  if (typeof window === "undefined") return;
  try {
    if (token) {
      window.sessionStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token);
    } else {
      window.sessionStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
    }
  } catch {
    // ignore storage errors
  }
}

export function getStoredAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.sessionStorage.getItem(AUTH_TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  if (!API_BASE_URL) {
    throw new Error(
      "NEXT_PUBLIC_API_URL is not configured for production. Set NEXT_PUBLIC_API_URL to your deployed Authority API URL ending with /api/v1."
    );
  }
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const token = getStoredAuthToken();
  const authHeaders: Record<string, string> = token
    ? { Authorization: `Bearer ${token}` }
    : {};

  const res = await fetch(`${API_BASE_URL}${normalizedPath}`, {
    ...options,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders,
      ...(options?.headers || {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    if (res.status === 401 && path !== "/auth/login") {
      setStoredAuthToken(null);
    }
    let detail = `Request failed with status ${res.status}`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) detail = String(errBody.detail);
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }

  return res.json() as Promise<T>;
}

export const api = {
  health: () => apiFetch<HealthResponse>("/health"),
  createRecord: (payload: RecordCreatePayload) =>
    apiFetch<GovernmentRecord>("/records", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listRecords: (params?: { department?: string; category?: string; search?: string }) => {
    const qs = new URLSearchParams();
    if (params?.department) qs.set("department", params.department);
    if (params?.category) qs.set("category", params.category);
    if (params?.search) qs.set("search", params.search);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiFetch<GovernmentRecord[]>(`/records${suffix}`);
  },
  getRecord: (identifier: string) =>
    apiFetch<GovernmentRecord>(`/records/${encodeURIComponent(identifier)}`),
  getProtectedRecord: (identifier: string) =>
    apiFetch<GovernmentRecord>(`/records/department/protected/${encodeURIComponent(identifier)}`),
  getRecordQr: (identifier: string, holderToken?: string) => {
    const tq = holderToken ? `&token=${encodeURIComponent(holderToken)}` : "";
    return apiFetch<RecordQrJson>(`/records/${encodeURIComponent(identifier)}/qr?format=json${tq}`);
  },
  getProofBundle: (identifier: string, holderToken?: string) => {
    const tq = holderToken ? `?token=${encodeURIComponent(holderToken)}` : "";
    return apiFetch<Record<string, unknown>>(`/records/${encodeURIComponent(identifier)}/proof-bundle${tq}`);
  },
  getProofBundleDownloadUrl: (identifier: string, holderToken?: string) => {
    const tq = holderToken ? `&token=${encodeURIComponent(holderToken)}` : "";
    return `${API_BASE_URL}/records/${encodeURIComponent(identifier)}/proof-bundle?download=true${tq}`;
  },
  verifyRecord: (payload: { record_number?: string; document_hash?: string }) =>
    apiFetch<VerifyResponse>("/verify", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getAuditSummary: () => apiFetch<AuditSummary>("/audit/summary"),
  getMonitorAlerts: () => apiFetch<MonitorAlertItem[]>("/monitor/alerts"),
  listAuditEvents: () => apiFetch<AuditEvent[]>("/audit/events"),
  listCheckpoints: () => apiFetch<CheckpointInfo[]>("/checkpoints"),
  getRfc9162Consistency: (firstSize: number, secondSize: number) =>
    apiFetch<{
      algorithm: string;
      log_id: string;
      first_size: number;
      second_size: number;
      first_root: string;
      second_root: string;
      proof: string[];
      subproof_steps: Array<{ step_index: number; node_hash: string; role: string }>;
      verified: boolean;
      status: "VALID" | "INVALID" | "INCOMPLETE";
      first_checkpoint: {
        checkpoint_seq: number;
        log_id: string;
        tree_size: number;
        timestamp: string;
        signature_valid: boolean;
        witnessed: boolean;
      } | null;
      second_checkpoint: {
        checkpoint_seq: number;
        log_id: string;
        tree_size: number;
        timestamp: string;
        signature_valid: boolean;
        witnessed: boolean;
      } | null;
    }>(`/audit/consistency?first_size=${firstSize}&second_size=${secondSize}`),
  verifyRfc9162Consistency: (payload: {
    first_size: number;
    second_size: number;
    first_root: string;
    second_root: string;
    proof: string[];
    log_id?: string;
    expected_log_id?: string;
    first_checkpoint_seq?: number;
    second_checkpoint_seq?: number;
  }) =>
    apiFetch<{ verified: boolean; status: "VALID" | "INVALID" | "INCOMPLETE"; reason: string }>(
      "/audit/consistency/verify",
      { method: "POST", body: JSON.stringify(payload) }
    ),
  syncCheckpoint: () =>
    apiFetch<{
      authority_checkpoint: CheckpointInfo;
      witness_accepted: boolean;
      delivery_status: string;
      witness_checkpoint: WitnessCheckpointInfo | null;
      witness_error: string | null;
    }>("/checkpoints/sync", { method: "POST" }),
  retryQueue: () =>
    apiFetch<{
      attempted: number;
      witnessed: number;
      pending_remaining: number;
    }>("/checkpoints/retry", { method: "POST" }),
  demoStatus: () =>
    apiFetch<{
      environment: string;
      reset_allowed: boolean;
      records_count: number;
      checkpoints_count: number;
      queue_count: number;
      synthetic_data_only: boolean;
    }>("/demo/status"),
  demoReset: () =>
    apiFetch<{
      status: string;
      new_log_id: string;
      backup_file: string;
      witness_backup_file: string | null;
      preserved_witness_checkpoints: number;
      backed_up_records: number;
      seeded_records: number;
    }>("/demo/reset", {
      method: "POST",
      body: JSON.stringify({ confirm: "RESET_DEMO_DATA" }),
    }),
  login: (username: string, password: string) =>
    apiFetch<{
      access_token: string;
      token_type: string;
      expires_at: string;
      user: {
        id: string;
        username: string;
        full_name: string;
        department: string;
        role: "ISSUING_OFFICER" | "DEPARTMENT_ADMIN" | "AUDITOR";
        is_active: boolean;
      };
    }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  logout: () => apiFetch<{ status: string }>("/auth/logout", { method: "POST" }),
  me: () =>
    apiFetch<{
      id: string;
      username: string;
      full_name: string;
      department: string;
      role: "ISSUING_OFFICER" | "DEPARTMENT_ADMIN" | "AUDITOR";
      is_active: boolean;
    }>("/auth/me"),
};
