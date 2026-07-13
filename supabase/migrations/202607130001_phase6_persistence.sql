begin;

create table if not exists public.profiles (
    id uuid primary key references auth.users(id) on delete cascade,
    full_name text,
    created_at timestamptz not null default now()
);

create table if not exists public.assessment_sessions (
    id uuid primary key,
    user_id uuid references auth.users(id) on delete set null,
    player_key text not null,
    puzzle_id text not null,
    mode text,
    game text not null,
    difficulty text,
    started_at timestamptz not null default now(),
    ended_at timestamptz,
    elapsed_seconds integer check (elapsed_seconds is null or elapsed_seconds >= 0),
    completed boolean not null default false,
    end_reason text,
    score numeric,
    completion_percentage numeric,
    mistakes integer not null default 0 check (mistakes >= 0),
    security_violations integer not null default 0 check (security_violations >= 0),
    entered_answers jsonb not null default '{}'::jsonb,
    updated_at timestamptz not null default now()
);

create table if not exists public.security_events (
    id uuid primary key,
    session_id uuid not null references public.assessment_sessions(id) on delete cascade,
    event_type text not null,
    created_at timestamptz not null default now()
);

create index if not exists assessment_sessions_player_key_idx
    on public.assessment_sessions (player_key, ended_at desc);
create index if not exists assessment_sessions_user_id_idx
    on public.assessment_sessions (user_id, ended_at desc);
create index if not exists security_events_session_id_idx
    on public.security_events (session_id, created_at);

alter table public.profiles enable row level security;
alter table public.assessment_sessions enable row level security;
alter table public.security_events enable row level security;

create policy "profiles_select_own"
    on public.profiles for select to authenticated
    using (id = auth.uid());
create policy "profiles_update_own"
    on public.profiles for update to authenticated
    using (id = auth.uid()) with check (id = auth.uid());
create policy "sessions_select_own"
    on public.assessment_sessions for select to authenticated
    using (user_id = auth.uid());
create policy "sessions_insert_own"
    on public.assessment_sessions for insert to authenticated
    with check (user_id = auth.uid());
create policy "sessions_update_own"
    on public.assessment_sessions for update to authenticated
    using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy "security_events_select_own"
    on public.security_events for select to authenticated
    using (
        exists (
            select 1
            from public.assessment_sessions session
            where session.id = security_events.session_id
              and session.user_id = auth.uid()
        )
    );
create policy "security_events_insert_own"
    on public.security_events for insert to authenticated
    with check (
        exists (
            select 1
            from public.assessment_sessions session
            where session.id = security_events.session_id
              and session.user_id = auth.uid()
        )
    );

commit;
