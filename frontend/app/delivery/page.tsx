"use client";

import { useState } from "react";
import useSWR from "swr";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
} from "recharts";
import { Truck, AlertTriangle, CheckCircle } from "lucide-react";
import PageHeader from "@/components/PageHeader";
import { fetchDeliveryOptions, predictDelivery } from "@/lib/api";

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <label className="text-xs text-text-muted font-medium">{label}</label>
      {children}
    </div>
  );
}

const selectCls = "bg-surface-2 border border-border rounded-lg px-3 py-2 text-sm text-text focus:outline-none focus:border-primary";
const inputCls = "bg-surface-2 border border-border rounded-lg px-3 py-2 text-sm text-text focus:outline-none focus:border-primary";

export default function DeliveryPage() {
  const { data: options } = useSWR("delivery-options", fetchDeliveryOptions);
  const opts = options as any;

  const [form, setForm] = useState({
    shipping_mode: "Standard Class",
    market: "USCA",
    order_region: "Central US",
    order_country: "United States",
    category_name: "Fishing",
    department_name: "Fan Shop",
    product_name: "Product",
    customer_segment: "Consumer",
    order_item_quantity: 2,
    order_item_discount_rate: 0.0,
    sales: 160.0,
    days_for_shipment_scheduled: 3,
  });

  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.type === "number" ? parseFloat(e.target.value) : e.target.value }));

  const submit = async () => {
    setLoading(true);
    try {
      const res = await predictDelivery(form);
      setResult(res);
    } finally {
      setLoading(false);
    }
  };

  const prob = result?.delay_probability ?? 0;
  const isLate = result?.prediction === 1;
  const shap = result?.shap_values ?? result?.contributions ?? [];

  const shapData = shap.map((s: any) => ({
    feature: s.feature,
    value: s.shap_value ?? s.contribution ?? 0,
  }));

  return (
    <div>
      <PageHeader
        title="Delivery Prediction"
        subtitle="Probabilité de retard et facteurs explicatifs (SHAP)"
        icon={<Truck size={18} />}
      />

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Form */}
        <div className="bg-surface border border-border rounded-xl p-5">
          <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
            Détails de la commande
          </h3>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Mode de livraison">
              <select value={form.shipping_mode} onChange={set("shipping_mode")} className={selectCls}>
                {(opts?.shipping_modes ?? ["Standard Class", "Second Class", "First Class", "Same Day"]).map((v: string) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            </Field>

            <Field label="Marché">
              <select value={form.market} onChange={set("market")} className={selectCls}>
                {(opts?.markets ?? ["USCA", "Europe", "LATAM", "Pacific Asia", "Africa"]).map((v: string) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            </Field>

            <Field label="Région">
              <select value={form.order_region} onChange={set("order_region")} className={selectCls}>
                {(opts?.order_regions ?? ["Central US"]).map((v: string) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            </Field>

            <Field label="Pays">
              <select value={form.order_country} onChange={set("order_country")} className={selectCls}>
                {(opts?.order_countries ?? ["United States"]).map((v: string) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            </Field>

            <Field label="Catégorie">
              <select value={form.category_name} onChange={set("category_name")} className={selectCls}>
                {(opts?.categories ?? ["Fishing"]).map((v: string) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            </Field>

            <Field label="Département">
              <select value={form.department_name} onChange={set("department_name")} className={selectCls}>
                {(opts?.departments ?? ["Fan Shop"]).map((v: string) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            </Field>

            <Field label="Segment client">
              <select value={form.customer_segment} onChange={set("customer_segment")} className={selectCls}>
                {(opts?.customer_segments ?? ["Consumer", "Corporate", "Home Office"]).map((v: string) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            </Field>

            <Field label="Jours prévus">
              <input type="number" value={form.days_for_shipment_scheduled} onChange={set("days_for_shipment_scheduled")} className={inputCls} min={0} />
            </Field>

            <Field label="Quantité">
              <input type="number" value={form.order_item_quantity} onChange={set("order_item_quantity")} className={inputCls} min={1} />
            </Field>

            <Field label="Taux de remise">
              <input type="number" value={form.order_item_discount_rate} onChange={set("order_item_discount_rate")} className={inputCls} step={0.01} min={0} max={1} />
            </Field>

            <Field label="Ventes ($)">
              <input type="number" value={form.sales} onChange={set("sales")} className={inputCls} min={0} />
            </Field>
          </div>

          <button
            onClick={submit}
            disabled={loading}
            className="mt-5 w-full bg-primary hover:bg-primary-dark text-white font-semibold py-2.5 rounded-lg transition-colors disabled:opacity-60"
          >
            {loading ? "Prédiction en cours..." : "Prédire le risque de retard"}
          </button>
        </div>

        {/* Results */}
        <div className="space-y-4">
          {/* Gauge */}
          <div className="bg-surface border border-border rounded-xl p-5">
            <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
              Résultat
            </h3>
            {!result ? (
              <div className="flex flex-col items-center justify-center h-[160px] text-text-muted text-sm">
                Remplissez le formulaire et cliquez sur Prédire
              </div>
            ) : (
              <div className="flex flex-col items-center gap-4">
                <div className="relative w-40 h-40">
                  <svg viewBox="0 0 36 36" className="w-full h-full -rotate-90">
                    <circle cx="18" cy="18" r="15.9" fill="none" stroke="#2D3748" strokeWidth="3" />
                    <circle
                      cx="18" cy="18" r="15.9" fill="none"
                      stroke={isLate ? "#EF4444" : "#10B981"}
                      strokeWidth="3"
                      strokeDasharray={`${prob} ${100 - prob}`}
                      strokeLinecap="round"
                    />
                  </svg>
                  <div className="absolute inset-0 flex flex-col items-center justify-center">
                    <span className="text-3xl font-bold text-text">{prob.toFixed(0)}%</span>
                    <span className="text-xs text-text-muted">risque</span>
                  </div>
                </div>

                <div className={`flex items-center gap-2 px-4 py-2 rounded-full text-sm font-semibold ${
                  isLate ? "bg-danger/10 text-danger" : "bg-success/10 text-success"
                }`}>
                  {isLate ? <AlertTriangle size={16} /> : <CheckCircle size={16} />}
                  {result.label}
                </div>
              </div>
            )}
          </div>

          {/* SHAP */}
          {shapData.length > 0 && (
            <div className="bg-surface border border-border rounded-xl p-5">
              <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
                Facteurs explicatifs (SHAP)
              </h3>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={shapData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
                  <XAxis type="number" tick={{ fontSize: 10 }} stroke="#2D3748" />
                  <YAxis dataKey="feature" type="category" tick={{ fontSize: 9 }} width={130} stroke="#2D3748" />
                  <Tooltip contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }} />
                  <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                    {shapData.map((d: any, i: number) => (
                      <Cell key={i} fill={d.value >= 0 ? "#EF4444" : "#10B981"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <p className="text-xs text-text-muted mt-2">
                Rouge = augmente le risque · Vert = réduit le risque
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
