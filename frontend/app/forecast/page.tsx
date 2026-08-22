"use client";

import { useState } from "react";
import useSWR from "swr";
import {
  ComposedChart, Bar, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, AreaChart, Area,
} from "recharts";
import { TrendingUp } from "lucide-react";
import PageHeader from "@/components/PageHeader";
import { fetchForecastOptions, fetchForecastDemand, fetchHistoricalDemand } from "@/lib/api";

function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="bg-surface border border-border rounded-xl p-5">
      <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">{title}</h3>
      {children}
    </div>
  );
}

export default function ForecastPage() {
  const [category, setCategory] = useState("");
  const [market, setMarket] = useState("");
  const [horizon, setHorizon] = useState(30);

  const { data: options } = useSWR("forecast-options", fetchForecastOptions);
  const { data: historical } = useSWR("historical-demand", fetchHistoricalDemand);
  const { data: forecast, isLoading } = useSWR(
    ["forecast", category, market, horizon],
    () => fetchForecastDemand({ category, market, horizon })
  );

  const opts = options as any;
  const fc = forecast as any;
  const hist = historical as any[];

  // Build chart data: last 12 months of historical + forecast
  const histFiltered = (hist ?? [])
    .filter((d: any) => !category || d.category === category)
    .slice(-48);

  const combinedData = [
    ...histFiltered.map((d: any) => ({
      period: d.period,
      historical: d.quantity,
      forecast: null as number | null,
    })),
    ...(fc?.forecast ?? []).map((d: any) => ({
      period: d.date,
      historical: null as number | null,
      forecast: d.predicted_quantity,
    })),
  ];

  return (
    <div>
      <PageHeader
        title="Demand Forecast"
        subtitle="Prévisions de la demande par produit, catégorie et région"
        icon={<TrendingUp size={18} />}
      />

      {/* Filters */}
      <div className="bg-surface border border-border rounded-xl p-4 mb-6 flex flex-wrap gap-4">
        <div className="flex flex-col gap-1 min-w-[160px]">
          <label className="text-xs text-text-muted font-medium">Catégorie</label>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="bg-surface-2 border border-border rounded-lg px-3 py-2 text-sm text-text focus:outline-none focus:border-primary"
          >
            <option value="">Toutes les catégories</option>
            {(opts?.categories ?? []).map((c: string) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>

        <div className="flex flex-col gap-1 min-w-[140px]">
          <label className="text-xs text-text-muted font-medium">Marché</label>
          <select
            value={market}
            onChange={(e) => setMarket(e.target.value)}
            className="bg-surface-2 border border-border rounded-lg px-3 py-2 text-sm text-text focus:outline-none focus:border-primary"
          >
            <option value="">Tous les marchés</option>
            {(opts?.markets ?? []).map((m: string) => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>
        </div>

        <div className="flex flex-col gap-1">
          <label className="text-xs text-text-muted font-medium">Horizon</label>
          <div className="flex gap-2">
            {[7, 30, 90].map((h) => (
              <button
                key={h}
                onClick={() => setHorizon(h)}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                  horizon === h
                    ? "bg-primary text-white"
                    : "bg-surface-2 text-text-muted hover:text-text border border-border"
                }`}
              >
                {h}j
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 mb-4">
        <Card title={`Prévision ${horizon} jours — ${fc?.category ?? "..."} · ${fc?.market ?? "..."}`}>
          {isLoading ? (
            <div className="h-[220px] flex items-center justify-center text-text-muted text-sm">Calcul en cours...</div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <ComposedChart data={combinedData.slice(-24)}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
                <XAxis dataKey="period" tick={{ fontSize: 9 }} stroke="#2D3748" />
                <YAxis tick={{ fontSize: 10 }} stroke="#2D3748" />
                <Tooltip contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }} />
                <Legend />
                <Bar dataKey="historical" fill="#4B5563" name="Historique" radius={[2, 2, 0, 0]} />
                <Line type="monotone" dataKey="forecast" stroke="#6366F1" strokeWidth={2.5} dot={false} name="Prévision" connectNulls />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </Card>

        <Card title="Prévision détaillée (quantité/semaine)">
          <div className="overflow-auto max-h-[220px]">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left py-2 text-text-muted font-medium text-xs">Date</th>
                  <th className="text-left py-2 text-text-muted font-medium text-xs">Semaine</th>
                  <th className="text-right py-2 text-text-muted font-medium text-xs">Qté prévue</th>
                </tr>
              </thead>
              <tbody>
                {(fc?.forecast ?? []).map((row: any, i: number) => (
                  <tr key={i} className="border-b border-border/50 hover:bg-surface-2">
                    <td className="py-2 text-xs text-text">{row.date}</td>
                    <td className="py-2 text-xs text-text-muted">S{row.week}</td>
                    <td className="py-2 text-xs text-right font-mono text-primary">
                      {row.predicted_quantity.toFixed(0)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      <Card title="Demande historique par catégorie (mensuel)">
        <ResponsiveContainer width="100%" height={240}>
          <AreaChart data={histFiltered.slice(-24)}>
            <defs>
              <linearGradient id="histGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#8B5CF6" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#8B5CF6" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
            <XAxis dataKey="period" tick={{ fontSize: 9 }} stroke="#2D3748" />
            <YAxis tick={{ fontSize: 10 }} stroke="#2D3748" />
            <Tooltip contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }} />
            <Area type="monotone" dataKey="quantity" stroke="#8B5CF6" fill="url(#histGrad)" name="Quantité" strokeWidth={2} />
          </AreaChart>
        </ResponsiveContainer>
      </Card>
    </div>
  );
}
