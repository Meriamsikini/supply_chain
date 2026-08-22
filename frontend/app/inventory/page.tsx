"use client";

import useSWR from "swr";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import { Package, AlertTriangle, TrendingDown, RefreshCw } from "lucide-react";
import KPICard from "@/components/KPICard";
import PageHeader from "@/components/PageHeader";
import { fetchInventoryRisks, fetchInventorySummary } from "@/lib/api";

function riskBadge(score: number) {
  if (score > 0.6) return <span className="px-2 py-0.5 rounded-full text-xs bg-danger/10 text-danger font-medium">Élevé</span>;
  if (score > 0.35) return <span className="px-2 py-0.5 rounded-full text-xs bg-warning/10 text-warning font-medium">Moyen</span>;
  return <span className="px-2 py-0.5 rounded-full text-xs bg-success/10 text-success font-medium">Faible</span>;
}

export default function InventoryPage() {
  const { data: risks } = useSWR("inv-risks", () => fetchInventoryRisks(50));
  const { data: summary } = useSWR("inv-summary", fetchInventorySummary);

  const rows = (risks as any[]) ?? [];
  const s = summary as any;

  const chartData = rows.slice(0, 10).map((r: any) => ({
    product: (r.product ?? "").slice(0, 20),
    reorder: r.reorder_point,
    safety: r.safety_stock,
    avg_demand: r.avg_demand,
  }));

  return (
    <div>
      <PageHeader
        title="Inventory Optimization"
        subtitle="Risques de rupture, surstock et recommandations de réapprovisionnement"
        icon={<Package size={18} />}
      />

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <KPICard
          title="Produits actifs"
          value={s?.total_products ?? "—"}
          icon={<Package size={18} />}
          color="primary"
        />
        <KPICard
          title="Risque élevé"
          value={s?.high_risk_count ?? "—"}
          icon={<AlertTriangle size={18} />}
          color="danger"
        />
        <KPICard
          title="Surstock détecté"
          value={s?.overstock_count ?? "—"}
          icon={<TrendingDown size={18} />}
          color="warning"
        />
        <KPICard
          title="Stock sécu. moyen"
          value={s ? `${s.avg_safety_stock} unités` : "—"}
          icon={<RefreshCw size={18} />}
          color="success"
        />
      </div>

      {/* Chart */}
      <div className="bg-surface border border-border rounded-xl p-5 mb-4">
        <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
          Top 10 produits — Seuils de réapprovisionnement
        </h3>
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={chartData} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
            <XAxis type="number" tick={{ fontSize: 10 }} stroke="#2D3748" />
            <YAxis dataKey="product" type="category" tick={{ fontSize: 9 }} width={145} stroke="#2D3748" />
            <Tooltip contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }} />
            <Legend />
            <Bar dataKey="avg_demand" fill="#6366F1" name="Demande moy." radius={[0, 4, 4, 0]} />
            <Bar dataKey="safety" fill="#F59E0B" name="Stock sécu." radius={[0, 4, 4, 0]} />
            <Bar dataKey="reorder" fill="#EF4444" name="Point commande" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Table */}
      <div className="bg-surface border border-border rounded-xl p-5">
        <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
          Produits à surveiller
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border">
                <th className="text-left py-2 pr-4 text-text-muted font-medium text-xs">Produit</th>
                <th className="text-left py-2 pr-4 text-text-muted font-medium text-xs">Catégorie</th>
                <th className="text-right py-2 pr-4 text-text-muted font-medium text-xs">Dem. moy.</th>
                <th className="text-right py-2 pr-4 text-text-muted font-medium text-xs">σ Dem.</th>
                <th className="text-right py-2 pr-4 text-text-muted font-medium text-xs">Stock sécu.</th>
                <th className="text-right py-2 pr-4 text-text-muted font-medium text-xs">Point cmd.</th>
                <th className="text-right py-2 pr-4 text-text-muted font-medium text-xs">Délai (j)</th>
                <th className="text-right py-2 text-text-muted font-medium text-xs">Risque</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r: any, i: number) => (
                <tr key={i} className="border-b border-border/50 hover:bg-surface-2 transition-colors">
                  <td className="py-2 pr-4 text-xs text-text max-w-[180px] truncate">{r.product}</td>
                  <td className="py-2 pr-4 text-xs text-text-muted">{r.category ?? "—"}</td>
                  <td className="py-2 pr-4 text-xs text-right font-mono text-text">{(r.avg_demand ?? 0).toFixed(1)}</td>
                  <td className="py-2 pr-4 text-xs text-right font-mono text-text-muted">{(r.std_demand ?? 0).toFixed(1)}</td>
                  <td className="py-2 pr-4 text-xs text-right font-mono text-warning">{(r.safety_stock ?? 0).toFixed(1)}</td>
                  <td className="py-2 pr-4 text-xs text-right font-mono text-danger">{(r.reorder_point ?? 0).toFixed(1)}</td>
                  <td className="py-2 pr-4 text-xs text-right text-text-muted">{(r.avg_lead_time ?? 0).toFixed(1)}</td>
                  <td className="py-2 text-right">{riskBadge(r.stockout_risk_score ?? 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
