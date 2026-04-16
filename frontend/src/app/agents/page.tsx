'use client';

import React, { useEffect, useMemo, useState } from 'react';
import { Bot, Loader, ShieldCheck, X } from 'lucide-react';
import api, { agentApi } from '@/lib/api';

type AgentStatus = 'active' | 'idle';

interface Agent {
  id: string;
  name: string;
  role: string;
  status: AgentStatus;
  description: string;
  last_run: string | null;
}

interface AgentLog {
  task_id: string;
  input: string;
  result: string;
  timestamp: string;
}

interface AgentConfig {
  id: string;
  name: string;
  role: string;
  goal: string;
  backstory: string;
  tools: string[];
  model: string;
  temperature: number;
}

const CARD_COLORS: Record<string, string> = {
  ceo_agent: 'bg-blue-500/20 text-blue-500 border-blue-500/50',
  marketing_agent: 'bg-emerald-500/20 text-emerald-500 border-emerald-500/50',
  sales_agent: 'bg-purple-500/20 text-purple-500 border-purple-500/50',
  finance_agent: 'bg-amber-500/20 text-amber-500 border-amber-500/50',
  operations_agent: 'bg-slate-500/20 text-slate-400 border-slate-500/50',
};

export default function AgentsPage() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [runCounts, setRunCounts] = useState<Record<string, number>>({});
  const [isLoading, setIsLoading] = useState(true);
  const [activeAgentId, setActiveAgentId] = useState<string | null>(null);
  const [logsOpen, setLogsOpen] = useState(false);
  const [configOpen, setConfigOpen] = useState(false);
  const [crewModalOpen, setCrewModalOpen] = useState(false);
  const [crewInputValue, setCrewInputValue] = useState(
    'Analyze our current business performance and provide department-by-department recommendations with a CEO summary.'
  );
  const [crewRunning, setCrewRunning] = useState(false);
  const [crewResult, setCrewResult] = useState<string | null>(null);
  const [logs, setLogs] = useState<AgentLog[]>([]);
  const [config, setConfig] = useState<AgentConfig | null>(null);
  const [toast, setToast] = useState('');

  const activeAgent = useMemo(
    () => agents.find((agent) => agent.id === activeAgentId) || null,
    [agents, activeAgentId]
  );

  useEffect(() => {
    void fetchAgents();
  }, []);

  const showToast = (message: string) => {
    setToast(message);
    window.setTimeout(() => setToast(''), 2200);
  };

  const fetchAgents = async () => {
    setIsLoading(true);
    try {
      const response = await agentApi.list();
      const data = Array.isArray(response.data) ? response.data : response.data?.agents || [];
      setAgents(data);
      await fetchRunCounts(data);
    } catch (error) {
      console.error('Failed to fetch agents:', error);
      setAgents([]);
      setRunCounts({});
    } finally {
      setIsLoading(false);
    }
  };

  const fetchRunCounts = async (agentList: Agent[]) => {
    try {
      const responses = await Promise.all(
        agentList.map(async (agent) => {
          const response = await api.get(`/api/agents/${agent.id}/logs`);
          const logs = Array.isArray(response.data) ? response.data : [];
          return { id: agent.id, count: logs.length };
        })
      );

      const counts = responses.reduce<Record<string, number>>((acc, item) => {
        acc[item.id] = item.count;
        return acc;
      }, {});
      setRunCounts(counts);
    } catch (error) {
      console.error('Failed to fetch run counts:', error);
    }
  };

  const refreshAgentStatus = async (agentId: string) => {
    try {
      const response = await api.get(`/api/agents/${agentId}/status`);
      const updated = response.data as Agent;
      setAgents((prev) => prev.map((agent) => (agent.id === agentId ? updated : agent)));
    } catch (error) {
      console.error('Failed to refresh status:', error);
    }
  };

  const openLogs = async (agentId: string) => {
    setActiveAgentId(agentId);
    setLogsOpen(true);
    try {
      const response = await api.get(`/api/agents/${agentId}/logs`);
      setLogs(Array.isArray(response.data) ? response.data : []);
    } catch (error) {
      console.error('Failed to fetch logs:', error);
      setLogs([]);
    }
  };

  const openConfig = async (agentId: string) => {
    setActiveAgentId(agentId);
    setConfigOpen(true);
    try {
      const response = await api.get(`/api/agents/${agentId}/config`);
      setConfig(response.data as AgentConfig);
    } catch (error) {
      console.error('Failed to fetch config:', error);
      setConfig(null);
    }
  };

  const saveConfig = async () => {
    if (!activeAgentId || !config) {
      return;
    }
    try {
      const response = await api.post(`/api/agents/${activeAgentId}/config`, {
        goal: config.goal,
        model: config.model,
        temperature: config.temperature,
      });
      setConfig(response.data as AgentConfig);
      showToast('Configuration saved successfully');
    } catch (error) {
      console.error('Failed to save config:', error);
      showToast('Failed to save configuration');
    }
  };

  const executeAgent = async (agentId: string) => {
    try {
      const response = await agentApi.executeTask(
        agentId,
        'Run a focused business review and return top 3 actions for today.'
      );
      if (response.data?.status === 'completed') {
        showToast('Agent task completed');
        const logResponse = await api.get(`/api/agents/${agentId}/logs`);
        const logs = Array.isArray(logResponse.data) ? logResponse.data : [];
        setRunCounts((prev) => ({ ...prev, [agentId]: logs.length }));
      } else {
        showToast(`Agent execution failed: ${response.data?.error || 'unknown error'}`);
      }
      await refreshAgentStatus(agentId);
    } catch (error) {
      console.error('Failed to execute task:', error);
      showToast('Agent execution failed');
    }
  };

  const runFullCrew = async () => {
    if (!crewInputValue.trim()) {
      showToast('Please enter a task for the crew');
      return;
    }

    setCrewRunning(true);
    setCrewResult(null);
    showToast('Running full crew analysis... this may take 60-90 seconds');

    try {
      const response = await api.post('/api/agents/crew/run', {
        input: crewInputValue,
      });

      if (response.data?.status === 'completed') {
        setCrewResult(response.data?.result || 'Crew analysis completed');
        showToast('Full crew analysis completed');
      } else {
        showToast(`Crew execution failed: ${response.data?.error || 'unknown error'}`);
      }
    } catch (error) {
      console.error('Failed to run full crew:', error);
      showToast('Full crew execution failed');
    } finally {
      setCrewRunning(false);
    }
  };

  return (
    <div className="space-y-8">
      {toast && (
        <div className="fixed right-6 top-20 z-50 rounded-xl border border-emerald-500/20 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
          {toast}
        </div>
      )}

      <div>
        <h2 className="text-3xl font-bold tracking-tight">AI Agent Management</h2>
        <p className="mt-2 text-slate-400">Monitor and manage your autonomous AI co-founding team.</p>
      </div>

      <div className="flex flex-col items-center justify-between gap-8 rounded-3xl border border-cyan-500/30 bg-cyan-600/10 p-8 md:flex-row">
        <div className="flex-1">
          <h3 className="text-2xl font-bold">Run Full Crew Analysis</h3>
          <p className="mt-2 text-slate-400">
            Coordinate all 5 agents (Marketing, Sales, Finance, Operations) with CEO synthesis.
            Typical runtime: 60-90 seconds.
          </p>
        </div>
        <button
          onClick={() => setCrewModalOpen(true)}
          disabled={crewRunning}
          className="flex items-center gap-3 whitespace-nowrap rounded-2xl bg-cyan-500 px-8 py-4 font-bold text-white shadow-lg shadow-cyan-500/20 transition-all hover:bg-cyan-600 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {crewRunning ? (
            <>
              <Loader size={20} className="animate-spin" />
              Running...
            </>
          ) : (
            <>
              <ShieldCheck size={20} />
              Crew Analysis
            </>
          )}
        </button>
      </div>

      {isLoading ? (
        <div className="flex items-center gap-2 text-slate-400">
          <Loader className="animate-spin" size={16} /> Loading agents...
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {agents.map((agent) => (
            <div
              key={agent.id}
              className="flex flex-col gap-4 rounded-2xl border border-white/10 bg-white/5 p-6 transition-all hover:border-primary/50"
            >
              <div className="flex items-center justify-between">
                <div className={`flex items-center justify-center rounded-2xl border p-3 ${CARD_COLORS[agent.id] || 'bg-white/10 text-slate-300 border-white/20'}`}>
                  <Bot size={24} />
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`h-2 w-2 rounded-full ${agent.status === 'active' ? 'animate-pulse bg-emerald-500' : 'bg-slate-600'}`}
                  />
                  <span className={`text-xs font-medium ${agent.status === 'active' ? 'text-emerald-400' : 'text-slate-500'}`}>
                    {agent.status === 'active' ? 'Active' : 'Idle'}
                  </span>
                </div>
              </div>

              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-lg font-bold">{agent.name}</h3>
                  {(runCounts[agent.id] || 0) > 0 ? (
                    <span className="rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2 py-0.5 text-[11px] font-medium text-cyan-300">
                      {runCounts[agent.id]} runs
                    </span>
                  ) : null}
                </div>
                <p className="text-sm text-slate-400">{agent.role}</p>
                <p className="mt-2 text-xs text-slate-500">{agent.description}</p>
              </div>

              <div className="pt-2 text-xs text-slate-500">
                Last run: {agent.last_run ? new Date(agent.last_run).toLocaleString() : 'Never'}
              </div>

              <div className="grid grid-cols-3 gap-2 border-t border-white/5 pt-4">
                <button
                  onClick={() => openConfig(agent.id)}
                  className="rounded-lg border border-white/10 bg-white/5 px-2 py-2 text-xs text-slate-300 transition-colors hover:bg-white/10"
                >
                  Configure
                </button>
                <button
                  onClick={() => openLogs(agent.id)}
                  className="rounded-lg border border-white/10 bg-white/5 px-2 py-2 text-xs text-slate-300 transition-colors hover:bg-white/10"
                >
                  View logs
                </button>
                <button
                  onClick={() => executeAgent(agent.id)}
                  className="rounded-lg border border-primary/30 bg-primary/20 px-2 py-2 text-xs text-primary transition-colors hover:bg-primary/30"
                >
                  Execute
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="flex flex-col items-center justify-between gap-8 rounded-3xl border border-blue-500/20 bg-blue-600/10 p-10 md:flex-row">
        <div className="flex-1">
          <h3 className="text-2xl font-bold">Quick Audit</h3>
          <p className="mt-2 text-slate-400">
            Run a focused business review across all departments to get top action items.
          </p>
        </div>
        <button
          onClick={() => executeAgent('ceo_agent')}
          className="flex items-center gap-3 whitespace-nowrap rounded-2xl bg-primary px-8 py-4 font-bold text-white shadow-lg shadow-primary/20 transition-all hover:bg-primary/80"
        >
          <ShieldCheck size={20} />
          Run Audit
        </button>
      </div>

      {logsOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="w-full max-w-3xl rounded-2xl border border-white/10 bg-slate-950 p-6">
            <div className="mb-4 flex items-center justify-between">
              <h4 className="text-lg font-bold">{activeAgent?.name || 'Agent'} Logs</h4>
              <button onClick={() => setLogsOpen(false)} className="text-slate-400 hover:text-white">
                <X size={18} />
              </button>
            </div>
            {logs.length === 0 ? (
              <p className="text-sm text-slate-400">No logs yet.</p>
            ) : (
              <div className="max-h-[420px] space-y-3 overflow-y-auto pr-2">
                {logs.map((entry) => (
                  <div key={entry.task_id} className="rounded-xl border border-white/10 bg-white/5 p-4">
                    <p className="text-xs text-slate-500">{new Date(entry.timestamp).toLocaleString()}</p>
                    <p className="mt-2 text-sm text-slate-200">Input: {entry.input}</p>
                    <p className="mt-2 text-sm text-slate-400">Result: {entry.result}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {configOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="w-full max-w-2xl rounded-2xl border border-white/10 bg-slate-950 p-6">
            <div className="mb-4 flex items-center justify-between">
              <h4 className="text-lg font-bold">{activeAgent?.name || 'Agent'} Configuration</h4>
              <button onClick={() => setConfigOpen(false)} className="text-slate-400 hover:text-white">
                <X size={18} />
              </button>
            </div>
            {config ? (
              <div className="space-y-4">
                <div>
                  <label className="mb-1 block text-xs text-slate-400">Goal</label>
                  <textarea
                    value={config.goal}
                    onChange={(event) => setConfig((prev) => (prev ? { ...prev, goal: event.target.value } : prev))}
                    className="h-28 w-full rounded-xl border border-white/10 bg-white/5 p-3 text-sm focus:border-primary focus:outline-none"
                  />
                </div>

                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs text-slate-400">Model</label>
                    <select
                      value={config.model}
                      onChange={(event) => setConfig((prev) => (prev ? { ...prev, model: event.target.value } : prev))}
                      className="w-full rounded-xl border border-white/10 bg-white/5 p-3 text-sm focus:border-primary focus:outline-none"
                    >
                      <option value="groq/llama-3.3-70b-versatile">Llama 3.3 70B (Recommended)</option>
                      <option value="groq/llama-3.1-8b-instant">Llama 3.1 8B (Fastest)</option>
                      <option value="groq/mixtral-8x7b-32768">Mixtral 8x7B</option>
                      <option value="groq/gemma2-9b-it">Gemma 2 9B</option>
                    </select>
                  </div>

                  <div>
                    <label className="mb-1 block text-xs text-slate-400">Temperature: {config.temperature.toFixed(1)}</label>
                    <input
                      type="range"
                      min="0"
                      max="1"
                      step="0.1"
                      value={config.temperature}
                      onChange={(event) =>
                        setConfig((prev) => (prev ? { ...prev, temperature: Number(event.target.value) } : prev))
                      }
                      className="w-full"
                    />
                  </div>
                </div>

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    onClick={() => setConfigOpen(false)}
                    className="rounded-lg border border-white/10 px-4 py-2 text-sm text-slate-300"
                  >
                    Cancel
                  </button>
                  <button onClick={saveConfig} className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-white">
                    Save
                  </button>
                </div>
              </div>
            ) : (
              <p className="text-sm text-slate-400">Unable to load configuration.</p>
            )}
          </div>
        </div>
      )}

      {crewModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="w-full max-w-3xl rounded-2xl border border-white/10 bg-slate-950 p-6">
            <div className="mb-4 flex items-center justify-between">
              <h4 className="text-lg font-bold">Run Full Crew Analysis</h4>
              <button
                onClick={() => {
                  setCrewModalOpen(false);
                  setCrewResult(null);
                }}
                className="text-slate-400 hover:text-white"
                disabled={crewRunning}
              >
                <X size={18} />
              </button>
            </div>

            {!crewResult ? (
              <div className="space-y-4">
                <div>
                  <label className="mb-2 block text-sm text-slate-300">
                    What business challenge should the full team analyze?
                  </label>
                  <textarea
                    value={crewInputValue}
                    onChange={(e) => setCrewInputValue(e.target.value)}
                    disabled={crewRunning}
                    className="h-32 w-full rounded-xl border border-white/10 bg-white/5 p-3 text-sm text-slate-200 disabled:opacity-50 focus:border-cyan-500 focus:outline-none"
                    placeholder="Enter your business question or challenge..."
                  />
                </div>
                <div className="text-xs text-slate-500">
                  💡 Tip: Be specific about your business context for better analysis.
                </div>
                <div className="flex justify-end gap-2 pt-2">
                  <button
                    onClick={() => {
                      setCrewModalOpen(false);
                      setCrewResult(null);
                    }}
                    disabled={crewRunning}
                    className="rounded-lg border border-white/10 px-4 py-2 text-sm text-slate-300 disabled:opacity-50"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={runFullCrew}
                    disabled={crewRunning}
                    className="flex items-center gap-2 rounded-lg bg-cyan-500 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
                  >
                    {crewRunning ? (
                      <>
                        <Loader size={16} className="animate-spin" />
                        Running...
                      </>
                    ) : (
                      'Start Analysis'
                    )}
                  </button>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="max-h-[500px] overflow-y-auto rounded-xl border border-white/10 bg-white/5 p-4">
                  <div className="whitespace-pre-wrap text-sm text-slate-300">
                    {crewResult}
                  </div>
                </div>
                <div className="flex justify-end gap-2">
                  <button
                    onClick={() => {
                      setCrewModalOpen(false);
                      setCrewResult(null);
                    }}
                    className="rounded-lg border border-white/10 px-4 py-2 text-sm text-slate-300 hover:bg-white/5"
                  >
                    Close
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

    </div>
  );
}
