-- Run this in the Supabase SQL editor once.
-- Stores generated business reports only (smallest of login vs agent-log vs reports).

create table if not exists public.business_reports (
  id text primary key,
  title text not null,
  type text not null,
  status text not null default 'ready',
  summary text,
  payload jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default timezone('utc', now())
);

create index if not exists business_reports_created_at_idx
  on public.business_reports (created_at desc);

alter table public.business_reports enable row level security;

drop policy if exists "service role can manage reports" on public.business_reports;
create policy "service role can manage reports"
  on public.business_reports
  for all
  using (true)
  with check (true);
