"use client";

import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthContext";
import { apiFetch, downloadReport } from "@/lib/api";
import { DashboardStats } from "@/types/rhds";

export default function AnalyticsPage() {
  const { notify, hasPermission } = useAuth();
  const [division, setDivision] = useState("");
  const [stats, setStats] = useState<DashboardStats | null>(null);

  const loadStats = async (div = "") => {
    try {
      const data = await apiFetch<DashboardStats>(
        `/analytics/dashboard${div ? `?division=${encodeURIComponent(div)}` : ""}`
      );
      setStats(data);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    void Promise.resolve().then(() => loadStats());
  }, []);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-[#1F2937]">Regional Analytics & Reporting</h2>
            <p className="text-sm text-[#64748B]">Filter by Littoral Region division and export aggregated CSV or PDF reports.</p>
          </div>
          {hasPermission("analytics:read") && (
            <div className="flex gap-2">
              <button
                onClick={() =>
                  downloadReport("/analytics/export/csv", "rhds_littoral_report.csv").catch(() =>
                    notify("error", "CSV export failed")
                  )
                }
                className="inline-flex items-center gap-1.5 px-3 py-2 bg-white border border-[#E5E7EB] rounded-lg text-xs font-medium hover:bg-[#F7FAFC]"
              >
                <FileSpreadsheet className="w-4 h-4 text-[#16A34A]" /> Export CSV
              </button>
              <button
                onClick={() =>
                  downloadReport("/analytics/export/pdf", "rhds_littoral_report.pdf").catch(() =>
                    notify("error", "PDF export failed")
                  )
                }
                className="inline-flex items-center gap-1.5 px-3 py-2 bg-[#2563EB] text-white rounded-lg text-xs font-medium"
              >
                <Download className="w-4 h-4" /> Export PDF
              </button>
            </div>
          )}
        </div>

        <div className="bg-white border border-[#E5E7EB] rounded-xl p-4 flex items-center gap-3 text-sm">
          <label className="text-xs font-semibold text-[#64748B]">Filter by Division:</label>
          <select
            value={division}
            onChange={(e) => {
              setDivision(e.target.value);
              loadStats(e.target.value);
            }}
            className="px-3 py-1.5 border border-[#E5E7EB] rounded-lg bg-white"
          >
            <option value="">All Littoral Divisions</option>
            <option value="Wouri">Wouri</option>
            <option value="Moungo">Moungo</option>
            <option value="Sanaga-Maritime">Sanaga-Maritime</option>
            <option value="Nkam">Nkam</option>
          </select>
        </div>

        {stats && (
          <div className="bg-white border border-[#E5E7EB] rounded-xl overflow-hidden">
            <table className="w-full text-sm text-left">
              <thead className="bg-[#F7FAFC] border-b border-[#E5E7EB] text-xs uppercase text-[#64748B]">
                <tr>
                  <th className="px-4 py-3">Hospital</th>
                  <th className="px-4 py-3">Division</th>
                  <th className="px-4 py-3">Registered Patients</th>
                  <th className="px-4 py-3">Consultations</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {stats.hospital_activity.map((h) => (
                  <tr key={h.hospital_id} className="hover:bg-[#F7FAFC]">
                    <td className="px-4 py-3 font-medium">{h.hospital_name}</td>
                    <td className="px-4 py-3 text-[#64748B]">{h.division}</td>
                    <td className="px-4 py-3 font-semibold text-[#2563EB]">{h.patients}</td>
                    <td className="px-4 py-3 font-semibold text-[#0D9488]">{h.consultations}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppShell>
  );
}
