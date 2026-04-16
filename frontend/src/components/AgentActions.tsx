'use client'

import React, { useState } from 'react';
import { Clock, ShieldCheck, CheckCircle2 } from 'lucide-react';
import { agentApi } from '@/lib/api';

export function AgentActions() {
  const [isWorking, setIsWorking] = useState(false);
  const [isComplete, setIsComplete] = useState(false);

  const handleExecuteAudit = async () => {
    setIsWorking(true);
    setIsComplete(false);
    try {
      // Simulate audit execution
      setTimeout(() => {
        setIsWorking(false);
        setIsComplete(true);
        setTimeout(() => setIsComplete(false), 3000);
      }, 3000);
    } catch (error) {
      console.error('Audit error:', error);
      setIsWorking(false);
    }
  };

  return (
    <div className="p-10 rounded-3xl bg-blue-600/10 border border-blue-500/20 flex flex-col md:flex-row items-center justify-between gap-8">
      <div className="flex-1">
        <h3 className="text-2xl font-bold">Trigger Global Analysis</h3>
        <p className="text-slate-400 mt-2">Coordinate all agents to perform a deep-dive audit of your business performance across all connected channels.</p>
      </div>
      <button 
        onClick={handleExecuteAudit}
        disabled={isWorking}
        className="bg-primary hover:bg-primary/80 disabled:bg-primary/50 text-white px-8 py-4 rounded-2xl font-bold transition-all shadow-lg shadow-primary/20 flex items-center gap-3 whitespace-nowrap"
      >
        {isWorking ? (
          <>
            <Clock className="animate-spin" size={20} />
            Agents Processing...
          </>
        ) : isComplete ? (
          <>
            <CheckCircle2 className="text-emerald-400" size={20} />
            Audit Complete!
          </>
        ) : (
          <>
            <ShieldCheck size={20} />
            Execute Audit
          </>
        )}
      </button>
    </div>
  );
}
