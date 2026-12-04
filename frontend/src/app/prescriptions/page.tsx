"use client";

import React, { useEffect, useState } from "react";
import { Printer, Plus } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthContext";
import { apiFetch } from "@/lib/api";
import { Consultation, Prescription } from "@/types/rhds";

export default function PrescriptionsPage() {
  const { notify, hasPermission } = useAuth();
  const [prescriptions, setPrescriptions] = useState<Prescription[]>([]);
  const [consultations, setConsultations] = useState<Consultation[]>([]);
  const [consultationId, setConsultationId] = useState("");
  const [medName, setMedName] = useState("Coartem (Artemether/Lumefantrine)");
  const [dosage, setDosage] = useState("4 tablets");
  const [frequency, setFrequency] = useState("Twice daily");
  const [duration, setDuration] = useState("3 days");

  const loadData = async () => {
    try {
      const [rx, cons] = await Promise.all([
        apiFetch<Prescription[]>("/prescriptions"),
        apiFetch<Consultation[]>("/consultations"),
      ]);
      setPrescriptions(rx);
      setConsultations(cons);
      if (cons.length > 0 && !consultationId) setConsultationId(cons[0].id);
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
    const selectedCons = consultations.find((c) => c.id === consultationId);
    if (!selectedCons) return;
    try {
      await apiFetch("/prescriptions", {
        method: "POST",
        body: JSON.stringify({
          consultation_id: selectedCons.id,
          patient_id: selectedCons.patient_id,
          items: [{ medication_name: medName, dosage, frequency, duration }],
        }),
      });
      notify("success", "Prescription issued.");
      loadData();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to issue prescription");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold text-[#1F2937]">Prescriptions</h2>
            <p className="text-sm text-[#64748B]">Issue, view, and print patient prescriptions.</p>
          </div>
          <button
            onClick={() => window.print()}
            className="no-print inline-flex items-center gap-1.5 px-4 py-2 bg-white border border-[#E5E7EB] rounded-lg text-xs font-medium hover:bg-[#F7FAFC]"
          >
            <Printer className="w-4 h-4" /> Print View
          </button>
        </div>

        {hasPermission("prescriptions:write") && (
          <form onSubmit={handleCreate} className="no-print bg-white border border-[#E5E7EB] rounded-xl p-6 grid grid-cols-1 md:grid-cols-5 gap-3 text-sm">
            <div className="md:col-span-2">
              <label className="block text-xs font-medium mb-1">Consultation *</label>
              <select
                required
                value={consultationId}
                onChange={(e) => setConsultationId(e.target.value)}
                className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg bg-white"
              >
                {consultations.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.patient_regional_id} — {c.chief_complaint.slice(0, 32)}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Medication *</label>
              <input required value={medName} onChange={(e) => setMedName(e.target.value)} className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg" />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Dosage / Freq *</label>
              <input required value={`${dosage}, ${frequency}`} onChange={(e) => setDosage(e.target.value)} className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg" />
            </div>
            <div className="flex items-end">
              <button type="submit" className="w-full inline-flex items-center justify-center gap-1.5 px-4 py-2 bg-[#2563EB] text-white text-xs font-medium rounded-lg">
                <Plus className="w-4 h-4" /> Issue Rx
              </button>
            </div>
          </form>
        )}

        <div className="space-y-3">
          {prescriptions.map((rx) => (
            <div key={rx.id} className="bg-white border border-[#E5E7EB] rounded-xl p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-bold text-[#2563EB]">{rx.patient_regional_id}</span>
                  <span className="text-sm font-semibold text-[#1F2937]">{rx.patient_name}</span>
                  <span className="text-xs text-[#0D9488]">({rx.hospital_name})</span>
                </div>
                {rx.items.map((it) => (
                  <div key={it.id} className="text-xs text-[#64748B]">
                    • <strong className="text-[#1F2937]">{it.medication_name}</strong> — {it.dosage}, {it.frequency} ({it.duration})
                  </div>
                ))}
              </div>
              <div className="text-xs text-[#64748B]">{new Date(rx.prescribed_at).toLocaleDateString()}</div>
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
