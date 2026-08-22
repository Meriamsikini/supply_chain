const BASE = "/api";

export async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, options);
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

// Dashboard
export const fetchKPIs = () => apiFetch("/dashboard/kpis");
export const fetchRevenueTrend = (g = "month") => apiFetch(`/dashboard/revenue-trend?granularity=${g}`);
export const fetchOrdersByRegion = () => apiFetch("/dashboard/orders-by-region");
export const fetchOrdersByStatus = () => apiFetch("/dashboard/orders-by-status");
export const fetchDelayTrend = () => apiFetch("/dashboard/delay-trend");
export const fetchTopProducts = () => apiFetch("/dashboard/top-products");

// Forecast
export const fetchForecastOptions = () => apiFetch("/forecast/options");
export const fetchForecastDemand = (params: Record<string, string | number>) =>
  apiFetch(`/forecast/demand?${new URLSearchParams(params as Record<string, string>)}`);
export const fetchHistoricalDemand = () => apiFetch("/forecast/historical");

// Delivery
export const fetchDeliveryOptions = () => apiFetch("/delivery/options");
export const predictDelivery = (body: Record<string, unknown>) =>
  apiFetch("/delivery/predict", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

// Inventory
export const fetchInventoryRisks = (top_n = 50) => apiFetch(`/inventory/risks?top_n=${top_n}`);
export const fetchInventorySummary = () => apiFetch("/inventory/summary");

// Analytics
export const fetchAnalyticsSummary = () => apiFetch("/analytics/summary");
export const fetchTrafficTrend = () => apiFetch("/analytics/traffic-trend");
export const fetchTopProductsAnalytics = () => apiFetch("/analytics/top-products");
export const fetchFunnel = () => apiFetch("/analytics/funnel");
export const fetchByMarket = () => apiFetch("/analytics/by-market");

// Monitoring
export const fetchModels = () => apiFetch("/monitoring/models");
export const fetchModelMetrics = (name: string) => apiFetch(`/monitoring/metrics/${name}`);
export const fetchTrainingHistory = () => apiFetch("/monitoring/history");
export const fetchExperiments = () => apiFetch("/monitoring/experiments");
