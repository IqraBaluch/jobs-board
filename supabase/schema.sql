-- Jobs board: tables, and a lock so that only you can read or change them.
-- Create your own login first (Authentication > Users), then run this file once.

create table if not exists public.jobs (
  id text primary key,
  title text not null default '',
  company text not null default '',
  status text not null default 'new',
  fit text not null default 'maybe',
  hours text not null default '',
  years text not null default '',
  pakistan text not null default '',
  location text not null default '',
  link text not null default '',
  source_link text not null default '',
  why text not null default '',
  message text not null default '',
  notes text not null default '',
  source text not null default '',
  added text not null default '',
  applied text not null default '',
  expires text not null default ''
);

create table if not exists public.startups (
  id text primary key,
  company text not null default '',
  status text not null default 'new',
  hiring text not null default 'watch',
  role text not null default '',
  amount text not null default '',
  raised text not null default '',
  investor text not null default '',
  location text not null default '',
  pakistan text not null default '',
  link text not null default '',
  proof text not null default '',
  contact text not null default '',
  what text not null default '',
  message text not null default '',
  notes text not null default '',
  source text not null default '',
  added text not null default ''
);

-- Every entry the search has ever added, so that a deleted job never comes back.
create table if not exists public.seen (id text primary key);

-- One row per search, shown at the top of the board.
create table if not exists public.runs (
  id bigint generated always as identity primary key,
  finished_at timestamptz not null default now(),
  status text not null,
  added integer not null default 0,
  note text not null default ''
);

-- The owner is the first login ever created in this project: you.
create schema if not exists private;
create or replace function private.board_owner() returns uuid
language sql stable security definer set search_path = ''
as $$ select id from auth.users order by created_at, id limit 1 $$;
revoke all on function private.board_owner() from public;
grant usage on schema private to authenticated;
grant execute on function private.board_owner() to authenticated;

alter table public.jobs enable row level security;
alter table public.startups enable row level security;
alter table public.seen enable row level security;
alter table public.runs enable row level security;

drop policy if exists "owner only" on public.jobs;
create policy "owner only" on public.jobs for all to authenticated
  using ((select auth.uid()) = (select private.board_owner()))
  with check ((select auth.uid()) = (select private.board_owner()));
drop policy if exists "owner only" on public.startups;
create policy "owner only" on public.startups for all to authenticated
  using ((select auth.uid()) = (select private.board_owner()))
  with check ((select auth.uid()) = (select private.board_owner()));
drop policy if exists "owner reads" on public.runs;
create policy "owner reads" on public.runs for select to authenticated
  using ((select auth.uid()) = (select private.board_owner()));

-- Visitors who are not signed in get nothing at all.
revoke all on public.jobs, public.startups, public.seen, public.runs from anon, authenticated;
grant select, insert, update, delete on public.jobs, public.startups to authenticated;
grant select on public.runs to authenticated;
grant select, insert, update, delete on public.jobs, public.startups, public.seen, public.runs to service_role;
