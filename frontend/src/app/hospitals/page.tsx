"use client";

import React, { useEffect, useState } from "react";
import { Building2, Plus, Users } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthContext";
import { apiFetch } from "@/lib/api";
import { Hospital, StaffMember } from "@/types/rhds";

export default function HospitalsStaffPage() {
  const { notify, hasPermission } = useAuth();
  const [hospitals, setHospitals] = useState<Hospital[]>([]);
  const [staff, setStaff] = useState<StaffMember[]>([]);
  const [hospForm, setHospForm] = useState({ code: "", name: "", division: "Wouri", hospital_type: "District Hospital" });
  const [staffForm, setStaffForm] = useState({
    hospital_id: "",
    staff_code: "",
    first_name: "",
    last_name: "",
    role_title: "Doctor",
    license_number: "",
  });

  const loadData = async () => {
    try {
      const [h, s] = await Promise.all([apiFetch<Hospital[]>("/hospitals"), apiFetch<StaffMember[]>("/staff")]);
      setHospitals(h);
      setStaff(s);
      if (h.length > 0 && !staffForm.hospital_id) {
        setStaffForm((prev) => ({ ...prev, hospital_id: h[0].id }));
      }
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    void Promise.resolve().then(() => loadData());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const addHospital = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/hospitals", { method: "POST", body: JSON.stringify(hospForm) });
      notify("success", "Hospital registered.");
      setHospForm({ code: "", name: "", division: "Wouri", hospital_type: "District Hospital" });
      loadData();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to register hospital");
    }
  };

  const addStaff = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/staff", { method: "POST", body: JSON.stringify(staffForm) });
      notify("success", "Staff member registered.");
      setStaffForm((prev) => ({ ...prev, staff_code: "", first_name: "", last_name: "", license_number: "" }));
      loadData();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to register staff");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h2 className="text-xl font-bold text-[#1F2937]">Hospitals & Staff Directory</h2>
          <p className="text-sm text-[#64748B]">Manage participating hospitals and clinical personnel in the Littoral Region.</p>
        </div>

        {hasPermission("hospitals:manage") && (
          <form onSubmit={addHospital} className="bg-white border border-[#E5E7EB] rounded-xl p-6 grid grid-cols-1 md:grid-cols-5 gap-3 text-sm">
            <input required placeholder="Code (e.g. HOSP-LOUM)" value={hospForm.code} onChange={(e) => setHospForm({ ...hospForm, code: e.target.value })} className="px-3 py-2 border border-[#E5E7EB] rounded-lg" />
            <input required placeholder="Hospital Name" value={hospForm.name} onChange={(e) => setHospForm({ ...hospForm, name: e.target.value })} className="md:col-span-2 px-3 py-2 border border-[#E5E7EB] rounded-lg" />
            <select value={hospForm.division} onChange={(e) => setHospForm({ ...hospForm, division: e.target.value })} className="px-3 py-2 border border-[#E5E7EB] rounded-lg bg-white">
              <option value="Wouri">Wouri</option>
              <option value="Moungo">Moungo</option>
              <option value="Sanaga-Maritime">Sanaga-Maritime</option>
              <option value="Nkam">Nkam</option>
            </select>
            <button type="submit" className="inline-flex items-center justify-center gap-1.5 px-4 py-2 bg-[#2563EB] text-white text-xs font-medium rounded-lg">
              <Plus className="w-4 h-4" /> Add Hospital
            </button>
          </form>
        )}

        <div className="bg-white border border-[#E5E7EB] rounded-xl overflow-hidden">
          <div className="px-5 py-3 border-b border-[#E5E7EB] font-semibold text-sm flex items-center gap-2">
            <Building2 className="w-4 h-4 text-[#0D9488]" /> Participating Hospitals ({hospitals.length})
          </div>
          <table className="w-full text-sm text-left">
            <thead className="bg-[#F7FAFC] border-b border-[#E5E7EB] text-xs uppercase text-[#64748B]">
              <tr>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Hospital Name</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Division</th>
                <th className="px-4 py-3">Node Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E7EB]">
              {hospitals.map((h) => (
                <tr key={h.id} className="hover:bg-[#F7FAFC]">
                  <td className="px-4 py-3 font-mono text-xs text-[#2563EB]">{h.code}</td>
                  <td className="px-4 py-3 font-medium">{h.name}</td>
                  <td className="px-4 py-3 text-[#64748B]">{h.hospital_type}</td>
                  <td className="px-4 py-3 text-[#64748B]">{h.division}</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs ${h.is_central ? "bg-blue-50 text-[#2563EB]" : "bg-teal-50 text-[#0D9488]"}`}>
                      {h.is_central ? "Central Hub" : "Local Hospital"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {hasPermission("staff:manage") && (
          <form onSubmit={addStaff} className="bg-white border border-[#E5E7EB] rounded-xl p-6 grid grid-cols-1 md:grid-cols-6 gap-3 text-sm">
            <select value={staffForm.hospital_id} onChange={(e) => setStaffForm({ ...staffForm, hospital_id: e.target.value })} className="px-3 py-2 border border-[#E5E7EB] rounded-lg bg-white">
              {hospitals.map((h) => (
                <option key={h.id} value={h.id}>
                  {h.name}
                </option>
              ))}
            </select>
            <input required placeholder="Staff Code" value={staffForm.staff_code} onChange={(e) => setStaffForm({ ...staffForm, staff_code: e.target.value })} className="px-3 py-2 border border-[#E5E7EB] rounded-lg" />
            <input required placeholder="First Name" value={staffForm.first_name} onChange={(e) => setStaffForm({ ...staffForm, first_name: e.target.value })} className="px-3 py-2 border border-[#E5E7EB] rounded-lg" />
            <input required placeholder="Last Name" value={staffForm.last_name} onChange={(e) => setStaffForm({ ...staffForm, last_name: e.target.value })} className="px-3 py-2 border border-[#E5E7EB] rounded-lg" />
            <select value={staffForm.role_title} onChange={(e) => setStaffForm({ ...staffForm, role_title: e.target.value })} className="px-3 py-2 border border-[#E5E7EB] rounded-lg bg-white">
              <option value="Doctor">Doctor</option>
              <option value="Nurse">Nurse</option>
              <option value="Receptionist">Receptionist</option>
              <option value="Laboratory Technician">Laboratory Technician</option>
              <option value="Hospital Administrator">Hospital Administrator</option>
            </select>
            <button type="submit" className="inline-flex items-center justify-center gap-1.5 px-4 py-2 bg-[#0D9488] text-white text-xs font-medium rounded-lg">
              <Plus className="w-4 h-4" /> Add Staff
            </button>
          </form>
        )}

        <div className="bg-white border border-[#E5E7EB] rounded-xl overflow-hidden">
          <div className="px-5 py-3 border-b border-[#E5E7EB] font-semibold text-sm flex items-center gap-2">
            <Users className="w-4 h-4 text-[#2563EB]" /> Registered Staff ({staff.length})
          </div>
          <table className="w-full text-sm text-left">
            <thead className="bg-[#F7FAFC] border-b border-[#E5E7EB] text-xs uppercase text-[#64748B]">
              <tr>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Hospital</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E7EB]">
              {staff.map((s) => (
                <tr key={s.id} className="hover:bg-[#F7FAFC]">
                  <td className="px-4 py-3 font-mono text-xs text-[#2563EB]">{s.staff_code}</td>
                  <td className="px-4 py-3 font-medium">
                    {s.first_name} {s.last_name}
                  </td>
                  <td className="px-4 py-3 text-[#64748B]">{s.role_title}</td>
                  <td className="px-4 py-3 text-[#0D9488]">{s.hospital_name}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
