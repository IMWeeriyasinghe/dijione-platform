"use client";

import { LogOut } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useAuth, useAuthorizedImage } from "@dijione/auth-client";
import { Avatar } from "../ui/Avatar";
import { ThemeToggle } from "./ThemeToggle";

export function UserMenu() {
  const { user, logout } = useAuth();
  // The signed-in person's Microsoft 365 photo, served by platform-api; initials when there is none.
  const photo = useAuthorizedImage(user ? "/api/auth/me/photo" : null);
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function onClickOutside(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  if (!user) return null;

  return (
    <div className="relative" ref={ref}>
      <button
        onClick={() => setOpen((o) => !o)}
        aria-label="User menu"
        aria-expanded={open}
        className="flex items-center gap-2 rounded-full p-0.5 hover:bg-dt-surface-warm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-dt-orange"
      >
        <Avatar name={user.full_name} color={user.avatar_color} size={32} src={photo} />
      </button>
      {open && (
        <div className="absolute right-0 z-40 mt-2 w-64 rounded-2xl border border-dt-border bg-dt-surface p-2 shadow-xl">
          <div className="px-3 py-2">
            <p className="truncate text-sm font-semibold text-dt-text-primary">{user.full_name}</p>
            <p className="truncate text-xs text-dt-text-secondary">{user.title ?? user.email}</p>
          </div>
          <div className="my-1 h-px bg-dt-border" />
          {/* Appearance preference */}
          <div className="px-3 py-2">
            <p className="mb-1.5 text-xs font-medium text-dt-text-secondary">Appearance</p>
            <ThemeToggle />
          </div>
          <div className="my-1 h-px bg-dt-border" />
          <button
            onClick={logout}
            className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-sm text-dt-danger hover:bg-dt-surface-warm"
          >
            <LogOut className="size-4" />
            Switch persona
          </button>
        </div>
      )}
    </div>
  );
}
