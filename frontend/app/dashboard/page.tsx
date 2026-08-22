"use client";

import useSWR from "swr";
import {
  AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell,
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import { DollarSign, TrendingUp, ShoppingCart, Truck, AlertTriangle, Package } from "lucide-react";
import KPICard from "@/components/KPICard";
import PageHeader from "@/components/PageHeader";
import {
  fetchKPIs, fetchRevenueTrend, fetchOrdersByRegion,
  fetchOrdersByStatus, fetchDelayTrend, fetchTopProducts,
} from "@/lib/api";

const COLORS = ["#6366F1", "#8B5CF6", "#10B981", "#F59E0B", "#EF4444", "#06B6D4"];

function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="bg-surface border border-border rounded-xl p-5">
      <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">{title}</h3>
      {children}
    </div>
  );
}

export default function DashboardPage() {
  const { data: kpis } = useSWR("kpis", fetchKPIs);
  const { data: revenue } = useSWR("revenue", () => fetchRevenueTrend("month"));
  const { data: regions } = useSWR("regions", fetchOrdersByRegion);
  const { data: statuses } = useSWR("statuses", fetchOrdersByStatus);
  const { data: delays } = useSWR("delays", fetchDelayTrend);
  const { data: products } = useSWR("top-products", fetchTopProducts);

  const k = kpis as any;

  return (
    <div>
      <PageHeader
        title="Supply Chain Dashboard"
        subtitle="Vue globale des opérations et performances"
        icon={<TrendingUp size={18} />}
      />

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4 mb-6">
        <KPICard
          title="Chiffre d'affaires"
          value={k ? `$${(k.total_revenue / 1e6).toFixed(2)}M` : "—"}
          icon={<DollarSign size={18} />}
          color="primary"
        />
        <KPICard
          title="Profit"
          value={k ? `$${(k.total_profit / 1e6).toFixed(2)}M` : "—"}
          icon={<TrendingUp size={18} />}
          color="success"
        />
        <KPICard
          title="Commandes"
          value={k ? k.total_orders.toLocaleString() : "—"}
          icon={<ShoppingCart size={18} />}
          color="primary"
        />
        <KPICard
          title="Articles vendus"
          value={k ? k.total_items.toLocaleString() : "—"}
          icon={<Package size={18} />}
          color="primary"
        />
        <KPICard
          title="Taux de retard"
          value={k ? `${k.delay_rate.toFixed(1)}%` : "—"}
          icon={<AlertTriangle size={18} />}
          color="warning"
        />
        <KPICard
          title="Délai moyen"
          value={k ? `${k.avg_shipping_days}j` : "—"}
          icon={<Truck size={18} />}
          color="danger"
        />
      </div>

      {/* Row 1: Revenue trend + Delay trend */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 mb-4">
        <Card title="Chiffre d'affaires & Profit mensuel">
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={(revenue as any[]) ?? []}>
              <defs>
                <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366F1" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#6366F1" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="profGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10B981" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
              <XAxis dataKey="period" tick={{ fontSize: 10 }} stroke="#2D3748" />
              <YAxis tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} tick={{ fontSize: 10 }} stroke="#2D3748" />
              <Tooltip formatter={(v: number) => [`$${v.toFixed(0)}`, ""]} contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }} />
              <Legend />
              <Area type="monotone" dataKey="revenue" stroke="#6366F1" fill="url(#revGrad)" name="Revenue" strokeWidth={2} />
              <Area type="monotone" dataKey="profit" stroke="#10B981" fill="url(#profGrad)" name="Profit" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </Card>

        <Card title="Taux de retard mensuel (%)">
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={(delays as any[]) ?? []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
              <XAxis dataKey="period" tick={{ fontSize: 10 }} stroke="#2D3748" />
              <YAxis domain={[0, 100]} tickFormatter={(v) => `${v}%`} tick={{ fontSize: 10 }} stroke="#2D3748" />
              <Tooltip formatter={(v: number) => [`${v.toFixed(1)}%`, "Retard"]} contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }} />
              <Line type="monotone" dataKey="delay_rate" stroke="#F59E0B" strokeWidth={2} dot={false} name="Retard %" />
            </LineChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Row 2: Orders by region + status + top products */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card title="Commandes par région">
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={(regions as any[]) ?? []} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
              <XAxis type="number" tick={{ fontSize: 10 }} stroke="#2D3748" />
              <YAxis dataKey="region" type="category" tick={{ fontSize: 9 }} width={90} stroke="#2D3748" />
              <Tooltip contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }} />
              <Bar dataKey="orders" fill="#6366F1" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>

        <Card title="Statut des commandes">
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie
                data={(statuses as any[]) ?? []}
                dataKey="count"
                nameKey="status"
                cx="50%"
                cy="50%"
                outerRadius={80}
                innerRadius={45}
                paddingAngle={3}
              >
                {((statuses as any[]) ?? []).map((_: any, i: number) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }} />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </Card>

        <Card title="Top produits par revenu">
          <div className="space-y-2">
            {((products as any[]) ?? []).slice(0, 7).map((p: any, i: number) => (
              <div key={i} className="flex items-center gap-2">
                <span className="text-xs text-text-muted w-4">{i + 1}</span>
                <div className="flex-1 min-w-0">
                  <p className="text-xs text-text truncate">{p.product}</p>
                  <div className="mt-0.5 bg-surface-2 rounded-full h-1.5 w-full">
                    <div
                      className="h-1.5 rounded-full bg-primary"
                      style={{ width: `${(p.revenue / ((products as any[])[0]?.revenue ?? 1)) * 100}%` }}
                    />
                  </div>
                </div>
                <span className="text-xs text-text-muted">${(p.revenue / 1000).toFixed(1)}k</span>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
