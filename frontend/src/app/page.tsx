'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { motion, AnimatePresence } from 'framer-motion';
import { TrendingUp, Users, DollarSign, Activity, CheckCircle } from 'lucide-react';
import { agentApi, dashboardApi } from '@/lib/api';
import { useAuth } from '@/lib/auth-context';

interface AgentSummaryRecent {
  agent_id: string;
  agent_name: string;
  input_preview: string;
  result_preview: string;
  timestamp: string;
  status: string;
}

interface AgentSummary {
  total_executions: number;
  agents_active: number;
  most_used_agent: { id: string; name: string; run_count: number } | null;
  last_activity: string | null;
  recent_results: AgentSummaryRecent[];
}

interface DashboardMetricPoint {
  month: string;
  value: number;
}

interface DashboardTopProduct {
  name: string;
  revenue: number;
  units: number;
}

interface DashboardMetrics {
  agents_total?: number;
  total_revenue: number;
  revenue_change_pct: number;
  pricing_accuracy: number;
  active_users: number;
  conversion_rate: number;
  growth: number;
  revenue_trend: DashboardMetricPoint[];
  dataset?: {
    name: string;
    records: number;
    date_start: string;
    date_end: string;
  };
  total_orders?: number;
  average_order_value?: number;
  inventory_health_score?: number;
  active_alerts?: number;
  top_products?: DashboardTopProduct[];
  forecast_highlights?: {
    best_model?: string;
    best_accuracy?: number;
    roi_uplift_pct?: number;
    top_feature?: string;
  };
}

interface PendingAction {
  id: string;
  description: string;
  suggestedBy: string;
  priority: 'high' | 'medium' | 'low';
}

export default function Dashboard() {
  const { authToken, isLoading: authLoading } = useAuth();
  const [agentSummary, setAgentSummary] = useState<AgentSummary | null>(null);
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [pendingActions, setPendingActions] = useState<PendingAction[]>([]);
  const [approvedActions, setApprovedActions] = useState<string[]>([]);

  useEffect(() => {
    if (authLoading) return;

    let isMounted = true;

    const fetchSummary = async () => {
      const [summaryResult, metricsResult] = await Promise.allSettled([
        authToken ? agentApi.getSummary() : Promise.reject(new Error('Agent summary requires authentication')),
        dashboardApi.getMetrics(),
      ]);

      if (!isMounted) return;

      if (summaryResult.status === 'fulfilled') {
        setAgentSummary(summaryResult.value.data as AgentSummary);
      } else if (authToken) {
        console.error('Failed to fetch agent summary:', summaryResult.reason);
      }

      if (metricsResult.status === 'fulfilled') {
        setMetrics(metricsResult.value.data as DashboardMetrics);
      } else {
        console.error('Failed to fetch dashboard metrics:', metricsResult.reason);
      }
    };

    void fetchSummary();
    const timer = window.setInterval(fetchSummary, 30000);

    return () => {
      isMounted = false;
      window.clearInterval(timer);
    };
  }, [authToken, authLoading]);

  const handleApproveAction = (actionId: string) => {
    setApprovedActions([...approvedActions, actionId]);
    setPendingActions(pendingActions.filter(a => a.id !== actionId));
  };

  const stats = [
    {
      name: 'Total Revenue',
      value: metrics ? `$${metrics.total_revenue.toLocaleString(undefined, { maximumFractionDigits: 0 })}` : '$0',
      change: metrics ? `${metrics.revenue_change_pct >= 0 ? '↑' : '↓'} ${Math.abs(metrics.revenue_change_pct).toFixed(2)}%` : '0%',
      icon: DollarSign,
      color: 'text-indigo-400'
    },
    {
      name: 'Customer Base',
      value: metrics ? metrics.active_users.toLocaleString() : '0',
      change: agentSummary ? `${agentSummary.agents_active} active agents` : '0',
      icon: Users,
      color: 'text-slate-300'
    },
    {
      name: 'Conv. Rate',
      value: metrics ? `${metrics.conversion_rate.toFixed(2)}%` : '0%',
      change: metrics ? `Accuracy ${metrics.pricing_accuracy.toFixed(1)}%` : '0%',
      icon: Activity,
      color: 'text-slate-300'
    },
    {
      name: 'Growth Rate',
      value: metrics ? `${metrics.growth >= 0 ? '+' : ''}${metrics.growth.toFixed(2)}%` : '0%',
      change: agentSummary?.most_used_agent ? `Top: ${agentSummary.most_used_agent.name}` : 'Inactive',
      icon: TrendingUp,
      color: 'text-slate-300'
    },
  ];

  const trend = metrics?.revenue_trend || [];
  const maxTrend = trend.length > 0 ? Math.max(...trend.map((p) => p.value), 1) : 1;

  if (authLoading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 animate-pulse">
        {[1, 2, 3, 4].map(i => <div key={i} className="h-32 rounded-2xl bg-slate-900/40 border border-slate-800" />)}
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.8 }}
      className="space-y-12"
    >
      <header className="flex justify-between items-end">
        <div>
          <h2 className="text-4xl font-bold tracking-tighter text-executive">Operational Intelligence</h2>
          <p className="text-slate-500 mt-2 text-lg font-light">Welcome back. Your AI workforce is currently optimizing your business.</p>
        </div>
        <div className="text-right hidden md:block">
          <p className="text-xs text-slate-500 uppercase tracking-widest font-semibold">System Status</p>
          <div className="flex items-center gap-2 text-emerald-400 text-sm">
            <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            All Agents Operational
          </div>
        </div>
      </header>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat, i) => (
          <motion.div
            key={stat.name}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05 }}
            className="p-6 rounded-2xl premium-panel group"
          >
            <div className="flex items-center justify-between mb-6">
              <div className={`p-2.5 rounded-xl bg-slate-800/50 ${stat.color} transition-colors group-hover:bg-indigo-500/20`}>
                <stat.icon size={20} />
              </div>
              <span className="text-[10px] font-bold text-slate-500 bg-slate-800 px-2 py-0.5 rounded-full uppercase tracking-tighter">
                {stat.change}
              </span>
            </div>
            <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">{stat.name}</p>
            <p className="text-3xl font-bold mt-1 text-white tracking-tight">{stat.value}</p>
          </motion.div>
        ))}
      </div>

      {metrics && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 p-6 rounded-2xl premium-panel">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="font-semibold text-lg text-white">Retail Dataset Analytics</h3>
                <p className="text-xs text-slate-500">
                  {metrics.dataset?.name || 'Online Retail Data Set.csv'} · {metrics.dataset?.records?.toLocaleString() || 0} cleaned transactions
                </p>
              </div>
              <Link href="/datasets" className="text-xs text-indigo-400 hover:text-indigo-300">View dataset →</Link>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <p className="text-xs text-slate-500">Orders</p>
                <p className="mt-1 text-xl font-bold text-white">{metrics.total_orders?.toLocaleString() || 0}</p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Avg. order value</p>
                <p className="mt-1 text-xl font-bold text-white">${metrics.average_order_value?.toFixed(2) || '0.00'}</p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Inventory health</p>
                <p className="mt-1 text-xl font-bold text-white">{metrics.inventory_health_score || 0}/100</p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Forecast accuracy</p>
                <p className="mt-1 text-xl font-bold text-white">{metrics.forecast_highlights?.best_accuracy?.toFixed(1) || '0.0'}%</p>
              </div>
            </div>
          </div>
          <div className="p-6 rounded-2xl premium-panel">
            <h3 className="font-semibold text-lg text-white mb-3">Top Products by Revenue</h3>
            <div className="space-y-2">
              {(metrics.top_products || []).slice(0, 3).map((product) => (
                <div key={product.name} className="flex items-center justify-between gap-3 text-xs">
                  <span className="truncate text-slate-300">{product.name}</span>
                  <span className="whitespace-nowrap text-indigo-300">${product.revenue.toLocaleString(undefined, { maximumFractionDigits: 0 })}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 p-8 rounded-3xl premium-panel">
          <div className="flex items-center justify-between mb-10">
            <div>
              <h3 className="font-semibold text-xl text-white">Revenue Velocity</h3>
              <p className="text-sm text-slate-500">Projected growth trajectory based on agentic insights.</p>
            </div>
            <Link href="/reports" className="text-sm text-indigo-400 hover:text-indigo-300 font-medium transition-colors">View Analysis →</Link>
          </div>
          <div className="h-72 flex items-end gap-4 px-2">
            {trend.map((point, i) => {
              const h = Math.max(8, Math.round((point.value / maxTrend) * 100));
              return (
                <motion.div
                  key={i}
                  initial={{ height: 0 }}
                  animate={{ height: `${h}%` }}
                  transition={{ delay: i * 0.05, duration: 1, ease: [0.16, 1, 0.3, 1] }}
                  className="flex-1 bg-indigo-500/20 border-t-2 border-indigo-500 rounded-t-sm relative group transition-all hover:bg-indigo-500/40"
                >
                  <div className="absolute -top-12 left-1/2 -translate-x-1/2 bg-slate-900 text-white text-[10px] px-2 py-1 rounded border border-slate-700 opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap z-10">
                    ${point.value.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                  </div>
                </motion.div>
              )})}
          </div>
          <div className="flex justify-between mt-6 text-[11px] text-slate-600 font-medium uppercase tracking-widest">
            {trend.map((point) => (
              <span key={point.month}>{point.month}</span>
            ))}
          </div>
        </div>

        <div className="p-8 rounded-3xl premium-panel flex flex-col">
          <div className="mb-6">
            <h3 className="font-semibold text-xl text-white">Strategy Queue</h3>
            <p className="text-sm text-slate-500">High-priority AI recommendations.</p>
          </div>
          <div className="flex-1 space-y-4 overflow-y-auto pr-2">
            <AnimatePresence mode="popLayout">
              {pendingActions.length === 0 ? (
                <motion.div
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  className="p-6 rounded-2xl bg-indigo-500/5 border border-indigo-500/20 text-center"
                >
                  <CheckCircle size={24} className="mx-auto text-indigo-400 mb-3" />
                  <p className="text-sm text-indigo-200 font-light">No pending recommendations from the backend.</p>
                </motion.div>
              ) : (
                pendingActions.map(action => (
                  <motion.div
                    key={action.id}
                    layout
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: -20 }}
                    className={`p-4 rounded-2xl border transition-all ${
                      action.priority === 'high'
                        ? 'bg-red-500/5 border-red-500/20'
                        : action.priority === 'medium'
                        ? 'bg-amber-500/5 border-amber-500/20'
                        : 'bg-blue-500/5 border-blue-500/20'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2 mb-3">
                      <p className="text-[10px] font-bold text-slate-400 uppercase tracking-tighter">{action.suggestedBy}</p>
                      <span className={`text-[10px] px-2 py-0.5 rounded-full font-bold uppercase ${
                        action.priority === 'high' ? 'bg-red-500/20 text-red-400' :
                        action.priority === 'medium' ? 'bg-amber-500/20 text-amber-400' :
                        'bg-blue-500/20 text-blue-400'
                      }`}>
                        {action.priority}
                      </span>
                    </div>
                    <p className="text-xs text-slate-300 leading-relaxed mb-4 font-light">{action.description}</p>
                    <div className="flex gap-2">
                      <button
                        onClick={() => handleApproveAction(action.id)}
                        className="flex-1 text-xs bg-indigo-600 hover:bg-indigo-500 text-white py-2 rounded-lg transition-all active:scale-95"
                      >
                        Approve
                      </button>
                      <button className="flex-1 text-xs bg-slate-800 text-slate-400 py-2 rounded-lg border border-slate-700 hover:text-white transition-all">
                        Discuss
                      </button>
                    </div>
                  </motion.div>
                ))
              )}
            </AnimatePresence>
          </div>
        </div>
      </div>

      <AnimatePresence>
        {approvedActions.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
            className="p-6 rounded-2xl bg-indigo-500/10 border border-indigo-500/30 flex items-center gap-4"
          >
            <CheckCircle size={24} className="text-indigo-400 shrink-0" />
            <div className="text-sm text-indigo-200 font-light">
              {approvedActions.length} strategic action{approvedActions.length !== 1 ? 's' : ''} queued for autonomous execution.
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
