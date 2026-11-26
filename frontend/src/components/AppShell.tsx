'use client'

import { usePathname } from 'next/navigation';
import Sidebar from '@/components/Sidebar';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { useAuth } from '@/lib/auth-context';

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { user } = useAuth();
  const isLogin = pathname === '/login';
  const initials = (user?.name || user?.email || 'AB')
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  if (isLogin) {
    return <div className="flex-1 overflow-y-auto">{children}</div>;
  }

  return (
    <ProtectedRoute>
      <Sidebar />
      <main className="flex-1 flex flex-col overflow-hidden relative">
        <header className="h-16 border-b border-white/10 flex items-center justify-between px-8 bg-background/50 backdrop-blur-md z-10">
          <h1 className="text-xl font-bold bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">
            AI Business Manager
          </h1>
          <div className="flex items-center gap-4">
            <span className="text-sm text-slate-400">
              Welcome, {user?.name || user?.email || 'Founder'}
            </span>
            <div className="w-8 h-8 rounded-full bg-primary/20 border border-primary/50 flex items-center justify-center text-xs font-bold">
              {initials}
            </div>
          </div>
        </header>
        <div className="flex-1 overflow-y-auto p-8">
          {children}
        </div>
      </main>
    </ProtectedRoute>
  );
}
