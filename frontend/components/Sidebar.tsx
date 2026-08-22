"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  TrendingUp,
  Truck,
  Package,
  Globe,
  Activity,
  Layers,
} from "lucide-react";

const nav = [
  { href: "/dashboard", label: "Dashboard", icon: BarChart3 },
  { href: "/forecast", label: "Demand Forecast", icon: TrendingUp },
  { href: "/delivery", label: "Delivery Prediction", icon: Truck },
  { href: "/inventory", label: "Inventory", icon: Package },
  { href: "/analytics", label: "Web Analytics", icon: Globe },
  { href: "/monitoring", label: "Model Monitoring", icon: Activity },
];

export default function Sidebar() {
  const path = usePathname();
  return (
    <aside className="w-60 bg-surface border-r border-border flex flex-col shrink-0">
      <div className="px-5 py-5 border-b border-border">
        <div className="flex items-center gap-2">
          <Layers className="text-primary" size={22} />
          <span className="font-bold text-sm tracking-wide text-text">SupplyChain BI</span>
        </div>
        <p className="text-xs text-text-muted mt-1">Analytics Platform</p>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1">
        {nav.map(({ href, label, icon: Icon }) => {
          const active = path === href || path.startsWith(href + "/");
          return (
            <Link
              key={href}
              href={href}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                active
                  ? "bg-primary text-white"
                  : "text-text-muted hover:bg-surface-2 hover:text-text"
              }`}
            >
              <Icon size={17} />
              {label}
            </Link>
          );
        })}
      </nav>

      <div className="px-5 py-4 border-t border-border">
        <p className="text-xs text-text-muted">v1.0 · XGBoost · BigQuery</p>
      </div>
    </aside>
  );
}
