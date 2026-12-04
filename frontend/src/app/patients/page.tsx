"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangle, Eye, Plus, Search, UserPlus, X } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthContext";
import { ApiError, apiFetch } from "@/lib/api";
import { enqueueOfflineTransaction } from "@/lib/offlineDb";
import { Patient } from "@/types/rhds";

export default function PatientsPage() {
  const { notify, hasPermission } = useAuth();
  const [patients, setPatients] = useState<Patient[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [dupIds, setDupIds] = useState<string[] | null>(null);

  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    date_of_birth: "",
    gender: "Male",
    phone: "",
    division: "Wouri",
    address: "",
    blood_group: "",
    emergency_contact_name: "",
    emergency_contact_phone: "",
  });

  const loadPatients = useCallback(async (q = "") => {
    setLoading(true);
    try {
      const data = await apiFetch<Patient[]>(`/patients${q ? `?q=${encodeURIComponent(q)}` : ""}`);
      setPatients(data);
    } catch {
      // keep current state if offline
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void Promise.resolve().then(() => loadPatients());
  }, [loadPatients]);

  const submitPatient = async (forceCreate = false) => {
    const payload = { ...form, force_create: forceCreate };
    if (typeof navigator !== "undefined" && !navigator.onLine) {
      await enqueueOfflineTransaction("patient", "/patients", payload);
      notify("warning", "Offline: Patient registration queued in IndexedDB for sync.");
      setShowModal(false);
      setDupIds(null);
      return;
    }

    try {
      const created = await apiFetch<Patient>("/patients", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      notify("success", `Registered ${created.first_name} ${created.last_name} (${created.patient_id})`);
      setShowModal(false);
      setDupIds(null);
      setForm({
        first_name: "",
        last_name: "",
        date_of_birth: "",
        gender: "Male",
        phone: "",
        division: "Wouri",
        address: "",
        blood_group: "",
        emergency_contact_name: "",
        emergency_contact_phone: "",
      });
      loadPatients(query);
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        const detail = err.detail as { existing_patient_ids?: string[] } | undefined;
        setDupIds(detail?.existing_patient_ids || []);
      } else {
        notify("error", err instanceof Error ? err.message : "Failed to register patient");
      }
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-[#1F2937]">Patient Registry</h2>
            <p className="text-sm text-[#64748B]">
              Every patient receives one lifelong Regional Patient ID (e.g., RHD-PAT-000001).
            </p>
          </div>
          {hasPermission("patients:write") && (
            <button
              onClick={() => setShowModal(true)}
              className="inline-flex items-center gap-2 px-4 py-2 bg-[#2563EB] hover:bg-blue-700 text-white text-sm font-medium rounded-lg"
            >
              <UserPlus className="w-4 h-4" />
              Register Patient
            </button>
          )}
        </div>

        {/* Search Bar */}
        <div className="bg-white border border-[#E5E7EB] rounded-xl p-4 flex gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-[#64748B] absolute left-3 top-2.5" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && loadPatients(query)}
              placeholder="Search by Regional Patient ID (RHD-PAT-...), name, or phone..."
              className="w-full pl-9 pr-3 py-2 text-sm bg-[#F7FAFC] border border-[#E5E7EB] rounded-lg focus:outline-none focus:border-[#2563EB]"
            />
          </div>
          <button
            onClick={() => loadPatients(query)}
            className="px-4 py-2 bg-[#0D9488] hover:bg-teal-700 text-white text-sm font-medium rounded-lg"
          >
            Search
          </button>
        </div>

        {/* Patients Table */}
        <div className="bg-white border border-[#E5E7EB] rounded-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-[#F7FAFC] border-b border-[#E5E7EB] text-xs uppercase text-[#64748B]">
                <tr>
                  <th className="px-4 py-3">Regional Patient ID</th>
                  <th className="px-4 py-3">Full Name</th>
                  <th className="px-4 py-3">Gender / DOB</th>
                  <th className="px-4 py-3">Phone</th>
                  <th className="px-4 py-3">Registration Hospital</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {loading ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-[#64748B]">
                      Loading patients...
                    </td>
                  </tr>
                ) : patients.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-[#64748B]">
                      No patients found.
                    </td>
                  </tr>
                ) : (
                  patients.map((p) => (
                    <tr key={p.id} className="hover:bg-[#F7FAFC]">
                      <td className="px-4 py-3 font-mono font-semibold text-[#2563EB]">{p.patient_id}</td>
                      <td className="px-4 py-3 font-medium text-[#1F2937]">
                        {p.first_name} {p.last_name}
                      </td>
                      <td className="px-4 py-3 text-[#64748B]">
                        {p.gender} • {p.date_of_birth}
                      </td>
                      <td className="px-4 py-3 text-[#64748B]">{p.phone || "—"}</td>
                      <td className="px-4 py-3 text-[#64748B]">{p.registration_hospital_name || "—"}</td>
                      <td className="px-4 py-3 text-right">
                        <Link
                          href={`/patients/${p.patient_id}`}
                          className="inline-flex items-center gap-1 px-3 py-1 text-xs font-medium text-[#2563EB] bg-blue-50 hover:bg-blue-100 rounded-md"
                        >
                          <Eye className="w-3.5 h-3.5" />
                          Profile & History
                        </Link>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Registration Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/30 z-50 flex items-center justify-center p-4">
          <div className="bg-white border border-[#E5E7EB] rounded-xl max-w-lg w-full p-6 space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-[#1F2937]">Register New Patient</h3>
              <button onClick={() => setShowModal(false)} className="text-[#64748B]">
                <X className="w-5 h-5" />
              </button>
            </div>

            {dupIds && (
              <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs space-y-2">
                <div className="flex items-center gap-2 font-semibold text-[#F59E0B]">
                  <AlertTriangle className="w-4 h-4" />
                  Possible Duplicate Patient Detected
                </div>
                <p className="text-[#1F2937]">
                  Existing Regional ID(s): <span className="font-mono font-bold">{dupIds.join(", ")}</span>
                </p>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => submitPatient(true)}
                    className="px-3 py-1 bg-[#F59E0B] text-white rounded font-medium"
                  >
                    Register Anyway
                  </button>
                  <button
                    type="button"
                    onClick={() => setDupIds(null)}
                    className="px-3 py-1 bg-white border border-[#E5E7EB] rounded"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            )}

            <form
              onSubmit={(e) => {
                e.preventDefault();
                submitPatient(false);
              }}
              className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm"
            >
              <div>
                <label className="block text-xs font-medium mb-1">First Name *</label>
                <input
                  required
                  value={form.first_name}
                  onChange={(e) => setForm({ ...form, first_name: e.target.value })}
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg"
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Last Name *</label>
                <input
                  required
                  value={form.last_name}
                  onChange={(e) => setForm({ ...form, last_name: e.target.value })}
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg"
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Date of Birth *</label>
                <input
                  type="date"
                  required
                  value={form.date_of_birth}
                  onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })}
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg"
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Gender *</label>
                <select
                  value={form.gender}
                  onChange={(e) => setForm({ ...form, gender: e.target.value })}
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg bg-white"
                >
                  <option value="Male">Male</option>
                  <option value="Female">Female</option>
                  <option value="Other">Other</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Phone</label>
                <input
                  value={form.phone}
                  onChange={(e) => setForm({ ...form, phone: e.target.value })}
                  placeholder="+237 6..."
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg"
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Division</label>
                <select
                  value={form.division}
                  onChange={(e) => setForm({ ...form, division: e.target.value })}
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg bg-white"
                >
                  <option value="Wouri">Wouri</option>
                  <option value="Moungo">Moungo</option>
                  <option value="Sanaga-Maritime">Sanaga-Maritime</option>
                  <option value="Nkam">Nkam</option>
                </select>
              </div>
              <div className="sm:col-span-2">
                <label className="block text-xs font-medium mb-1">Address</label>
                <input
                  value={form.address}
                  onChange={(e) => setForm({ ...form, address: e.target.value })}
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg"
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Blood Group</label>
                <input
                  value={form.blood_group}
                  onChange={(e) => setForm({ ...form, blood_group: e.target.value })}
                  placeholder="e.g. O+"
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg"
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Emergency Contact</label>
                <input
                  value={form.emergency_contact_phone}
                  onChange={(e) => setForm({ ...form, emergency_contact_phone: e.target.value })}
                  placeholder="Phone"
                  className="w-full px-3 py-2 border border-[#E5E7EB] rounded-lg"
                />
              </div>
              <div className="sm:col-span-2 flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 border border-[#E5E7EB] rounded-lg text-xs font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="inline-flex items-center gap-1.5 px-4 py-2 bg-[#2563EB] text-white rounded-lg text-xs font-medium"
                >
                  <Plus className="w-4 h-4" />
                  Generate Regional ID & Save
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppShell>
  );
}
