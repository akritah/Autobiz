'use client';

import React, { useEffect, useState } from 'react';
import { dashboardApi } from '@/lib/api';
import { useAuth } from '@/lib/auth-context';
import { RefreshCw, Download, Eye, EyeOff } from 'lucide-react';

interface FormattedLog {
  task_id: string;
  timestamp: string;
  status: string;
  input: string;
  result_preview: string;
  result_full?: string;
}

interface LogsData {
  formatted_logs: Record<string, FormattedLog[]>;
  total_agents: number;
  metadata: {
    limit_per_agent: number;
    full_detail_included: boolean;
    formatted_at: string;
  };
}

interface LogStats {
  total_executions: number;
  total_agents: number;
  by_agent: Record<string, {
    total_executions: number;
    status_breakdown: Record<string, number>;
    latest_execution: string;
  }>;
  by_status: Record<string, number>;
  latest_execution: string;
}

export default function LogsPage() {
  const { authToken, isLoading: authLoading } = useAuth();
  const [logs, setLogs] = useState<LogsData | null>(null);
  const [stats, setStats] = useState<LogStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedAgent, setSelectedAgent] = useState<string | null>(null);
  const [fullDetail, setFullDetail] = useState(false);
  const [expandedLogs, setExpandedLogs] = useState<Set<string>>(new Set());

  useEffect(() => {
    if (!authToken || authLoading) return;

    const fetchLogs = async (showLoading = false) => {
      if (showLoading) setLoading(true);
      const [logsResult, statsResult] = await Promise.allSettled([
        dashboardApi.getFormattedAgentLogs({
          agent_id: selectedAgent || undefined,
          limit: 50,
          full_detail: fullDetail,
        }),
        dashboardApi.getAgentLogsSummary(),
      ]);

      if (logsResult.status === 'fulfilled') {
        setLogs(logsResult.value.data as LogsData);
      } else {
        console.error('Failed to fetch formatted logs:', logsResult.reason);
      }
      if (statsResult.status === 'fulfilled') {
        setStats(statsResult.value.data as LogStats);
      } else {
        console.error('Failed to fetch log summary:', statsResult.reason);
      }
      if (showLoading) setLoading(false);
    };

    void fetchLogs(true);
    const timer = window.setInterval(() => {
      void fetchLogs();
    }, 30000);

    return () => window.clearInterval(timer);
  }, [authToken, authLoading, selectedAgent, fullDetail]);

  const toggleLogDetail = (taskId: string) => {
    const newExpanded = new Set(expandedLogs);
    if (newExpanded.has(taskId)) {
      newExpanded.delete(taskId);
    } else {
      newExpanded.add(taskId);
    }
    setExpandedLogs(newExpanded);
  };

  const getStatusColor = (status: string): string => {
    const statusLower = status.toLowerCase();
    if (statusLower === 'completed') return 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30';
    if (statusLower === 'failed') return 'bg-red-500/20 text-red-400 border-red-500/30';
    if (statusLower === 'executing') return 'bg-blue-500/20 text-blue-400 border-blue-500/30';
    return 'bg-slate-500/20 text-slate-400 border-slate-500/30';
  };

  const handleRefresh = () => {
    setLoading(true);
    void (async () => {
      const [logsResult, statsResult] = await Promise.allSettled([
          dashboardApi.getFormattedAgentLogs({
            agent_id: selectedAgent || undefined,
            limit: 50,
            full_detail: fullDetail,
          }),
          dashboardApi.getAgentLogsSummary(),
      ]);
      if (logsResult.status === 'fulfilled') {
        setLogs(logsResult.value.data as LogsData);
      } else {
        console.error('Failed to refresh formatted logs:', logsResult.reason);
      }
      if (statsResult.status === 'fulfilled') {
        setStats(statsResult.value.data as LogStats);
      } else {
        console.error('Failed to refresh log summary:', statsResult.reason);
      }
      setLoading(false);
    })();
  };

  const handleDownload = () => {
    if (!logs) return;
    const dataStr = JSON.stringify(logs, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `agent-logs-${new Date().toISOString()}.json`;
    link.click();
  };

  if (authLoading || loading) {
    return (
      <div className="space-y-4">
        <div className="h-64 bg-white/5 rounded-2xl animate-pulse"></div>
        <div className="h-96 bg-white/5 rounded-2xl animate-pulse"></div>
      </div>
    );
  }

  const allLogs = logs
    ? Object.entries(logs.formatted_logs).flatMap(([agentId, agentLogs]) =>
        agentLogs.map(log => ({ ...log, agent_id: agentId }))
      )
    : [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-start">
        <div>
          <h1 className="text-4xl font-bold tracking-tight mb-2">Agent Execution Logs</h1>
          <p className="text-slate-400">Real-time monitoring of all AI agent activities and tasks</p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={handleRefresh}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-white/10 hover:bg-white/20 transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
          <button
            onClick={handleDownload}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-primary/20 hover:bg-primary/30 text-primary transition-colors"
          >
            <Download className="w-4 h-4" />
            Export JSON
          </button>
        </div>
      </div>

      {/* Stats Summary */}
      {stats && (
        <div className="grid grid-cols-4 gap-4">
          <div className="bg-white/5 border border-white/10 rounded-xl p-4">
            <div className="text-sm text-slate-400 mb-1">Total Executions</div>
            <div className="text-3xl font-bold">{stats.total_executions}</div>
          </div>
          <div className="bg-white/5 border border-white/10 rounded-xl p-4">
            <div className="text-sm text-slate-400 mb-1">Total Agents</div>
            <div className="text-3xl font-bold">{stats.total_agents}</div>
          </div>
          <div className="bg-white/5 border border-white/10 rounded-xl p-4">
            <div className="text-sm text-slate-400 mb-1">Completed</div>
            <div className="text-3xl font-bold text-emerald-400">{stats.by_status['completed'] || 0}</div>
          </div>
          <div className="bg-white/5 border border-white/10 rounded-xl p-4">
            <div className="text-sm text-slate-400 mb-1">Failed</div>
            <div className="text-3xl font-bold text-red-400">{stats.by_status['failed'] || 0}</div>
          </div>
        </div>
      )}

      {/* Agent Filter */}
      <div className="flex items-center gap-3">
        <span className="text-sm font-medium text-slate-400">Filter by Agent:</span>
        <div className="flex gap-2 flex-wrap">
          <button
            onClick={() => setSelectedAgent(null)}
            className={`px-3 py-1 rounded-lg text-sm transition-colors ${
              selectedAgent === null
                ? 'bg-primary/60 text-white'
                : 'bg-white/10 text-slate-300 hover:bg-white/20'
            }`}
          >
            All Agents
          </button>
          {logs &&
            Object.keys(logs.formatted_logs).map(agentId => (
              <button
                key={agentId}
                onClick={() => setSelectedAgent(agentId)}
                className={`px-3 py-1 rounded-lg text-sm transition-colors ${
                  selectedAgent === agentId
                    ? 'bg-primary/60 text-white'
                    : 'bg-white/10 text-slate-300 hover:bg-white/20'
                }`}
              >
                {agentId.replace(/_/g, ' ')}
              </button>
            ))}
        </div>
      </div>

      {/* View Mode Toggle */}
      <div className="flex items-center gap-3">
        <button
          onClick={() => setFullDetail(!fullDetail)}
          className="flex items-center gap-2 px-3 py-2 rounded-lg bg-white/10 hover:bg-white/20 transition-colors text-sm"
        >
          {fullDetail ? (
            <>
              <EyeOff className="w-4 h-4" />
              Show Preview
            </>
          ) : (
            <>
              <Eye className="w-4 h-4" />
              Show Full Detail
            </>
          )}
        </button>
      </div>

      {/* Logs Table */}
      <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-white/10 border-b border-white/10">
              <tr>
                <th className="px-6 py-3 text-left font-semibold text-white">Task ID</th>
                <th className="px-6 py-3 text-left font-semibold text-white">Agent</th>
                <th className="px-6 py-3 text-left font-semibold text-white">Status</th>
                <th className="px-6 py-3 text-left font-semibold text-white">Timestamp</th>
                <th className="px-6 py-3 text-left font-semibold text-white">Input</th>
                <th className="px-6 py-3 text-left font-semibold text-white">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/10">
              {allLogs.map((log: any) => (
                <React.Fragment key={log.task_id}>
                  <tr className="hover:bg-white/5 transition-colors">
                    <td className="px-6 py-3 text-slate-300 font-mono text-xs">
                      {log.task_id.substring(0, 8)}...
                    </td>
                    <td className="px-6 py-3 text-slate-300 text-xs">
                      {log.agent_id?.replace(/_/g, ' ') || 'N/A'}
                    </td>
                    <td className="px-6 py-3">
                      <span className={`inline-block px-3 py-1 rounded-full text-xs font-medium border ${getStatusColor(log.status)}`}>
                        {log.status}
                      </span>
                    </td>
                    <td className="px-6 py-3 text-slate-400 text-xs">
                      {log.timestamp}
                    </td>
                    <td className="px-6 py-3 text-slate-300 text-xs max-w-xs truncate">
                      {log.input}
                    </td>
                    <td className="px-6 py-3 text-center">
                      <button
                        onClick={() => toggleLogDetail(log.task_id)}
                        className="text-primary hover:text-primary/80 transition-colors text-xs font-medium"
                      >
                        {expandedLogs.has(log.task_id) ? 'Hide' : 'View'}
                      </button>
                    </td>
                  </tr>
                  {expandedLogs.has(log.task_id) && (
                    <tr className="bg-white/5">
                      <td colSpan={6} className="px-6 py-4">
                        <div className="space-y-3">
                          <div>
                            <div className="text-xs font-semibold text-slate-400 mb-2 uppercase">Result:</div>
                            <div className="bg-black/30 rounded-lg p-4 max-h-96 overflow-y-auto font-mono text-xs text-slate-300 whitespace-pre-wrap break-words">
                              {log.result_full || log.result_preview}
                            </div>
                          </div>
                        </div>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        </div>

        {allLogs.length === 0 && (
          <div className="p-12 text-center text-slate-400">
            <p>No logs found</p>
          </div>
        )}
      </div>

      {/* Footer Note */}
      <div className="bg-blue-500/10 border border-blue-500/30 rounded-lg p-4 text-sm text-blue-300">
        <strong>ℹ️ Note:</strong> Logs are formatted in real-time from agent execution history. View full details to see complete agent responses and results.
      </div>
    </div>
  );
}
