"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, RefreshCw } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthContext";
import { apiFetch } from "@/lib/api";
import { flushOfflineQueue, listOfflineQueue, OfflineTransaction } from "@/lib/offlineDb";

interface ConflictRecord {
  id: string;
  entity_type: string;
  patient_regional_id: string | null;
  local_version: number;
  central_version: number;
  local_payload: Record<string, unknown>;
  central_payload: Record<string, unknown>;
  resolution_status: string;
  detected_at: string;
}

interface SyncStatus {
  pending_queue: number;
  pending_conflicts: number;
  recent_logs: {
    id: string;
    direction: string;
    records_processed: number;
    records_succeeded: number;
    records_conflicted: number;
    status: string;
    started_at: string;
  }[];
}

export default function SyncPage() {
  const { notify, hasPermission } = useAuth();
  const [offlineItems, setOfflineItems] = useState<OfflineTransaction[]>([]);
  const [syncStatus, setSyncStatus] = useState<SyncStatus | null>(null);
  const [conflicts, setConflicts] = useState<ConflictRecord[]>([]);

  const loadAll = async () => {
    setOfflineItems(await listOfflineQueue());
    try {
      const st = await apiFetch<SyncStatus>("/sync/status");
      setSyncStatus(st);
      if (hasPermission("sync:manage")) {
        setConflicts(await apiFetch<ConflictRecord[]>("/sync/conflicts?status_filter=pending"));
      }
    } catch {
      // ignore if offline
    }
  };

  useEffect(() => {
    void Promise.resolve().then(() => loadAll());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleFlush = async () => {
    const res = await flushOfflineQueue((endpoint, payload) =>
      apiFetch(endpoint, { method: "POST", body: JSON.stringify(payload) })
    );
    notify("info", `Browser queue flush: ${res.synced} synced, ${res.failed} failed.`);
    loadAll();
  };

  const resolveConflict = async (id: string, resolution: "kept_central" | "accepted_local") => {
    try {
      await apiFetch(`/sync/conflicts/${id}/resolve`, {
        method: "POST",
        body: JSON.stringify({ resolution, resolution_notes: "Resolved via Regional Sync Center" }),
      });
      notify("success", `Conflict resolved (${resolution}).`);
      loadAll();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to resolve conflict");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold text-[#1F2937]">Synchronization & Conflict Center</h2>
            <p className="text-sm text-[#64748B]">
              Monitor IndexedDB offline queue, hospital-to-central sync batches, and conflicting clinical records.
            </p>
          </div>
          <button
            onClick={handleFlush}
            className="inline-flex items-center gap-2 px-4 py-2 bg-[#2563EB] text-white text-xs font-medium rounded-lg"
          >
            <RefreshCw className="w-4 h-4" /> Sync Offline Queue ({offlineItems.length})
          </button>
        </div>

        {/* Browser Offline Queue */}
        <div className="bg-white border border-[#E5E7EB] rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-bold text-[#1F2937]">Browser IndexedDB Offline Queue ({offlineItems.length})</h3>
          {offlineItems.length === 0 ? (
            <p className="text-xs text-[#16A34A] flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4" /> All browser-queued transactions are synchronized.
            </p>
          ) : (
            offlineItems.map((it) => (
              <div key={it.id} className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs flex justify-between">
                <div>
                  <strong>{it.entity_type.toUpperCase()}</strong> • {it.idempotency_key}
                </div>
                <span className="text-[#F59E0B] font-medium">{it.status}</span>
              </div>
            ))
          )}
        </div>

        {/* Conflicts */}
        {hasPermission("sync:manage") && (
          <div className="bg-white border border-[#E5E7EB] rounded-xl p-5 space-y-3">
            <h3 className="text-sm font-bold text-[#1F2937] flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-[#DC2626]" />
              Pending Record Conflicts ({conflicts.length})
            </h3>
            {conflicts.length === 0 ? (
              <p className="text-xs text-[#64748B]">No unresolved record conflicts.</p>
            ) : (
              conflicts.map((c) => (
                <div key={c.id} className="p-4 rounded-lg bg-[#F7FAFC] border border-[#E5E7EB] space-y-3 text-xs">
                  <div className="flex justify-between font-semibold">
                    <span>
                      {c.entity_type.toUpperCase()} • {c.patient_regional_id}
                    </span>
                    <span className="text-[#DC2626]">
                      Local v{c.local_version} vs Central v{c.central_version}
                    </span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    <pre className="p-2 bg-white border border-[#E5E7EB] rounded overflow-x-auto">
                      Local: {JSON.stringify(c.local_payload, null, 2)}
                    </pre>
                    <pre className="p-2 bg-white border border-[#E5E7EB] rounded overflow-x-auto">
                      Central: {JSON.stringify(c.central_payload, null, 2)}
                    </pre>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => resolveConflict(c.id, "kept_central")}
                      className="px-3 py-1.5 bg-[#0D9488] text-white rounded font-medium"
                    >
                      Keep Central Version
                    </button>
                    <button
                      onClick={() => resolveConflict(c.id, "accepted_local")}
                      className="px-3 py-1.5 bg-[#2563EB] text-white rounded font-medium"
                    >
                      Accept Local Update
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {/* Recent Sync Logs */}
        <div className="bg-white border border-[#E5E7EB] rounded-xl overflow-hidden">
          <div className="px-5 py-3 border-b border-[#E5E7EB] text-sm font-bold">Recent Synchronization Logs</div>
          <table className="w-full text-sm text-left">
            <thead className="bg-[#F7FAFC] border-b border-[#E5E7EB] text-xs uppercase text-[#64748B]">
              <tr>
                <th className="px-4 py-3">Direction</th>
                <th className="px-4 py-3">Processed</th>
                <th className="px-4 py-3">Succeeded</th>
                <th className="px-4 py-3">Conflicted</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E7EB]">
              {(syncStatus?.recent_logs || []).map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-3 uppercase text-xs font-semibold">{l.direction}</td>
                  <td className="px-4 py-3">{l.records_processed}</td>
                  <td className="px-4 py-3 text-[#16A34A]">{l.records_succeeded}</td>
                  <td className="px-4 py-3 text-[#F59E0B]">{l.records_conflicted}</td>
                  <td className="px-4 py-3">{l.status}</td>
                  <td className="px-4 py-3 text-xs text-[#64748B]">{new Date(l.started_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
