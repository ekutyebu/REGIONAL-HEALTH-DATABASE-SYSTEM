"use client";

import React, { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthContext";
import { apiFetch } from "@/lib/api";

interface AuditEntry {
  id: string;
  action: string;
  entity_type: string | null;
  entity_id: string | null;
  ip_address: string | null;
  created_at: string;
}

interface AccessEntry {
  id: string;
  patient_regional_id: string;
  access_type: string;
  reason: string | null;
  accessed_at: string;
}

export default function AuditPage() {
  const { hasPermission } = useAuth();
  const [logs, setLogs] = useState<AuditEntry[]>([]);
  const [accessLogs, setAccessLogs] = useState<AccessEntry[]>([]);

  useEffect(() => {
    if (!hasPermission("audit:read")) return;
    apiFetch<AuditEntry[]>("/audit/logs").then(setLogs).catch(() => undefined);
    apiFetch<AccessEntry[]>("/audit/patient-access").then(setAccessLogs).catch(() => undefined);
  }, [hasPermission]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h2 className="text-xl font-bold text-[#1F2937] flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-[#2563EB]" /> Audit & Cross-Hospital Access Logs
          </h2>
          <p className="text-sm text-[#64748B]">Every login, modification, and cross-hospital patient lookup is recorded.</p>
        </div>

        {!hasPermission("audit:read") ? (
          <div className="bg-white border border-[#E5E7EB] rounded-xl p-6 text-sm text-[#DC2626]">
            Access denied: Administrator permissions are required to view audit logs.
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white border border-[#E5E7EB] rounded-xl overflow-hidden">
              <div className="px-5 py-3 border-b border-[#E5E7EB] font-semibold text-sm">System Audit Events</div>
              <div className="divide-y divide-[#E5E7EB] max-h-96 overflow-y-auto text-xs">
                {logs.map((l) => (
                  <div key={l.id} className="px-4 py-2.5 flex justify-between gap-2">
                    <div>
                      <span className="font-semibold text-[#1F2937]">{l.action}</span>
                      <div className="text-[#64748B]">
                        {l.entity_type} {l.entity_id?.slice(0, 12)}
                      </div>
                    </div>
                    <span className="text-[#64748B] shrink-0">{new Date(l.created_at).toLocaleString()}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white border border-[#E5E7EB] rounded-xl overflow-hidden">
              <div className="px-5 py-3 border-b border-[#E5E7EB] font-semibold text-sm">Cross-Hospital Patient Access</div>
              <div className="divide-y divide-[#E5E7EB] max-h-96 overflow-y-auto text-xs">
                {accessLogs.map((a) => (
                  <div key={a.id} className="px-4 py-2.5 flex justify-between gap-2">
                    <div>
                      <span className="font-mono font-bold text-[#2563EB]">{a.patient_regional_id}</span>
                      <div className="text-[#64748B]">{a.reason || a.access_type}</div>
                    </div>
                    <span className="text-[#64748B] shrink-0">{new Date(a.accessed_at).toLocaleString()}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
