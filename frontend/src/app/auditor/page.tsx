"use client";

import { useCallback, useEffect, useState } from "react";
import { Activity, AlertTriangle, Database, GitBranch, Info, KeyRound, RefreshCw, RotateCcw, Server, ShieldAlert, ShieldCheck } from "lucide-react";
import { api, AuditSummary, HealthResponse, MonitorAlertItem } from "@/lib/api";
import { HashPill } from "@/components/HashPill";
import { Rfc9162Inspector } from "@/components/Rfc9162Inspector";
import { CryptographicAttackSimulator } from "@/components/CryptographicAttackSimulator";
import { StatusBadge } from "@/components/StatusBadge";
import { SkeletonBlock } from "@/components/Skeleton";
import { useLanguage } from "@/lib/i18n";
import { useAuth } from "@/lib/auth";

export default function AuditorDashboardPage() {
  const { t } = useLanguage();
  const { user } = useAuth();
  const canOperateCheckpoints = user?.role === "AUDITOR" || user?.role === "DEPARTMENT_ADMIN";
  const isDeptAdmin = user?.role === "DEPARTMENT_ADMIN";
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [summary, setSummary] = useState<AuditSummary | null>(null);
  const [monitorAlerts, setMonitorAlerts] = useState<MonitorAlertItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [retrying, setRetrying] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [confirmReset, setConfirmReset] = useState(false);
  const [syncMessage, setSyncMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAudit = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [h, data] = await Promise.all([api.health(), api.getAuditSummary()]);
      setHealth(h);
      setSummary(data);
      if (canOperateCheckpoints) {
        const saved = await api.getMonitorAlerts().catch(() => []);
        setMonitorAlerts(saved);
      } else {
        setMonitorAlerts([]);
      }
    } catch (err) {
      // Never display ONLINE or HEALTHY from stale data when a service fails
      setHealth(null);
      setSummary(null);
      setError(err instanceof Error ? err.message : "Failed to load system health and audit summary");
    } finally {
      setLoading(false);
    }
  }, [canOperateCheckpoints]);

  const handleDemoReset = async () => {
    setResetting(true);
    setSyncMessage(null);
    setError(null);
    try {
      const res = await api.demoReset();
      setConfirmReset(false);
      setSyncMessage(
        `Demo trust epoch reset (${res.new_log_id}, ${res.seeded_records} synthetic records). Preserved ${res.preserved_witness_checkpoints} prior witness checkpoints. Backups: ${res.backup_file}` +
          (res.witness_backup_file ? ` & ${res.witness_backup_file}` : "")
      );
      await loadAudit();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo reset failed");
    } finally {
      setResetting(false);
    }
  };

  const handleSyncCheckpoint = async () => {
    setSyncing(true);
    setSyncMessage(null);
    setError(null);
    try {
      const res = await api.syncCheckpoint();
      if (res.witness_accepted) {
        setSyncMessage(
          `Checkpoint #${res.authority_checkpoint.checkpoint_seq} (tree_size=${res.authority_checkpoint.tree_size}) signed and accepted by independent witness.`
        );
      } else {
        setError(res.witness_error || "Witness did not accept checkpoint.");
      }
      await loadAudit();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Checkpoint sync failed");
    } finally {
      setSyncing(false);
    }
  };

  const handleRetryQueue = async () => {
    setRetrying(true);
    setSyncMessage(null);
    setError(null);
    try {
      const res = await api.retryQueue();
      setSyncMessage(
        `Retry pass complete: ${res.witnessed}/${res.attempted} delivered. Pending remaining: ${res.pending_remaining}.`
      );
      await loadAudit();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Queue retry failed");
    } finally {
      setRetrying(false);
    }
  };

  useEffect(() => {
    loadAudit();
  }, [loadAudit]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8 animate-fade-in-up">
      <div className="flex flex-col gap-3 border-b border-slate-200 pb-6 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-teal-600">
            <Activity className="h-4 w-4" />
            {t.auditorBadge}
          </div>
          <h1 className="mt-1 text-2xl font-bold text-[#0A2540] sm:text-3xl">
            {t.auditorTitle}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            {t.auditorSub}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {canOperateCheckpoints && (
            <>
              <button
                type="button"
                onClick={handleSyncCheckpoint}
                disabled={syncing}
                className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-500 transition disabled:opacity-60"
              >
                <ShieldCheck className="h-4 w-4" />
                {syncing ? t.auditorSyncingBtn : t.auditorIssueSyncBtn}
              </button>

              <button
                type="button"
                onClick={handleRetryQueue}
                disabled={retrying}
                className="inline-flex items-center gap-2 rounded-xl border border-teal-600 bg-white px-4 py-2.5 text-sm font-semibold text-teal-700 hover:bg-teal-50 transition disabled:opacity-60"
              >
                <RefreshCw className={`h-4 w-4 ${retrying ? "animate-spin" : ""}`} />
                {retrying ? t.auditorRetryingBtn : t.retryQueueBtn}
              </button>
            </>
          )}

          <button
            type="button"
            onClick={loadAudit}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-[#0A2540] hover:bg-slate-50 transition"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            {t.refreshBtn}
          </button>
        </div>
      </div>

      {syncMessage && (
        <div className="mt-6 rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-sm text-teal-800">
          {syncMessage}
        </div>
      )}

      {error && (
        <div className="mt-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* System Health & Reliability Section */}
      <div className="sovereign-card mt-6 rounded-2xl p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2 text-sm font-bold text-[#0A2540]">
            <Server className="h-4 w-4 text-teal-600" />
            {t.systemHealthTitle}
          </div>
          {loading && !health ? (
            <SkeletonBlock className="h-5 w-32 rounded-full" />
          ) : (
            <StatusBadge
              status={health?.status === "healthy" ? t.authorityOnlineBadge : t.authorityUnavailableBadge}
              variant={health?.status === "healthy" ? "teal" : "red"}
            />
          )}
        </div>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
          <div className="sovereign-well rounded-xl p-3">
            <div className="text-slate-500 font-semibold">{t.authorityApiLabel}</div>
            <div className="mt-1 font-bold text-[#0A2540]">
              {loading && !health ? (
                <SkeletonBlock className="h-4 w-20" />
              ) : health ? (
                health.status.toUpperCase()
              ) : (
                "UNREACHABLE"
              )}
            </div>
          </div>
          <div className="sovereign-well rounded-xl p-3">
            <div className="text-slate-500 font-semibold flex items-center gap-1">
              <Database className="h-3.5 w-3.5" /> {t.dbConnectivityLabel}
            </div>
            <div className="mt-1 font-bold text-[#0A2540]">
              {loading && !health ? (
                <SkeletonBlock className="h-4 w-24" />
              ) : health ? (
                health.database.toUpperCase()
              ) : (
                "DISCONNECTED"
              )}
            </div>
          </div>
          <div className="sovereign-well rounded-xl p-3">
            <div className="text-slate-500 font-semibold">{t.witnessConnectivityLabel}</div>
            <div className="mt-1 font-bold text-[#0A2540]">
              {loading && !summary ? (
                <SkeletonBlock className="h-4 w-20" />
              ) : summary ? (
                summary.witness_health
              ) : (
                "UNREACHABLE"
              )}
            </div>
          </div>
          <div className="sovereign-well rounded-xl p-3">
            <div className="text-slate-500 font-semibold">{t.receiptVerificationLabel}</div>
            <div className="mt-1 font-bold text-[#0A2540]">
              {loading && !summary ? (
                <SkeletonBlock className="h-4 w-20" />
              ) : summary?.witness_receipt_verified === true ? (
                "VERIFIED"
              ) : summary?.witness_receipt_verified === false ? (
                "INVALID"
              ) : (
                "UNVERIFIED"
              )}
            </div>
          </div>
        </div>
      </div>

      {summary && (
        <>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="text-xs font-semibold uppercase text-slate-500">
                {t.totalAnchoredRecordsLabel}
              </div>
              <div className="mt-2 text-3xl font-bold text-[#0A2540]">
                {summary.total_records}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="text-xs font-semibold uppercase text-slate-500">
                {t.activeDepartmentsLabel}
              </div>
              <div className="mt-2 text-3xl font-bold text-[#0A2540]">
                {summary.total_departments}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="text-xs font-semibold uppercase text-slate-500">
                {t.pendingFailedQueueLabel}
              </div>
              <div className="mt-2 flex items-baseline gap-2">
                <span className="text-3xl font-bold text-[#0A2540]">
                  {summary.pending_queue_count}
                </span>
                <span className="text-xs font-semibold text-rose-600">
                  ({summary.failed_queue_count} {t.failedCountSuffix})
                </span>
              </div>
              <div className="mt-1 text-[11px] text-slate-500">
                {summary.last_successful_delivery_at
                  ? `${t.lastSyncedPrefix} ${new Date(summary.last_successful_delivery_at).toLocaleString()}`
                  : t.noDeliveriesYet}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="text-xs font-semibold uppercase text-slate-500">
                {t.logIntegrityLabel}
              </div>
              <div className="mt-2 flex items-center gap-2">
                {summary.integrity_status === "HEALTHY" ? (
                  <ShieldCheck className="h-6 w-6 text-teal-600" />
                ) : (
                  <ShieldAlert className="h-6 w-6 text-rose-600" />
                )}
                <span
                  className={`text-xl font-bold ${
                    summary.integrity_status === "HEALTHY"
                      ? "text-teal-700"
                      : "text-rose-700"
                  }`}
                >
                  {summary.integrity_status}
                </span>
              </div>
            </div>
          </div>

          {/* Witness Identity & Endpoint Telemetry */}
          <div className="mt-6 grid gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:grid-cols-3 text-xs">
            <div>
              <div className="font-semibold uppercase text-slate-500">{t.authKeyFingerprintLabel}</div>
              <div className="mt-1 font-mono font-bold text-[#0A2540] break-all">
                {summary.authority_key_fingerprint}
              </div>
            </div>
            <div>
              <div className="font-semibold uppercase text-slate-500">{t.witnessKeyFingerprintLabel}</div>
              <div className="mt-1 font-mono font-bold text-teal-700 break-all">
                {summary.witness_key_fingerprint || "Not Configured / Unknown"}
              </div>
            </div>
            <div>
              <div className="font-semibold uppercase text-slate-500">{t.configuredWitnessUrlLabel}</div>
              <div className="mt-1 font-mono text-slate-700 break-all">
                {summary.witness_base_url}
              </div>
            </div>
          </div>

          {/* Witness Transparency Disclosure */}
          <div className="mt-4 flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50/80 p-4 text-xs text-amber-900">
            <Info className="h-4 w-4 shrink-0 text-amber-700 mt-0.5" />
            <div className="space-y-1">
              <div>
                <span className="font-bold">{t.witnessStatusLabel} ({summary.witness_health}):</span>{" "}
                {summary.witness_status}
              </div>
              {summary.witness_last_verified_at && (
                <div>
                  <span className="font-semibold">{t.lastWitnessVerifiedLabel}</span>{" "}
                  {new Date(summary.witness_last_verified_at).toLocaleString()}
                </div>
              )}
            </div>
          </div>

          {/* Checkpoint Comparison */}
          <div className="mt-6 grid gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center justify-between">
                <span className="text-sm font-bold text-[#0A2540]">
                  {t.latestAuthCpTitle}
                </span>
                <StatusBadge
                  status={
                    summary.latest_authority_checkpoint
                      ? `Seq #${summary.latest_authority_checkpoint.checkpoint_seq}`
                      : "None"
                  }
                  variant="navy"
                />
              </div>
              {summary.latest_authority_checkpoint ? (
                <div className="mt-3 space-y-2 text-xs text-slate-600">
                  <div className="flex flex-wrap items-center gap-2">
                    <span>
                      <strong>{t.treeSizeLabel}</strong> {summary.latest_authority_checkpoint.tree_size}
                    </span>
                    {(!summary.latest_witnessed_checkpoint ||
                      summary.latest_authority_checkpoint.checkpoint_seq >
                        summary.latest_witnessed_checkpoint.checkpoint_seq) && (
                      <StatusBadge status="PENDING WITNESS" variant="amber" />
                    )}
                  </div>
                  <div>
                    <strong>{t.timestampLabel}</strong>{" "}
                    {new Date(summary.latest_authority_checkpoint.timestamp).toLocaleString()}
                  </div>
                  <HashPill
                    label="Merkle Root"
                    value={summary.latest_authority_checkpoint.merkle_root}
                  />
                </div>
              ) : (
                <p className="mt-3 text-xs text-slate-500">
                  {t.noAuthCpYet}
                </p>
              )}
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center justify-between">
                <span className="text-sm font-bold text-[#0A2540]">
                  {t.latestWitnessCpTitle}
                </span>
                <StatusBadge
                  status={summary.witness_health}
                  variant={summary.witness_health === "ONLINE" ? "teal" : "red"}
                />
              </div>
              {summary.latest_witnessed_checkpoint ? (
                <div className="mt-3 space-y-2 text-xs text-slate-600">
                  <div className="flex flex-wrap items-center gap-2">
                    <span>
                      <strong>Seq #{summary.latest_witnessed_checkpoint.checkpoint_seq}</strong> •{" "}
                      <strong>{t.treeSizeLabel}</strong> {summary.latest_witnessed_checkpoint.tree_size} •{" "}
                      <span className="font-mono">
                        {summary.latest_witnessed_checkpoint.consistency_mode}
                      </span>
                    </span>
                    <StatusBadge
                      status={
                        summary.witness_receipt_verified === true
                          ? "RECEIPT VERIFIED"
                          : summary.witness_receipt_verified === false
                          ? "RECEIPT INVALID"
                          : "UNVERIFIED"
                      }
                      variant={
                        summary.witness_receipt_verified === true
                          ? "teal"
                          : summary.witness_receipt_verified === false
                          ? "red"
                          : "amber"
                      }
                    />
                  </div>
                  <div>
                    <strong>{t.acceptedAtLabel}</strong>{" "}
                    {new Date(summary.latest_witnessed_checkpoint.accepted_at).toLocaleString()}
                  </div>
                  <HashPill
                    label="Witnessed Root"
                    value={summary.latest_witnessed_checkpoint.merkle_root}
                  />
                </div>
              ) : (
                <p className="mt-3 text-xs text-rose-700 font-medium">
                  {summary.witness_health === "UNREACHABLE"
                    ? t.witnessOfflineMsg
                    : t.noWitnessCpYet}
                </p>
              )}
            </div>
          </div>

          {/* Witness Alerts */}
          {summary.witness_alerts.length > 0 && (
            <div className="mt-6 rounded-2xl border border-amber-300 bg-amber-50 p-5 shadow-sm">
              <div className="flex items-center gap-2 text-sm font-bold text-amber-900">
                <AlertTriangle className="h-5 w-5 text-amber-600" />
                {t.witnessAlertsTitle} ({summary.witness_alerts.length})
              </div>
              <div className="mt-3 space-y-2">
                {summary.witness_alerts.map((wa, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-amber-200 bg-white px-4 py-2.5 text-xs text-amber-950"
                  >
                    <span className="font-mono font-bold">[{wa.alert_type}]</span> {wa.message}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Saved Automatic Monitor Alerts (Auditor / Department Admin) */}
          {canOperateCheckpoints && (
            <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2 text-sm font-bold text-[#0A2540]">
                  <ShieldAlert className="h-4 w-4 text-teal-600" />
                  {t.monitorAlertsTitle} ({monitorAlerts.length})
                </div>
              </div>
              {monitorAlerts.length === 0 ? (
                <p className="mt-3 text-xs text-slate-500">{t.monitorAlertsEmpty}</p>
              ) : (
                <div className="mt-3 overflow-x-auto">
                  <table className="min-w-full divide-y divide-slate-200 text-xs">
                    <thead className="bg-slate-50 text-left font-semibold uppercase text-slate-500">
                      <tr>
                        <th className="px-3 py-2">{t.colEvent}</th>
                        <th className="px-3 py-2">{t.monitorColTarget}</th>
                        <th className="px-3 py-2">{t.monitorColEvidence}</th>
                        <th className="px-3 py-2">{t.monitorColStatus}</th>
                        <th className="px-3 py-2">{t.monitorColDetectedAt}</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {monitorAlerts.map((ma) => (
                        <tr key={ma.id}>
                          <td className="px-3 py-2 font-mono font-bold text-rose-700">{ma.alert_type}</td>
                          <td className="px-3 py-2 font-mono text-[#0A2540]">{ma.affected_target}</td>
                          <td className="px-3 py-2 text-slate-700 max-w-md">{ma.evidence}</td>
                          <td className="px-3 py-2">
                            <StatusBadge status={ma.status} variant={ma.status === "OPEN" ? "red" : "teal"} />
                          </td>
                          <td className="px-3 py-2 whitespace-nowrap text-slate-500">
                            {new Date(ma.detected_at).toLocaleString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* Tampering / Inconsistency Alerts */}
          {summary.integrity_alerts.length > 0 && (
            <div className="mt-6 rounded-2xl border border-rose-300 bg-rose-50 p-5 shadow-sm">
              <div className="flex items-center gap-2 text-sm font-bold text-rose-800">
                <AlertTriangle className="h-5 w-5 text-rose-600" />
                {t.integrityAlertsTitle} ({summary.integrity_alerts.length})
              </div>
              <div className="mt-3 space-y-2">
                {summary.integrity_alerts.map((alert, i) => (
                  <div
                    key={i}
                    className={`rounded-xl border bg-white px-4 py-2.5 text-xs ${
                      alert.severity === "MEDIUM"
                        ? "border-amber-200 text-amber-950"
                        : "border-rose-200 text-rose-900"
                    }`}
                  >
                    <div>
                      <span className="font-mono font-bold">[{alert.severity} • {alert.alert_type}]</span>{" "}
                      {alert.message}
                    </div>
                    {alert.alert_type === "CLAIMED_ISSUE_DATE_PRECEDES_LOG_DATE" && (
                      <div className="mt-1.5 flex flex-wrap gap-3 font-mono text-[11px] text-amber-800">
                        {alert.claimed_issue_date && <span>Claimed: {alert.claimed_issue_date}</span>}
                        {alert.trusted_log_date && <span>Trusted Log Date: {alert.trusted_log_date}</span>}
                        {typeof alert.discrepancy_days === "number" && (
                          <span>Discrepancy: {alert.discrepancy_days}d</span>
                        )}
                        {alert.timestamp_source && <span>Source: {alert.timestamp_source}</span>}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="mt-6 grid gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center gap-2 text-sm font-bold text-[#0A2540]">
                <GitBranch className="h-4 w-4 text-teal-600" />
                {t.currentMerkleRootCardTitle}
              </div>
              <div className="mt-3">
                <HashPill value={summary.current_merkle_root} truncate={false} />
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center gap-2 text-sm font-bold text-[#0A2540]">
                <KeyRound className="h-4 w-4 text-teal-600" />
                {t.authEd25519PubCardTitle}
              </div>
              <div className="mt-3">
                <HashPill value={summary.public_key_hex} truncate={false} />
              </div>
            </div>
          </div>

          <div className="mt-8 rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
            <div className="border-b border-slate-200 px-6 py-4 flex items-center justify-between">
              <h2 className="text-base font-bold text-[#0A2540]">
                {t.deliveryQueueTitle}
              </h2>
              <span className="text-xs font-semibold text-slate-500">
                {t.queueCountPrefix} {summary.pending_queue_count}
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-6 py-3">{t.colSeq}</th>
                    <th className="px-6 py-3">{t.colTreeSize}</th>
                    <th className="px-6 py-3">{t.colStatus}</th>
                    <th className="px-6 py-3">{t.colAttempts}</th>
                    <th className="px-6 py-3">{t.colLastAttempt}</th>
                    <th className="px-6 py-3">{t.colLastError}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {summary.delivery_queue.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-6 py-6 text-center text-slate-500">
                        {t.noQueueItems}
                      </td>
                    </tr>
                  ) : (
                    summary.delivery_queue.map((q) => (
                      <tr key={q.id} className="hover:bg-slate-50/80">
                        <td className="px-6 py-3 font-mono text-xs font-bold text-[#0A2540]">
                          #{q.checkpoint_seq}
                        </td>
                        <td className="px-6 py-3 text-xs">{q.tree_size}</td>
                        <td className="px-6 py-3">
                          <StatusBadge
                            status={q.delivery_status}
                            variant={
                              q.delivery_status === "WITNESSED"
                                ? "teal"
                                : q.delivery_status === "FAILED"
                                ? "red"
                                : "amber"
                            }
                          />
                        </td>
                        <td className="px-6 py-3 font-mono text-xs">
                          {q.attempt_count}/{q.max_attempts}
                        </td>
                        <td className="px-6 py-3 text-xs text-slate-600">
                          {q.witnessed_at
                            ? `Witnessed ${new Date(q.witnessed_at).toLocaleString()}`
                            : q.last_attempt_at
                            ? `Attempted ${new Date(q.last_attempt_at).toLocaleString()}`
                            : "Queued"}
                        </td>
                        <td
                          className={`px-6 py-3 text-xs max-w-xs truncate ${
                            q.last_error ? "text-rose-700 font-medium" : "text-slate-400"
                          }`}
                        >
                          {q.last_error || "—"}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          <div className="mt-8 rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
            <div className="border-b border-slate-200 px-6 py-4">
              <h2 className="text-base font-bold text-[#0A2540]">
                {t.auditStreamTitle}
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-6 py-3">{t.colEvent}</th>
                    <th className="px-6 py-3">{t.colRecord}</th>
                    <th className="px-6 py-3">{t.colActor}</th>
                    <th className="px-6 py-3">{t.colDetails}</th>
                    <th className="px-6 py-3">{t.colTimestamp}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {summary.recent_events.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-6 py-8 text-center text-slate-500">
                        {t.noAuditEvents}
                      </td>
                    </tr>
                  ) : (
                    summary.recent_events.map((ev) => (
                      <tr key={ev.id} className="hover:bg-slate-50/80">
                        <td className="px-6 py-3.5 whitespace-nowrap">
                          <StatusBadge
                            status={ev.event_type}
                            variant={
                              ev.event_type === "VERIFICATION_FAILED" ? "red" : "teal"
                            }
                          />
                        </td>
                        <td className="px-6 py-3.5 whitespace-nowrap font-mono text-xs font-semibold text-[#0A2540]">
                          {ev.record_number || "—"}
                        </td>
                        <td className="px-6 py-3.5 text-slate-700">{ev.actor}</td>
                        <td className="px-6 py-3.5 text-slate-600 max-w-md">{ev.details}</td>
                        <td className="px-6 py-3.5 whitespace-nowrap text-xs text-slate-500">
                          {new Date(ev.created_at).toLocaleString()}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
          {/* Interactive RFC 9162 Consistency Inspector */}
          <Rfc9162Inspector
            totalRecords={summary.total_records}
            activeLogId={summary.latest_authority_checkpoint?.log_id}
          />

          {/* Read-Only Cryptographic Attack Simulator (Dry-Run) */}
          <CryptographicAttackSimulator
            latestRecordNumber={summary.latest_record_number}
            latestCheckpoint={summary.latest_authority_checkpoint}
          />

          {/* Safe Demonstration Data Management (Department Admin only) */}
          {isDeptAdmin && (
          <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h2 className="text-base font-bold text-[#0A2540]">
                  {t.demoMgmtTitle}
                </h2>
                <p className="mt-1 text-xs text-slate-600">
                  {t.demoMgmtDesc}
                </p>
              </div>
              {!confirmReset ? (
                <button
                  type="button"
                  onClick={() => setConfirmReset(true)}
                  className="inline-flex items-center gap-2 rounded-xl border border-amber-400 bg-amber-50 px-4 py-2 text-xs font-semibold text-amber-900 hover:bg-amber-100 transition"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  {t.resetDemoBtn}
                </button>
              ) : (
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleDemoReset}
                    disabled={resetting}
                    className="rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-500 disabled:opacity-60"
                  >
                    {resetting ? t.resettingDemoBtn : t.confirmResetBtn}
                  </button>
                  <button
                    type="button"
                    onClick={() => setConfirmReset(false)}
                    className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    {t.cancelBtn}
                  </button>
                </div>
              )}
            </div>
          </div>
          )}
        </>
      )}
    </div>
  );
}
