-- Run this in the Supabase SQL editor once.
-- Stores AutoBiz customers created by register/login.

create table if not exists public.customers (
  id uuid primary key default gen_random_uuid(),
  email text not null unique,
  hashed_password text not null,
  full_name text,
  is_active boolean not null default true,
  last_login_at timestamptz,
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now())
);

create index if not exists customers_email_idx on public.customers (email);

alter table public.customers enable row level security;
