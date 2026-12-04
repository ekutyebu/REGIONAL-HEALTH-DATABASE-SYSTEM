"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  BarChart3,
  Building2,
  Calendar,
  FileText,
  FlaskConical,
  LayoutDashboard,
  LogOut,
  Menu,
  RefreshCw,
  Settings,
  ShieldCheck,
  Stethoscope,
  Users,
  Wifi,
  WifiOff,
  X,
} from "lucide-react";
import { useAuth } from "@/components/AuthContext";
import { apiFetch } from "@/lib/api";
import { flushOfflineQueue, listOfflineQueue } from "@/lib/offlineDb";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/patients", label: "Patients", icon: Users },
  { href: "/consultations", label: "Consultations", icon: Stethoscope },
  { href: "/prescriptions", label: "Prescriptions", icon: FileText },
  { href: "/appointments", label: "Appointments", icon: Calendar },
  { href: "/laboratory", label: "Laboratory", icon: FlaskConical },
  { href: "/hospitals", label: "Hospitals & Staff", icon: Building2 },
  { href: "/sync", label: "Sync & Conflicts", icon: RefreshCw },
  { href: "/analytics", label: "Analytics & Reports", icon: BarChart3 },
  { href: "/audit", label: "Audit & Security", icon: ShieldCheck },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, loading, logout, toasts, dismissToast, notify } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [online, setOnline] = useState(() => (typeof navigator !== "undefined" ? navigator.onLine : true));
  const [offlineCount, setOfflineCount] = useState(0);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  useEffect(() => {
    const refreshQueue = async () => {
      const items = await listOfflineQueue();
      setOfflineCount(items.length);
    };
    void refreshQueue();

    const handleOnline = async () => {
      setOnline(true);
      const items = await listOfflineQueue();
      if (items.length > 0) {
        const res = await flushOfflineQueue((endpoint, payload) =>
          apiFetch(endpoint, { method: "POST", body: JSON.stringify(payload) })
        );
        if (res.synced > 0) {
          notify("success", `Synced ${res.synced} queued offline record(s) to server.`);
        }
        refreshQueue();
      }
    };
    const handleOffline = () => {
      setOnline(false);
      notify("warning", "You are offline. Supported registrations & notes will queue in IndexedDB.");
    };

    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);
    const interval = setInterval(refreshQueue, 5000);
    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
      clearInterval(interval);
    };
  }, [notify]);

  if (loading || !user) {
    return (
      <div className="min-h-screen bg-[#F7FAFC] flex items-center justify-center">
        <div className="flex items-center gap-3 text-[#2563EB] font-medium">
          <Activity className="w-6 h-6 animate-pulse" />
          <span>Loading Regional Health Database System...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F7FAFC] text-[#1F2937] flex">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/20 z-30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`no-print fixed lg:static inset-y-0 left-0 z-40 w-64 bg-white border-r border-[#E5E7EB] flex flex-col transition-transform duration-200 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
      >
        <div className="h-16 px-5 border-b border-[#E5E7EB] flex items-center justify-between">
          <Link href="/dashboard" className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-[#2563EB] text-white flex items-center justify-center font-bold">
              R
            </div>
            <div>
              <div className="text-sm font-bold text-[#1F2937] leading-tight">RHDS Littoral</div>
              <div className="text-[11px] text-[#64748B]">Cameroon Health Net</div>
            </div>
          </Link>
          <button
            className="lg:hidden text-[#64748B] hover:text-[#1F2937]"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto p-3 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setSidebarOpen(false)}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? "bg-[#EFF6FF] text-[#2563EB] border border-[#BFDBFE]"
                    : "text-[#64748B] hover:bg-[#F7FAFC] hover:text-[#1F2937]"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-[#E5E7EB] bg-[#F7FAFC]">
          <div className="text-xs font-semibold text-[#1F2937] truncate">{user.full_name}</div>
          <div className="text-[11px] text-[#0D9488] font-medium">{user.role}</div>
          <div className="text-[11px] text-[#64748B] truncate mt-0.5">
            {user.hospital_name || "Regional Hub"}
          </div>
          <button
            onClick={async () => {
              await logout();
              router.push("/login");
            }}
            className="mt-3 w-full flex items-center justify-center gap-2 px-3 py-1.5 text-xs font-medium text-[#DC2626] bg-white border border-[#E5E7EB] rounded-lg hover:bg-red-50 transition-colors"
          >
            <LogOut className="w-3.5 h-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="no-print h-16 bg-white border-b border-[#E5E7EB] px-4 lg:px-8 flex items-center justify-between sticky top-0 z-20">
          <div className="flex items-center gap-3">
            <button
              className="lg:hidden p-2 rounded-lg border border-[#E5E7EB] text-[#64748B]"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="w-5 h-5" />
            </button>
            <h1 className="text-base font-semibold text-[#1F2937] hidden sm:block">
              Regional Health Database System
            </h1>
          </div>

          <div className="flex items-center gap-3">
            {offlineCount > 0 && (
              <Link
                href="/sync"
                className="px-2.5 py-1 rounded-full text-xs font-medium bg-amber-50 text-[#F59E0B] border border-amber-200"
              >
                {offlineCount} Queued Offline
              </Link>
            )}
            <div
              className={`flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium border ${
                online
                  ? "bg-green-50 text-[#16A34A] border-green-200"
                  : "bg-red-50 text-[#DC2626] border-red-200"
              }`}
            >
              {online ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
              <span>{online ? "Online" : "Offline Mode"}</span>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8">{children}</main>
      </div>

      {/* Toast Container */}
      <div className="no-print fixed bottom-4 right-4 z-50 space-y-2 max-w-sm">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`px-4 py-3 rounded-lg shadow-md border bg-white flex items-start justify-between gap-3 text-sm ${
              t.type === "success"
                ? "border-[#16A34A] text-[#16A34A]"
                : t.type === "error"
                ? "border-[#DC2626] text-[#DC2626]"
                : t.type === "warning"
                ? "border-[#F59E0B] text-[#F59E0B]"
                : "border-[#2563EB] text-[#2563EB]"
            }`}
          >
            <span className="text-[#1F2937]">{t.text}</span>
            <button onClick={() => dismissToast(t.id)} className="text-[#64748B] hover:text-[#1F2937]">
              <X className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
