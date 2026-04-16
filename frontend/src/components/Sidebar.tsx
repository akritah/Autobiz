'use client'

import React from 'react';
import Link from 'next/link';
import { useRouter, usePathname } from 'next/navigation';
import { 
  LayoutDashboard, 
  MessageSquare, 
  Users, 
  BarChart3, 
  Settings, 
  TrendingUp,
  Zap,
  LogOut
} from 'lucide-react';

const Sidebar = () => {
  const router = useRouter();
  const pathname = usePathname();

  const menuItems = [
    { name: 'Dashboard', icon: LayoutDashboard, href: '/' },
    { name: 'AI Co-founder', icon: MessageSquare, href: '/chat' },
    { name: 'Agent Team', icon: Users, href: '/agents' },
    { name: 'Reports', icon: BarChart3, href: '/reports' },
    { name: 'Integrations', icon: Zap, href: '/settings' },
  ];

  const handleLogout = () => {
    localStorage.removeItem('user');
    localStorage.removeItem('token');
    router.push('/login');
  };

  return (
    <div className="w-64 h-full border-r border-white/10 bg-background/80 flex flex-col">
      <div className="p-6">
        <div className="flex items-center gap-2 mb-8">
          <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
            <Zap className="text-white w-6 h-6" />
          </div>
          <span className="font-bold text-xl tracking-tight">AutoBiz</span>
        </div>
        
        <nav className="space-y-2">
          {menuItems.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link 
                key={item.href} 
                href={item.href}
                className={`flex items-center gap-3 px-4 py-3 rounded-xl transition-all group ${
                  isActive 
                    ? 'bg-primary/20 text-primary border border-primary/30' 
                    : 'hover:bg-white/5 text-slate-300'
                }`}
              >
                <item.icon className={`w-5 h-5 ${isActive ? 'text-primary' : 'text-slate-400 group-hover:text-primary'}`} />
                <span className={`font-medium ${isActive ? 'text-primary' : 'group-hover:text-white'}`}>{item.name}</span>
              </Link>
            );
          })}
        </nav>
      </div>
      
      <div className="mt-auto p-6 border-t border-white/10 space-y-3">
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all hover:bg-red-500/10 text-slate-300 hover:text-red-400 group"
        >
          <LogOut className="w-5 h-5 text-slate-400 group-hover:text-red-400" />
          <span className="font-medium">Logout</span>
        </button>
      </div>
    </div>
  );
};

export default Sidebar;
