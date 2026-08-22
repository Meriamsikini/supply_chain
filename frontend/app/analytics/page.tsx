"use client";

import useSWR from "swr";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  FunnelChart, Funnel, LabelList, AreaChart, Area,
} from "recharts";
import { Globe, Users, MousePointerClick, ShoppingBag } from "lucide-react";
import KPICard from "@/components/KPICard";
import PageHeader from "@/components/PageHeader";
import {
  fetchAnalyticsSummary, fetchTrafficTrend, fetchTopProductsAnalytics,
  fetchFunnel, fetchByMarket,
} from "@/lib/api";

const FUNNEL_COLORS = ["#6366F1", "#7C3AED", "#9333EA", "#A855F7", "#C084FC", "#DDD6FE"];

export default function AnalyticsPage() {
  const { data: summary } = useSWR("an-summary", fetchAnalyticsSummary);
  const { data: traffic } = useSWR("an-traffic", fetchTrafficTrend);
  const { data: topProducts } = useSWR("an-products", fetchTopProductsAnalytics);
  const { data: funnel } = useSWR("an-funnel", fetchFunnel);
  const { data: byMarket } = useSWR("an-market", fetchByMarket);

  const s = summary as any;
  const funnelData = (funnel as any[]) ?? [];
  const trafficData = (traffic as any[]) ?? [];

  return (
    <div>
      <PageHeader
        title="Web Analytics"
        subtitle="Trafic, conversion et comportement des utilisateurs"
        icon={<Globe size={18} />}
      />

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <KPICard title="Total visites" value={s?.total_visits?.toLocaleString() ?? "—"} icon={<Globe size={18} />} color="primary" />
        <KPICard title="IP uniques" value={s?.unique_ips?.toLocaleString() ?? "—"} icon={<Users size={18} />} color="secondary" />
        <KPICard title="Taux d'erreur" value={s ? `${s.error_rate?.toFixed(1)}%` : "—"} icon={<MousePointerClick size={18} />} color="warning" />
        <KPICard title="Top pages" value={s?.top_pages?.length ?? "—"} icon={<ShoppingBag size={18} />} color="success" />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 mb-4">
        {/* Traffic trend */}
        <div className="bg-surface border border-border rounded-xl p-5">
          <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
            Trafic quotidien
          </h3>
          {trafficData.length === 0 ? (
            <div className="h-[220px] flex items-center justify-center text-text-muted text-sm">
              Données de trafic non disponibles
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={trafficData.slice(-60)}>
                <defs>
                  <linearGradient id="traffGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6366F1" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#6366F1" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
                <XAxis dataKey="period" tick={{ fontSize: 9 }} stroke="#2D3748" />
                <YAxis tick={{ fontSize: 10 }} stroke="#2D3748" />
                <Tooltip contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }} />
                <Area type="monotone" dataKey="visits" stroke="#6366F1" fill="url(#traffGrad)" name="Visites" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Funnel */}
        <div className="bg-surface border border-border rounded-xl p-5">
          <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
            Entonnoir de conversion
          </h3>
          <ResponsiveContainer width="100%" height={220}>
            <FunnelChart>
              <Tooltip contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }} />
              <Funnel dataKey="count" data={funnelData} isAnimationActive>
                <LabelList position="right" fill="#94A3B8" stroke="none" dataKey="stage" style={{ fontSize: 11 }} />
                {funnelData.map((_: any, i: number) => (
                  <LabelList key={i} position="center" fill="white" stroke="none" dataKey="count" style={{ fontSize: 10 }} />
                ))}
              </Funnel>
            </FunnelChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        {/* Top products */}
        <div className="bg-surface border border-border rounded-xl p-5">
          <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
            Top produits par revenu
          </h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={((topProducts as any[]) ?? []).slice(0, 8)} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
              <XAxis type="number" tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} tick={{ fontSize: 10 }} stroke="#2D3748" />
              <YAxis dataKey="product" type="category" tick={{ fontSize: 9 }} width={130} stroke="#2D3748" />
              <Tooltip
                formatter={(v: number) => [`$${v.toFixed(0)}`, "Revenue"]}
                contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }}
              />
              <Bar dataKey="revenue" fill="#8B5CF6" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* By market */}
        <div className="bg-surface border border-border rounded-xl p-5">
          <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
            Revenu par marché
          </h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={(byMarket as any[]) ?? []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
              <XAxis dataKey="market" tick={{ fontSize: 10 }} stroke="#2D3748" />
              <YAxis tickFormatter={(v) => `$${(v / 1e6).toFixed(1)}M`} tick={{ fontSize: 10 }} stroke="#2D3748" />
              <Tooltip
                formatter={(v: number) => [`$${(v / 1e6).toFixed(2)}M`, ""]}
                contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }}
              />
              <Legend />
              <Bar dataKey="revenue" fill="#6366F1" name="Revenue" radius={[4, 4, 0, 0]} />
              <Bar dataKey="orders" fill="#10B981" name="Orders" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Top pages table */}
      {(s?.top_pages ?? []).length > 0 && (
        <div className="bg-surface border border-border rounded-xl p-5 mt-4">
          <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">Pages les plus visitées</h3>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border">
                <th className="text-left py-2 text-text-muted font-medium text-xs">#</th>
                <th className="text-left py-2 text-text-muted font-medium text-xs">Page / URL</th>
                <th className="text-right py-2 text-text-muted font-medium text-xs">Visites</th>
              </tr>
            </thead>
            <tbody>
              {(s.top_pages ?? []).map((p: any, i: number) => (
                <tr key={i} className="border-b border-border/50 hover:bg-surface-2">
                  <td className="py-2 text-xs text-text-muted">{i + 1}</td>
                  <td className="py-2 text-xs text-text font-mono truncate max-w-[400px]">{p.page}</td>
                  <td className="py-2 text-xs text-right font-mono text-primary">{p.visits.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
