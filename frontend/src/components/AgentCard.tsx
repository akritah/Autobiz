'use client'

import React, { useState } from 'react';
import { Bot, Loader } from 'lucide-react';
import { agentApi } from '@/lib/api';

interface AgentCardProps {
  name: string;
  role: string;
  status: 'Active' | 'Idle';
  color: string;
  id?: string;
}

export function AgentCard({ name, role, status, color, id }: AgentCardProps) {
  const [isConfiguring, setIsConfiguring] = useState(false);
  const [isViewingLogs, setIsViewingLogs] = useState(false);

  const handleConfigure = async () => {
    setIsConfiguring(true);
    try {
      // Future: implement actual configuration
      alert(`Configure ${name} - coming soon!`);
    } catch (error) {
      console.error('Configuration error:', error);
    } finally {
      setIsConfiguring(false);
    }
  };

  const handleViewLogs = async () => {
    setIsViewingLogs(true);
    try {
      // Future: implement actual log viewing
      alert(`View logs for ${name} - coming soon!`);
    } catch (error) {
      console.error('Log error:', error);
    } finally {
      setIsViewingLogs(false);
    }
  };

  return (
    <div className="p-6 rounded-2xl bg-white/5 border border-white/10 hover:border-primary/50 transition-all flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <div className={`p-3 rounded-2xl ${color} border flex items-center justify-center`}>
          <Bot size={24} />
        </div>
        <div className="flex items-center gap-2">
          <span className={`w-2 h-2 rounded-full ${status !== 'Idle' ? 'bg-emerald-500 animate-pulse' : 'bg-slate-600'}`}></span>
          <span className={`text-xs font-medium ${status !== 'Idle' ? 'text-emerald-400' : 'text-slate-500'}`}>{status}</span>
        </div>
      </div>
      <div>
        <h3 className="font-bold text-lg">{name}</h3>
        <p className="text-sm text-slate-400">{role}</p>
      </div>
      <div className="pt-4 border-t border-white/5 flex gap-2">
        <button 
          onClick={handleConfigure}
          disabled={isConfiguring}
          className="text-xs bg-white/5 hover:bg-white/10 disabled:bg-white/5 text-slate-300 px-3 py-1.5 rounded-lg border border-white/5 flex-1 transition-colors flex items-center justify-center gap-1"
        >
          {isConfiguring ? <Loader className="animate-spin" size={12} /> : '⚙️'} Configure
        </button>
        <button 
          onClick={handleViewLogs}
          disabled={isViewingLogs}
          className="text-xs bg-white/5 hover:bg-white/10 disabled:bg-white/5 text-slate-300 px-3 py-1.5 rounded-lg border border-white/5 flex-1 transition-colors flex items-center justify-center gap-1"
        >
          {isViewingLogs ? <Loader className="animate-spin" size={12} /> : '📋'} View logs
        </button>
      </div>
    </div>
  );
}
