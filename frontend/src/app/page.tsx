'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { TrendingUp, Users, DollarSign, Activity } from 'lucide-react';
import { agentApi } from '@/lib/api';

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

export default function Dashboard() {
  const [agentSummary, setAgentSummary] = useState<AgentSummary | null>(null);

  useEffect(() => {
    let isMounted = true;

    const fetchSummary = async () => {
      try {
        const response = await agentApi.getSummary();
        if (isMounted) {
          setAgentSummary(response.data as AgentSummary);
        }
      } catch (error) {
        console.error('Failed to fetch agent summary:', error);
      }
    };

    void fetchSummary();
    const timer = window.setInterval(fetchSummary, 30000);

    return () => {
      isMounted = false;
      window.clearInterval(timer);
    };
  }, []);

  const stats = [
    { name: 'Revenue', value: '$124,500', change: '+12.5%', icon: DollarSign, color: 'text-emerald-500' },
    { name: 'Active Users', value: '12,450', change: '+5.2%', icon: Users, color: 'text-blue-500' },
    { name: 'Conversion Rate', value: '3.2%', change: '+1.1%', icon: Activity, color: 'text-purple-500' },
    { name: 'Growth', value: '24.5%', change: '+3.4%', icon: TrendingUp, color: 'text-orange-500' },
  ];

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">Executive Overview</h2>
        <p className="text-slate-400 mt-2">Real-time performance metrics and AI-driven growth insights.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat) => (
          <div key={stat.name} className="p-6 rounded-2xl bg-white/5 border border-white/10 hover:border-primary/50 transition-all">
            <div className="flex items-center justify-between mb-4">
              <div className={`p-2 rounded-lg bg-background ${stat.color}`}>
                <stat.icon size={20} />
              </div>
              <span className="text-sm font-medium text-emerald-400 bg-emerald-400/10 px-2 py-0.5 rounded-full">
                {stat.change}
              </span>
            </div>
            <p className="text-sm text-slate-400">{stat.name}</p>
            <p className="text-2xl font-bold mt-1">{stat.value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 p-6 rounded-2xl bg-white/5 border border-white/10">
          <div className="flex items-center justify-between mb-6">
            <h3 className="font-semibold text-lg">Revenue Projection</h3>
            <button className="text-sm text-primary hover:underline">View Detailed Report</button>
          </div>
          <div className="h-64 flex items-end gap-4 px-2">
            {[40, 60, 45, 90, 75, 80, 100].map((h, i) => (
              <div key={i} className="flex-1 bg-primary/20 rounded-t-lg relative group transition-all hover:bg-primary/40" style={{ height: `${h}%` }}>
                <div className="absolute -top-10 left-1/2 -translate-x-1/2 bg-primary text-white text-[10px] px-2 py-1 rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap">
                  ${(h * 1.5).toFixed(1)}k
                </div>
              </div>
            ))}
          </div>
          <div className="flex justify-between mt-4 text-xs text-slate-500 font-medium">
            <span>Mon</span><span>Tue</span><span>Wed</span><span>Thu</span><span>Fri</span><span>Sat</span><span>Sun</span>
          </div>
        </div>

        <div className="p-6 rounded-2xl bg-white/5 border border-white/10 flex flex-col">
          <h3 className="font-semibold text-lg mb-4">AI Co-founder Insight</h3>
          <div className="flex-1 space-y-4">
            <div className="p-4 rounded-xl bg-primary/5 border border-primary/20">
              <p className="text-sm leading-relaxed">
                "Sales have increased by 15% in the last 48 hours. I recommend increasing the ad budget for the 'Spring Campaign' by 20% to capitalize on this trend."
              </p>
              <div className="mt-4 flex gap-2">
                <button className="text-xs bg-primary text-white px-3 py-1.5 rounded-lg hover:bg-primary/80 transition-colors">Approve Action</button>
                <button className="text-xs bg-white/5 text-slate-300 px-3 py-1.5 rounded-lg border border-white/10 hover:bg-white/10 transition-colors">Discuss</button>
              </div>
            </div>
            <div className="p-4 rounded-xl bg-amber-500/5 border border-amber-500/20">
              <p className="text-sm text-amber-200/80 leading-relaxed italic">
                "Finance Agent: I've detected a slight increase in operating costs. We should review the infrastructure spend next week."
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="rounded-2xl border border-cyan-500/30 bg-cyan-500/5 p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-lg font-semibold">AI Agent Activity</h3>
          <Link
            href="/agents"
            className="rounded-lg bg-cyan-500 px-3 py-1.5 text-xs font-semibold text-white hover:bg-cyan-600"
          >
            Go to Agents
          </Link>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div className="rounded-xl border border-white/10 bg-white/5 p-4">
            <p className="text-xs text-slate-400">Total Executions</p>
            <p className="mt-1 text-2xl font-bold">{agentSummary?.total_executions ?? 0}</p>
          </div>
          <div className="rounded-xl border border-white/10 bg-white/5 p-4">
            <p className="text-xs text-slate-400">Active Agents</p>
            <p className="mt-1 text-2xl font-bold">{agentSummary?.agents_active ?? 0}</p>
          </div>
          <div className="rounded-xl border border-white/10 bg-white/5 p-4">
            <p className="text-xs text-slate-400">Most Used Agent</p>
            <p className="mt-1 text-lg font-bold">
              {agentSummary?.most_used_agent?.name || 'N/A'}
            </p>
          </div>
        </div>

        {(agentSummary?.total_executions ?? 0) === 0 ? (
          <p className="mt-5 text-sm text-slate-400">No agent activity yet</p>
        ) : (
          <div className="mt-5 space-y-2">
            {(agentSummary?.recent_results || []).slice(0, 3).map((entry, index) => (
              <div key={`${entry.agent_id}-${entry.timestamp}-${index}`} className="rounded-lg border border-white/10 bg-white/5 p-3 text-sm">
                <span className="font-semibold">{entry.agent_name}</span>
                <span className="text-slate-400"> {'—'} {entry.input_preview} {'—'} </span>
                <span className="text-xs text-slate-500">
                  {entry.timestamp ? new Date(entry.timestamp).toLocaleString() : 'Unknown time'}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
