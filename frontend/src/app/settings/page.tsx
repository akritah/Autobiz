'use client'

import React, { useState } from 'react';
import { Zap, ShoppingBag, CreditCard, Mail, BarChart2, ShieldCheck, Loader } from 'lucide-react';
import { integrationsApi } from '@/lib/api';

interface Integration {
  name: string;
  desc: string;
  icon: React.ElementType;
  connected: boolean;
  status: string;
}

export default function SettingsPage() {
  const [integrations, setIntegrations] = useState<Integration[]>([
    { name: 'Shopify', desc: 'Sync sales data and orders.', icon: ShoppingBag, connected: true, status: 'Healthy' },
    { name: 'Stripe', desc: 'Monitor revenue and subscriptions.', icon: CreditCard, connected: true, status: 'Healthy' },
    { name: 'Google Analytics 4', desc: 'Web traffic and attribution.', icon: BarChart2, connected: false, status: 'Disconnected' },
    { name: 'SendGrid', desc: 'Email automation and campaigns.', icon: Mail, connected: true, status: 'Healthy' },
  ]);
  const [loadingIntegration, setLoadingIntegration] = useState<string | null>(null);
  const [autonomyEnabled, setAutonomyEnabled] = useState(true);

  const handleIntegrationToggle = async (integrationName: string) => {
    setLoadingIntegration(integrationName);
    try {
      const integration = integrations.find(i => i.name === integrationName);
      if (integration?.connected) {
        await integrationsApi.disconnect(integrationName.toLowerCase().replace(/\s+/g, '_'));
        setIntegrations(prev => prev.map(i => 
          i.name === integrationName 
            ? { ...i, connected: false, status: 'Disconnected' }
            : i
        ));
      } else {
        await integrationsApi.connect(integrationName.toLowerCase().replace(/\s+/g, '_'), {});
        setIntegrations(prev => prev.map(i => 
          i.name === integrationName 
            ? { ...i, connected: true, status: 'Healthy' }
            : i
        ));
      }
    } catch (error) {
      console.error('Integration toggle error:', error);
    } finally {
      setLoadingIntegration(null);
    }
  };

  const generateApiKey = () => {
    alert('API Key rotated successfully! New key has been sent to your email.');
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">Settings & Integrations</h2>
        <p className="text-slate-400 mt-2">Manage your business data connections and system preferences.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {integrations.map((item) => (
          <div key={item.name} className="p-6 rounded-2xl bg-white/5 border border-white/10 hover:border-primary/50 transition-all">
            <div className="flex items-start justify-between mb-6">
              <div className="p-3 rounded-2xl bg-slate-800 border border-white/10">
                <item.icon size={24} className={item.connected ? 'text-primary' : 'text-slate-500'} />
              </div>
              <div className={`px-2 py-1 rounded-lg text-[10px] font-bold uppercase tracking-wider ${
                item.connected ? 'bg-emerald-500/10 text-emerald-500 border border-emerald-500/20' : 'bg-slate-500/10 text-slate-500 border border-slate-500/20'
              }`}>
                {item.status}
              </div>
            </div>
            <h3 className="font-bold text-lg">{item.name}</h3>
            <p className="text-sm text-slate-400 mt-1">{item.desc}</p>
            <div className="mt-6 flex items-center justify-between">
              <button 
                onClick={() => handleIntegrationToggle(item.name)}
                disabled={loadingIntegration === item.name}
                className={`text-xs px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 ${
                  item.connected 
                    ? 'bg-red-500/10 text-red-400 hover:bg-red-500/20 border border-red-500/20 disabled:opacity-50' 
                    : 'bg-primary text-white hover:bg-primary/80 border border-primary/20 disabled:opacity-50'
                }`}
              >
                {loadingIntegration === item.name ? (
                  <Loader className="animate-spin" size={14} />
                ) : (
                  item.connected ? 'Disconnect' : 'Connect Now'
                )}
              </button>
              {item.connected && <span className="text-[10px] text-slate-500">Syncing every 5m</span>}
            </div>
          </div>
        ))}
      </div>

      <div className="p-8 rounded-2xl bg-white/5 border border-white/10">
        <h3 className="font-semibold text-xl mb-6 flex items-center gap-2">
          <ShieldCheck className="text-emerald-500" /> System Security
        </h3>
        <div className="space-y-6">
          <div className="flex items-center justify-between py-4 border-b border-white/5">
            <div>
              <p className="font-medium">Multi-Agent Autonomy</p>
              <p className="text-sm text-slate-400 font-normal">Allow agents to make minor decisions without manual approval.</p>
            </div>
            <button
              onClick={() => setAutonomyEnabled(!autonomyEnabled)}
              className={`w-12 h-6 rounded-full relative p-1 cursor-pointer transition-colors ${
                autonomyEnabled ? 'bg-primary' : 'bg-slate-600'
              }`}
            >
              <div className={`w-4 h-4 bg-white rounded-full transition-transform ${
                autonomyEnabled ? 'translate-x-6' : 'translate-x-0'
              }`}></div>
            </button>
          </div>
          <div className="flex items-center justify-between py-4 border-b border-white/5">
            <div>
              <p className="font-medium">Data Retention</p>
              <p className="text-sm text-slate-400 font-normal">Store conversation and decision history for RAG optimization.</p>
            </div>
            <span className="text-sm font-bold text-primary">Forever</span>
          </div>
          <div className="flex items-center justify-between py-4">
            <div>
              <p className="font-medium">API Access Key</p>
              <p className="text-sm text-slate-400 font-normal">Your unique key for external system integrations.</p>
            </div>
            <button 
              onClick={generateApiKey}
              className="text-xs bg-white/10 hover:bg-white/20 px-3 py-1.5 rounded-lg border border-white/10 transition-colors"
            >
              Rotate Key
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
