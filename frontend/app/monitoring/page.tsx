"use client";

import { useState } from "react";
import useSWR from "swr";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import { Activity, CheckCircle, Clock, Zap } from "lucide-react";
import KPICard from "@/components/KPICard";
import PageHeader from "@/components/PageHeader";
import { fetchModels, fetchModelMetrics, fetchTrainingHistory, fetchExperiments } from "@/lib/api";

function MetricBadge({ label, value, unit = "" }: { label: string; value: number; unit?: string }) {
  return (
    <div className="bg-surface-2 rounded-lg p-3 text-center">
      <p className="text-xs text-text-muted">{label}</p>
      <p className="text-lg font-bold text-text mt-1">{value.toFixed(3)}{unit}</p>
    </div>
  );
}

export default function MonitoringPage() {
  const [selected, setSelected] = useState("delivery_delay");
  const { data: models } = useSWR("mon-models", fetchModels);
  const { data: metrics } = useSWR(["mon-metrics", selected], () => fetchModelMetrics(selected));
  const { data: history } = useSWR("mon-history", fetchTrainingHistory);
  const { data: experiments } = useSWR("mon-experiments", fetchExperiments);

  const m = metrics as any;
  const modelList = (models as any[]) ?? [];
  const histData = (history as any[]) ?? [];
  const expData = (experiments as any[]) ?? [];
  const isClassifier = selected === "delivery_delay";

  // Build bar chart data for splits
  const splitMetrics = m?.metrics
    ? Object.entries(m.metrics).map(([split, vals]: [string, any]) => ({
        split,
        ...(isClassifier
          ? { accuracy: vals.accuracy, f1: vals.f1, roc_auc: vals.roc_auc }
          : { rmse: vals.rmse, mae: vals.mae, r2: vals.r2 }),
      }))
    : [];

  const featImportances = (m?.feature_importances ?? []).slice(0, 10);

  return (
    <div>
      <PageHeader
        title="Model Monitoring"
        subtitle="Performances, historique des entraînements et expériences MLflow"
        icon={<Activity size={18} />}
      />

      {/* Model selector */}
      <div className="flex gap-3 mb-6">
        {modelList.map((mod: any) => (
          <button
            key={mod.name}
            onClick={() => setSelected(mod.name)}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium border transition-all ${
              selected === mod.name
                ? "bg-primary border-primary text-white"
                : "bg-surface border-border text-text-muted hover:text-text"
            }`}
          >
            <CheckCircle size={14} />
            {mod.name.replace(/_/g, " ")}
            <span className={`text-xs px-1.5 py-0.5 rounded ${mod.status === "active" ? "bg-success/20 text-success" : "bg-muted/20 text-muted"}`}>
              {mod.status}
            </span>
          </button>
        ))}
      </div>

      {/* Metrics grid */}
      {m?.metrics && (
        <div className="bg-surface border border-border rounded-xl p-5 mb-4">
          <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
            Métriques — {selected.replace(/_/g, " ")}
          </h3>
          <div className="grid grid-cols-3 gap-4 mb-4">
            {isClassifier ? (
              <>
                <MetricBadge label="Accuracy (test)" value={m.metrics.test?.accuracy ?? 0} />
                <MetricBadge label="F1-Score (test)" value={m.metrics.test?.f1 ?? 0} />
                <MetricBadge label="ROC-AUC (test)" value={m.metrics.test?.roc_auc ?? 0} />
              </>
            ) : (
              <>
                <MetricBadge label="RMSE (test)" value={m.metrics.test?.rmse ?? 0} />
                <MetricBadge label="MAE (test)" value={m.metrics.test?.mae ?? 0} />
                <MetricBadge label="R² (test)" value={m.metrics.test?.r2 ?? 0} />
              </>
            )}
          </div>

          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={splitMetrics}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
              <XAxis dataKey="split" tick={{ fontSize: 11 }} stroke="#2D3748" />
              <YAxis domain={[0, 1]} tick={{ fontSize: 10 }} stroke="#2D3748" />
              <Tooltip contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }} />
              <Legend />
              {isClassifier ? (
                <>
                  <Bar dataKey="accuracy" fill="#6366F1" name="Accuracy" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="f1" fill="#8B5CF6" name="F1" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="roc_auc" fill="#10B981" name="ROC-AUC" radius={[4, 4, 0, 0]} />
                </>
              ) : (
                <>
                  <Bar dataKey="r2" fill="#6366F1" name="R²" radius={[4, 4, 0, 0]} />
                </>
              )}
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 mb-4">
        {/* Feature importances */}
        {featImportances.length > 0 && (
          <div className="bg-surface border border-border rounded-xl p-5">
            <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
              Feature Importance
            </h3>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={featImportances} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
                <XAxis type="number" tick={{ fontSize: 10 }} stroke="#2D3748" />
                <YAxis dataKey="feature" type="category" tick={{ fontSize: 9 }} width={130} stroke="#2D3748" />
                <Tooltip contentStyle={{ background: "#1A1F2E", border: "1px solid #2D3748" }} />
                <Bar dataKey="importance" fill="#6366F1" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}

        {/* Training history */}
        <div className="bg-surface border border-border rounded-xl p-5">
          <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
            Historique des entraînements
          </h3>
          <div className="space-y-2">
            {histData.map((run: any, i: number) => (
              <div key={i} className="flex items-center gap-3 p-3 bg-surface-2 rounded-lg">
                <div className={`w-2 h-2 rounded-full ${run.status === "success" ? "bg-success" : "bg-danger"}`} />
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-medium text-text">{run.model.replace(/_/g, " ")}</p>
                  <p className="text-xs text-text-muted">{run.run_id} · {run.date}</p>
                </div>
                <div className="text-right">
                  {run.accuracy && <p className="text-xs text-primary font-mono">acc {run.accuracy.toFixed(3)}</p>}
                  {run.rmse && <p className="text-xs text-primary font-mono">rmse {run.rmse.toFixed(1)}</p>}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Experiments */}
      <div className="bg-surface border border-border rounded-xl p-5">
        <h3 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4">
          Expériences MLflow
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border">
                <th className="text-left py-2 pr-4 text-text-muted font-medium text-xs">ID</th>
                <th className="text-left py-2 pr-4 text-text-muted font-medium text-xs">Nom</th>
                <th className="text-left py-2 pr-4 text-text-muted font-medium text-xs">Modèle</th>
                <th className="text-right py-2 pr-4 text-text-muted font-medium text-xs">n_estimators</th>
                <th className="text-right py-2 pr-4 text-text-muted font-medium text-xs">max_depth</th>
                <th className="text-right py-2 pr-4 text-text-muted font-medium text-xs">lr</th>
                <th className="text-right py-2 pr-4 text-text-muted font-medium text-xs">Métrique</th>
                <th className="text-right py-2 text-text-muted font-medium text-xs">Valeur</th>
              </tr>
            </thead>
            <tbody>
              {expData.map((exp: any, i: number) => (
                <tr key={i} className="border-b border-border/50 hover:bg-surface-2">
                  <td className="py-2 pr-4 text-xs font-mono text-text-muted">{exp.experiment_id}</td>
                  <td className="py-2 pr-4 text-xs text-text">{exp.name}</td>
                  <td className="py-2 pr-4 text-xs text-primary">{exp.model_type}</td>
                  <td className="py-2 pr-4 text-xs text-right font-mono text-text">{exp.n_estimators}</td>
                  <td className="py-2 pr-4 text-xs text-right font-mono text-text">{exp.max_depth}</td>
                  <td className="py-2 pr-4 text-xs text-right font-mono text-text">{exp.learning_rate}</td>
                  <td className="py-2 pr-4 text-xs text-right text-text-muted">{exp.best_metric}</td>
                  <td className="py-2 text-xs text-right font-mono text-success">{exp.best_value.toFixed(3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
