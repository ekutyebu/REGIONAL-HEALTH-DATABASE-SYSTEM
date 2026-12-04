"use client";

import React, { useEffect, useState } from "react";
import { FlaskConical, Plus } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthContext";
import { apiFetch } from "@/lib/api";
import { LabRequest, Patient } from "@/types/rhds";

export default function LaboratoryPage() {
  const { notify, hasPermission } = useAuth();
  const [requests, setRequests] = useState<LabRequest[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [patientId, setPatientId] = useState("");
  const [testName, setTestName] = useState("");
  const [category, setCategory] = useState("Hematology");
  const [priority, setPriority] = useState("routine");
  const [resultText, setResultText] = useState<Record<string, string>>({});

  const loadData = async () => {
    try {
      const [reqs, pats] = await Promise.all([
        apiFetch<LabRequest[]>("/laboratory"),
        apiFetch<Patient[]>("/patients"),
      ]);
      setRequests(reqs);
      setPatients(pats);
      if (pats.length > 0 && !patientId) setPatientId(pats[0].id);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    void Promise.resolve().then(() => loadData());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const createRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/laboratory", {
        method: "POST",
        body: JSON.stringify({ patient_id: patientId, test_name: testName, test_category: category, priority }),
      });
      notify("success", "Laboratory request created.");
      setTestName("");
      loadData();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to create lab request");
    }
  };

  const submitResult = async (id: string) => {
    const summary = resultText[id];
    if (!summary?.trim()) return;
    try {
      await apiFetch(`/laboratory/${id}/results`, {
        method: "POST",
        body: JSON.stringify({ result_summary: summary, is_abnormal: false }),
      });
      notify("success", "Laboratory result recorded.");
      loadData();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to record result");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h2 className="text-xl font-bold text-[#1F2937]">Laboratory Management</h2>
          <p className="text-sm text-[#64748B]">Request diagnostic tests and record verified lab results.</p>
        </div>

        {hasPermission("laboratory:write") && (
          <form onSubmit={createRequest} className="bg-white border border-[#E5E7EB] rounded-xl p-6 grid grid-cols-1 md:grid-cols-4 gap-3 text-sm">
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
              <label className="block text-xs font-medium mb-1">Test Name *</label>
              <input required value={testName} onChange={(e) => setTestName(e.target.value)} placeholder="e.g. Thick Blood Smear" className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg" />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Category / Priority</label>
              <select value={priority} onChange={(e) => setPriority(e.target.value)} className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg bg-white">
                <option value="routine">Routine ({category})</option>
                <option value="urgent">Urgent ({category})</option>
                <option value="stat">STAT ({category})</option>
              </select>
            </div>
            <div className="flex items-end">
              <button type="submit" className="w-full inline-flex items-center justify-center gap-1.5 px-4 py-2 bg-[#2563EB] text-white text-xs font-medium rounded-lg">
                <Plus className="w-4 h-4" /> Request Test
              </button>
            </div>
          </form>
        )}

        <div className="space-y-3">
          {requests.map((lr) => (
            <div key={lr.id} className="bg-white border border-[#E5E7EB] rounded-xl p-5 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <FlaskConical className="w-4 h-4 text-[#0D9488]" />
                  <span className="font-mono text-xs font-bold text-[#2563EB]">{lr.patient_regional_id}</span>
                  <span className="font-semibold text-sm text-[#1F2937]">{lr.test_name}</span>
                  <span className="px-2 py-0.5 rounded-full text-xs bg-amber-50 text-[#F59E0B] border border-amber-200">
                    {lr.priority}
                  </span>
                </div>
                <span className="text-xs font-medium text-[#16A34A] uppercase">{lr.status}</span>
              </div>

              {lr.results.map((r) => (
                <div key={r.id} className="p-2.5 rounded-lg bg-[#F7FAFC] border border-[#E5E7EB] text-xs text-[#1F2937]">
                  Result: <strong>{r.result_summary}</strong>
                </div>
              ))}

              {lr.status !== "completed" && hasPermission("laboratory:write") && (
                <div className="flex gap-2 pt-1">
                  <input
                    value={resultText[lr.id] || ""}
                    onChange={(e) => setResultText({ ...resultText, [lr.id]: e.target.value })}
                    placeholder="Enter verified lab result..."
                    className="flex-1 px-3 py-1.5 text-xs border border-[#E5E7EB] rounded-lg"
                  />
                  <button
                    onClick={() => submitResult(lr.id)}
                    className="px-3 py-1.5 bg-[#16A34A] text-white text-xs font-medium rounded-lg"
                  >
                    Record Result
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
