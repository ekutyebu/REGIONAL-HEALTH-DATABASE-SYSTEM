"use client";

import React, { useEffect, useState } from "react";
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from "chart.js";
import { Bar, Doughnut } from "react-chartjs-2";
import { Building2, Calendar, FlaskConical, RefreshCw, Stethoscope, UserCheck, Users } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/lib/api";
import { DashboardStats } from "@/types/rhds";

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend);

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<DashboardStats>("/analytics/dashboard")
      .then(setStats)
      .finally(() => setLoading(false));
  }, []);

  const cards = stats
    ? [
        { label: "Total Patients", value: stats.totals.patients, icon: Users, color: "text-[#2563EB] bg-blue-50" },
        { label: "Participating Hospitals", value: stats.totals.hospitals, icon: Building2, color: "text-[#0D9488] bg-teal-50" },
        { label: "Active Staff", value: stats.totals.staff, icon: UserCheck, color: "text-[#16A34A] bg-green-50" },
        { label: "Consultations", value: stats.totals.consultations, icon: Stethoscope, color: "text-[#2563EB] bg-blue-50" },
        { label: "Upcoming Appointments", value: stats.totals.upcoming_appointments, icon: Calendar, color: "text-[#F59E0B] bg-amber-50" },
        { label: "Pending Lab Requests", value: stats.totals.pending_lab_requests, icon: FlaskConical, color: "text-[#DC2626] bg-red-50" },
        { label: "Pending Sync / Conflicts", value: stats.totals.pending_sync + stats.totals.pending_conflicts, icon: RefreshCw, color: "text-[#0D9488] bg-teal-50" },
      ]
    : [];

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h2 className="text-xl font-bold text-[#1F2937]">Regional Healthcare Overview</h2>
          <p className="text-sm text-[#64748B]">Live metrics across participating hospitals in the Littoral Region.</p>
        </div>

        {loading || !stats ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((n) => (
              <div key={n} className="h-24 bg-white border border-[#E5E7EB] rounded-xl animate-pulse" />
            ))}
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {cards.map((c) => {
                const Icon = c.icon;
                return (
                  <div
                    key={c.label}
                    className="bg-white border border-[#E5E7EB] rounded-xl p-5 flex items-center justify-between"
                  >
                    <div>
                      <div className="text-xs font-medium text-[#64748B]">{c.label}</div>
                      <div className="text-2xl font-bold text-[#1F2937] mt-1">{c.value}</div>
                    </div>
                    <div className={`w-11 h-11 rounded-xl flex items-center justify-center ${c.color}`}>
                      <Icon className="w-5 h-5" />
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-white border border-[#E5E7EB] rounded-xl p-6">
                <h3 className="text-sm font-semibold text-[#1F2937] mb-4">Hospital Activity (Patients & Consultations)</h3>
                <Bar
                  data={{
                    labels: stats.hospital_activity.map((h) => h.hospital_name.slice(0, 22)),
                    datasets: [
                      {
                        label: "Patients",
                        data: stats.hospital_activity.map((h) => h.patients),
                        backgroundColor: "#2563EB",
                      },
                      {
                        label: "Consultations",
                        data: stats.hospital_activity.map((h) => h.consultations),
                        backgroundColor: "#0D9488",
                      },
                    ],
                  }}
                  options={{ responsive: true, plugins: { legend: { position: "bottom" } } }}
                />
              </div>

              <div className="bg-white border border-[#E5E7EB] rounded-xl p-6">
                <h3 className="text-sm font-semibold text-[#1F2937] mb-4">Top Recorded Diagnoses</h3>
                {stats.disease_distribution.length === 0 ? (
                  <p className="text-sm text-[#64748B] py-12 text-center">
                    No diagnoses recorded yet. Create a consultation with a diagnosis to populate this chart.
                  </p>
                ) : (
                  <div className="max-w-xs mx-auto">
                    <Doughnut
                      data={{
                        labels: stats.disease_distribution.map((d) => d.disease),
                        datasets: [
                          {
                            data: stats.disease_distribution.map((d) => d.count),
                            backgroundColor: ["#2563EB", "#0D9488", "#16A34A", "#F59E0B", "#DC2626", "#64748B"],
                          },
                        ],
                      }}
                      options={{ plugins: { legend: { position: "bottom" } } }}
                    />
                  </div>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
