"use client";

import React, { useEffect, useState } from "react";
import { Plus, Stethoscope } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthContext";
import { apiFetch } from "@/lib/api";
import { enqueueOfflineTransaction } from "@/lib/offlineDb";
import { Consultation, Patient } from "@/types/rhds";

export default function ConsultationsPage() {
  const { notify, hasPermission } = useAuth();
  const [consultations, setConsultations] = useState<Consultation[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [patientId, setPatientId] = useState("");
  const [chiefComplaint, setChiefComplaint] = useState("");
  const [symptoms, setSymptoms] = useState("");
  const [notes, setNotes] = useState("");
  const [temp, setTemp] = useState("37.0");
  const [bpSys, setBpSys] = useState("120");
  const [bpDia, setBpDia] = useState("80");
  const [icd10, setIcd10] = useState("B50.9");
  const [diagName, setDiagName] = useState("");

  const loadData = async () => {
    try {
      const [c, p] = await Promise.all([
        apiFetch<Consultation[]>("/consultations"),
        apiFetch<Patient[]>("/patients"),
      ]);
      setConsultations(c);
      setPatients(p);
      if (p.length > 0 && !patientId) setPatientId(p[0].id);
    } catch {
      // ignore if offline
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
      chief_complaint: chiefComplaint,
      symptoms,
      clinical_notes: notes,
      vitals: {
        temperature_c: Number(temp) || null,
        blood_pressure_systolic: Number(bpSys) || null,
        blood_pressure_diastolic: Number(bpDia) || null,
      },
      diagnoses: diagName.trim()
        ? [{ icd10_code: icd10, diagnosis_name: diagName, diagnosis_type: "primary" }]
        : [],
    };

    if (typeof navigator !== "undefined" && !navigator.onLine) {
      await enqueueOfflineTransaction("consultation", "/consultations", payload);
      notify("warning", "Offline: Consultation queued in IndexedDB.");
      return;
    }

    try {
      await apiFetch("/consultations", { method: "POST", body: JSON.stringify(payload) });
      notify("success", "Consultation & vitals recorded.");
      setChiefComplaint("");
      setSymptoms("");
      setNotes("");
      setDiagName("");
      loadData();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to save consultation");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h2 className="text-xl font-bold text-[#1F2937]">Consultations, Vitals & Diagnoses</h2>
          <p className="text-sm text-[#64748B]">Record clinical notes, vital signs, and ICD-10 diagnoses linked to Regional Patient IDs.</p>
        </div>

        {hasPermission("consultations:write") && (
          <form onSubmit={handleCreate} className="bg-white border border-[#E5E7EB] rounded-xl p-6 space-y-4">
            <h3 className="text-sm font-bold text-[#1F2937] flex items-center gap-2">
              <Stethoscope className="w-4 h-4 text-[#2563EB]" /> New Consultation
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-sm">
              <div>
                <label className="block text-xs font-medium mb-1">Patient *</label>
                <select
                  required
                  value={patientId}
                  onChange={(e) => setPatientId(e.target.value)}
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg bg-white"
                >
                  {patients.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.patient_id} — {p.first_name} {p.last_name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="md:col-span-2">
                <label className="block text-xs font-medium mb-1">Chief Complaint *</label>
                <input
                  required
                  value={chiefComplaint}
                  onChange={(e) => setChiefComplaint(e.target.value)}
                  placeholder="Primary reason for visit"
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg"
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Temperature (°C)</label>
                <input value={temp} onChange={(e) => setTemp(e.target.value)} className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg" />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">BP Systolic (mmHg)</label>
                <input value={bpSys} onChange={(e) => setBpSys(e.target.value)} className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg" />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">BP Diastolic (mmHg)</label>
                <input value={bpDia} onChange={(e) => setBpDia(e.target.value)} className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg" />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">ICD-10 Code</label>
                <input value={icd10} onChange={(e) => setIcd10(e.target.value)} className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg" />
              </div>
              <div className="md:col-span-2">
                <label className="block text-xs font-medium mb-1">Diagnosis Name</label>
                <input
                  value={diagName}
                  onChange={(e) => setDiagName(e.target.value)}
                  placeholder="e.g. Plasmodium falciparum malaria"
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg"
                />
              </div>
              <div className="md:col-span-3">
                <label className="block text-xs font-medium mb-1">Clinical Notes</label>
                <textarea
                  rows={2}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg"
                />
              </div>
            </div>
            <button type="submit" className="inline-flex items-center gap-1.5 px-4 py-2 bg-[#2563EB] text-white text-xs font-medium rounded-lg">
              <Plus className="w-4 h-4" /> Save Consultation
            </button>
          </form>
        )}

        <div className="bg-white border border-[#E5E7EB] rounded-xl overflow-hidden">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#F7FAFC] border-b border-[#E5E7EB] text-xs uppercase text-[#64748B]">
              <tr>
                <th className="px-4 py-3">Patient ID</th>
                <th className="px-4 py-3">Patient</th>
                <th className="px-4 py-3">Chief Complaint</th>
                <th className="px-4 py-3">Diagnosis</th>
                <th className="px-4 py-3">Hospital</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E7EB]">
              {consultations.map((c) => (
                <tr key={c.id} className="hover:bg-[#F7FAFC]">
                  <td className="px-4 py-3 font-mono font-semibold text-[#2563EB]">{c.patient_regional_id}</td>
                  <td className="px-4 py-3">{c.patient_name}</td>
                  <td className="px-4 py-3">{c.chief_complaint}</td>
                  <td className="px-4 py-3 text-xs text-[#64748B]">
                    {c.diagnoses.map((d) => `${d.icd10_code || ""} ${d.diagnosis_name}`).join(", ") || "—"}
                  </td>
                  <td className="px-4 py-3 text-xs text-[#0D9488]">{c.hospital_name}</td>
                  <td className="px-4 py-3">
                    <span className="px-2 py-0.5 rounded-full text-xs bg-green-50 text-[#16A34A] border border-green-200">
                      {c.status}
                    </span>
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
