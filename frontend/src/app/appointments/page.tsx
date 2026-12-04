"use client";

import React, { useEffect, useState } from "react";
import { Calendar, Plus } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthContext";
import { apiFetch } from "@/lib/api";
import { enqueueOfflineTransaction } from "@/lib/offlineDb";
import { Appointment, Patient } from "@/types/rhds";

export default function AppointmentsPage() {
  const { notify, hasPermission } = useAuth();
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [patientId, setPatientId] = useState("");
  const [dateVal, setDateVal] = useState("");
  const [reason, setReason] = useState("");

  const loadData = async () => {
    try {
      const [a, p] = await Promise.all([
        apiFetch<Appointment[]>("/appointments"),
        apiFetch<Patient[]>("/patients"),
      ]);
      setAppointments(a);
      setPatients(p);
      if (p.length > 0 && !patientId) setPatientId(p[0].id);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    void Promise.resolve().then(() => loadData());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    const payload = {
      patient_id: patientId,
      appointment_date: new Date(dateVal).toISOString(),
      reason,
    };
    if (typeof navigator !== "undefined" && !navigator.onLine) {
      await enqueueOfflineTransaction("appointment", "/appointments", payload);
      notify("warning", "Offline: Appointment queued in IndexedDB.");
      return;
    }
    try {
      await apiFetch("/appointments", { method: "POST", body: JSON.stringify(payload) });
      notify("success", "Appointment scheduled.");
      setReason("");
      loadData();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to schedule appointment");
    }
  };

  const updateStatus = async (id: string, status: string) => {
    try {
      await apiFetch(`/appointments/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) });
      notify("success", `Appointment marked ${status}.`);
      loadData();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to update status");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h2 className="text-xl font-bold text-[#1F2937]">Appointments</h2>
          <p className="text-sm text-[#64748B]">Schedule and track patient visits across departments.</p>
        </div>

        {hasPermission("appointments:write") && (
          <form onSubmit={handleCreate} className="bg-white border border-[#E5E7EB] rounded-xl p-6 grid grid-cols-1 md:grid-cols-4 gap-3 text-sm">
            <div>
              <label className="block text-xs font-medium mb-1">Patient *</label>
              <select value={patientId} onChange={(e) => setPatientId(e.target.value)} className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg bg-white">
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.patient_id} — {p.first_name} {p.last_name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Date & Time *</label>
              <input type="datetime-local" required value={dateVal} onChange={(e) => setDateVal(e.target.value)} className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg" />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Reason *</label>
              <input required value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Follow-up / Checkup" className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg" />
            </div>
            <div className="flex items-end">
              <button type="submit" className="w-full inline-flex items-center justify-center gap-1.5 px-4 py-2 bg-[#2563EB] text-white text-xs font-medium rounded-lg">
                <Plus className="w-4 h-4" /> Schedule
              </button>
            </div>
          </form>
        )}

        <div className="bg-white border border-[#E5E7EB] rounded-xl overflow-hidden">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#F7FAFC] border-b border-[#E5E7EB] text-xs uppercase text-[#64748B]">
              <tr>
                <th className="px-4 py-3">Patient ID</th>
                <th className="px-4 py-3">Patient</th>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3">Reason</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Update</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E7EB]">
              {appointments.map((a) => (
                <tr key={a.id} className="hover:bg-[#F7FAFC]">
                  <td className="px-4 py-3 font-mono font-semibold text-[#2563EB]">{a.patient_regional_id}</td>
                  <td className="px-4 py-3">{a.patient_name}</td>
                  <td className="px-4 py-3 text-xs text-[#64748B] flex items-center gap-1.5">
                    <Calendar className="w-3.5 h-3.5" />
                    {new Date(a.appointment_date).toLocaleString()}
                  </td>
                  <td className="px-4 py-3">{a.reason}</td>
                  <td className="px-4 py-3">
                    <span className="px-2 py-0.5 rounded-full text-xs bg-blue-50 text-[#2563EB] border border-blue-200">
                      {a.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right space-x-1">
                    {["confirmed", "completed", "cancelled", "missed"].map((st) => (
                      <button
                        key={st}
                        onClick={() => updateStatus(a.id, st)}
                        className="px-2 py-1 text-[11px] border border-[#E5E7EB] rounded hover:bg-[#F7FAFC]"
                      >
                        {st}
                      </button>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
