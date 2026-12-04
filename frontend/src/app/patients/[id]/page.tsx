"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Building2, FileText, FlaskConical, ShieldAlert, Stethoscope } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthContext";
import { apiFetch } from "@/lib/api";
import { CrossHospitalHistory, Patient } from "@/types/rhds";

export default function PatientProfilePage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-[#64748B]">Loading patient profile...</div>}>
      <PatientProfileContent />
    </Suspense>
  );
}

function PatientProfileContent() {
  const params = useParams<{ id: string }>();
  const { hasPermission, notify } = useAuth();
  const [patient, setPatient] = useState<Patient | null>(null);
  const [history, setHistory] = useState<CrossHospitalHistory | null>(null);
  const [allergen, setAllergen] = useState("");
  const [severity, setSeverity] = useState("Moderate");

  useEffect(() => {
    if (!params?.id) return;
    if (hasPermission("patients:cross_hospital")) {
      apiFetch<CrossHospitalHistory>(`/patients/${params.id}/history`)
        .then((h) => {
          setHistory(h);
          setPatient(h.patient);
        })
        .catch(() => {
          apiFetch<Patient>(`/patients/${params.id}`).then(setPatient);
        });
    } else {
      apiFetch<Patient>(`/patients/${params.id}`).then(setPatient);
    }
  }, [params?.id, hasPermission]);

  const addAllergy = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!patient || !allergen.trim()) return;
    try {
      const a = await apiFetch<Patient["allergies"][0]>(`/patients/${patient.id}/allergies`, {
        method: "POST",
        body: JSON.stringify({ allergen, severity }),
      });
      setPatient({ ...patient, allergies: [...patient.allergies, a] });
      setAllergen("");
      notify("success", "Allergy recorded.");
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to add allergy");
    }
  };

  return (
    <AppShell>
      {!patient ? (
        <div className="bg-white border border-[#E5E7EB] rounded-xl p-8 text-center text-sm text-[#64748B]">
          Loading patient profile...
        </div>
      ) : (
        <div className="space-y-6">
          {/* Header Card with Prominent Regional Patient ID */}
          <div className="bg-white border border-[#E5E7EB] rounded-xl p-6 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div>
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-50 border border-blue-200 text-[#2563EB] font-mono text-sm font-bold mb-2">
                {patient.patient_id}
              </div>
              <h2 className="text-2xl font-bold text-[#1F2937]">
                {patient.first_name} {patient.last_name}
              </h2>
              <p className="text-sm text-[#64748B] mt-1">
                {patient.gender} • DOB: {patient.date_of_birth} • Blood Group: {patient.blood_group || "N/A"} • Division:{" "}
                {patient.division || "N/A"}
              </p>
            </div>
            <div className="text-sm text-[#64748B] space-y-1">
              <div className="flex items-center gap-2">
                <Building2 className="w-4 h-4 text-[#0D9488]" />
                <span>Registered at: {patient.registration_hospital_name || "N/A"}</span>
              </div>
              <div>Phone: {patient.phone || "N/A"}</div>
              <div>Record Version: v{patient.version}</div>
            </div>
          </div>

          {/* Allergies */}
          <div className="bg-white border border-[#E5E7EB] rounded-xl p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-[#1F2937] flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 text-[#DC2626]" />
                Recorded Allergies
              </h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {patient.allergies.length === 0 ? (
                <span className="text-xs text-[#64748B]">No known allergies recorded.</span>
              ) : (
                patient.allergies.map((a) => (
                  <span
                    key={a.id}
                    className="px-3 py-1 rounded-full text-xs font-medium bg-red-50 text-[#DC2626] border border-red-200"
                  >
                    {a.allergen} ({a.severity})
                  </span>
                ))
              )}
            </div>
            {hasPermission("patients:write") && (
              <form onSubmit={addAllergy} className="flex flex-wrap gap-2 pt-2">
                <input
                  value={allergen}
                  onChange={(e) => setAllergen(e.target.value)}
                  placeholder="Add allergen (e.g. Penicillin)"
                  className="px-3 py-1.5 text-xs border border-[#E5E7EB] rounded-lg"
                />
                <select
                  value={severity}
                  onChange={(e) => setSeverity(e.target.value)}
                  className="px-3 py-1.5 text-xs border border-[#E5E7EB] rounded-lg bg-white"
                >
                  <option value="Mild">Mild</option>
                  <option value="Moderate">Moderate</option>
                  <option value="Severe">Severe</option>
                  <option value="Life-Threatening">Life-Threatening</option>
                </select>
                <button type="submit" className="px-3 py-1.5 bg-[#2563EB] text-white text-xs rounded-lg">
                  Add Allergy
                </button>
              </form>
            )}
          </div>

          {/* Cross-Hospital Medical History */}
          {history && (
            <div className="space-y-4">
              <h3 className="text-base font-bold text-[#1F2937]">
                Cross-Hospital Medical History ({patient.patient_id})
              </h3>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="bg-white border border-[#E5E7EB] rounded-xl p-5 space-y-3">
                  <h4 className="text-sm font-semibold flex items-center gap-2 text-[#2563EB]">
                    <Stethoscope className="w-4 h-4" /> Consultations ({history.consultations.length})
                  </h4>
                  {history.consultations.length === 0 ? (
                    <p className="text-xs text-[#64748B]">No consultations recorded.</p>
                  ) : (
                    history.consultations.map((c) => (
                      <div key={c.id} className="p-3 rounded-lg bg-[#F7FAFC] border border-[#E5E7EB] text-xs space-y-1">
                        <div className="font-semibold text-[#1F2937]">{c.chief_complaint}</div>
                        <div className="text-[#0D9488]">{c.hospital_name}</div>
                        <div className="text-[#64748B]">{new Date(c.consultation_date).toLocaleString()}</div>
                        {c.diagnoses.length > 0 && (
                          <div className="text-[#1F2937]">
                            Diagnoses: {c.diagnoses.map((d) => `${d.icd10_code || ""} ${d.diagnosis_name}`).join(", ")}
                          </div>
                        )}
                      </div>
                    ))
                  )}
                </div>

                <div className="bg-white border border-[#E5E7EB] rounded-xl p-5 space-y-3">
                  <h4 className="text-sm font-semibold flex items-center gap-2 text-[#0D9488]">
                    <FileText className="w-4 h-4" /> Prescriptions ({history.prescriptions.length})
                  </h4>
                  {history.prescriptions.length === 0 ? (
                    <p className="text-xs text-[#64748B]">No prescriptions recorded.</p>
                  ) : (
                    history.prescriptions.map((rx) => (
                      <div key={rx.id} className="p-3 rounded-lg bg-[#F7FAFC] border border-[#E5E7EB] text-xs space-y-1">
                        <div className="font-semibold text-[#0D9488]">{rx.hospital_name}</div>
                        {rx.items.map((it) => (
                          <div key={it.id} className="text-[#1F2937]">
                            • {it.medication_name} — {it.dosage}, {it.frequency} ({it.duration})
                          </div>
                        ))}
                      </div>
                    ))
                  )}
                </div>

                <div className="bg-white border border-[#E5E7EB] rounded-xl p-5 space-y-3 lg:col-span-2">
                  <h4 className="text-sm font-semibold flex items-center gap-2 text-[#16A34A]">
                    <FlaskConical className="w-4 h-4" /> Laboratory Requests & Results ({history.laboratory_requests.length})
                  </h4>
                  {history.laboratory_requests.length === 0 ? (
                    <p className="text-xs text-[#64748B]">No laboratory records.</p>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      {history.laboratory_requests.map((lr) => (
                        <div key={lr.id} className="p-3 rounded-lg bg-[#F7FAFC] border border-[#E5E7EB] text-xs space-y-1">
                          <div className="font-semibold text-[#1F2937]">
                            {lr.test_name} ({lr.status})
                          </div>
                          <div className="text-[#0D9488]">{lr.hospital_name}</div>
                          {lr.results.map((r) => (
                            <div key={r.id} className={r.is_abnormal ? "text-[#DC2626] font-medium" : "text-[#16A34A]"}>
                              Result: {r.result_summary}
                            </div>
                          ))}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}
