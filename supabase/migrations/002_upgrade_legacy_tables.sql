-- Upgrade tables that pre-existed from the old Railway-style schema. Idempotent; drops no data.
alter table public.users add column if not exists updated_at timestamptz not null default now();
alter table public.users alter column total_points set default 0;
update public.users set total_points = 0 where total_points is null;
alter table public.users alter column total_points set not null;
alter table public.users alter column is_verified set default true;
alter table public.users alter column created_at set default now();

do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'users_phone_key') then
    alter table public.users add constraint users_phone_key unique (phone);
  end if;
  if not exists (select 1 from pg_constraint where conname = 'waste_logs_user_id_fkey') then
    alter table public.waste_logs add constraint waste_logs_user_id_fkey
      foreign key (user_id) references public.users(id) on delete cascade;
  end if;
end $$;

alter table public.waste_logs alter column timestamp set default now();
create index if not exists idx_waste_logs_user_time on public.waste_logs (user_id, timestamp desc);

-- Legacy users.face_encoding is unused (embeddings live in face_embeddings). Left in place, not dropped.
comment on column public.users.face_encoding is 'DEPRECATED: unused, see face_embeddings';
