"use client";

import React, { useState } from "react";
import { KeyRound } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthContext";
import { apiFetch } from "@/lib/api";

export default function SettingsPage() {
  const { user, notify } = useAuth();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/auth/change-password", {
        method: "POST",
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      notify("success", "Password updated successfully.");
      setCurrentPassword("");
      setNewPassword("");
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to update password");
    }
  };

  return (
    <AppShell>
      <div className="max-w-xl space-y-6">
        <div>
          <h2 className="text-xl font-bold text-[#1F2937]">Account & Security Settings</h2>
          <p className="text-sm text-[#64748B]">Manage your credentials and view your assigned permissions.</p>
        </div>

        <div className="bg-white border border-[#E5E7EB] rounded-xl p-6 space-y-2 text-sm">
          <div>
            <strong>Name:</strong> {user?.full_name}
          </div>
          <div>
            <strong>Role:</strong> <span className="text-[#0D9488] font-medium">{user?.role}</span>
          </div>
          <div>
            <strong>Hospital:</strong> {user?.hospital_name || "Regional Hub"}
          </div>
        </div>

        <form onSubmit={handleChangePassword} className="bg-white border border-[#E5E7EB] rounded-xl p-6 space-y-4">
          <h3 className="text-sm font-bold text-[#1F2937] flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-[#2563EB]" /> Change Password
          </h3>
          <div>
            <label className="block text-xs font-medium mb-1">Current Password</label>
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-[#E5E7EB] rounded-lg"
            />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">New Password (min 8 chars)</label>
            <input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-[#E5E7EB] rounded-lg"
            />
          </div>
          <button type="submit" className="px-4 py-2 bg-[#2563EB] text-white text-xs font-medium rounded-lg">
            Update Password
          </button>
        </form>
      </div>
    </AppShell>
  );
}
