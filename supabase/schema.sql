-- ============================================================================
-- Integra — estrutura de usuários no Supabase
-- Versão 2.1.0
-- ============================================================================
-- Como usar:
--   1. Crie um projeto em https://supabase.com
--   2. Abra "SQL Editor" → "New query"
--   3. Cole todo este arquivo e clique em "Run"
--
-- O que este script cria:
--   • Tabela public.profiles (um perfil por usuário autenticado)
--   • Row Level Security (RLS): cada usuário só enxerga e altera o próprio perfil
--   • Trigger em auth.users que cria o perfil automaticamente no cadastro
--   • Trigger que atualiza "updated_at" a cada alteração
--   • Função public.delete_own_account() para o usuário excluir a própria conta
--
-- O script pode ser executado mais de uma vez sem erro.
--
-- Privacidade: a extensão guarda apenas o e-mail da conta (necessário para o
-- login). Nenhuma página visitada, histórico ou conteúdo lido é enviado ao
-- Supabase. A extensão nunca usa a chave service_role.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Tabela de perfis
-- ----------------------------------------------------------------------------
create table if not exists public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  email text not null,
  nome text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint profiles_email_tamanho check (char_length(email) <= 320),
  constraint profiles_nome_tamanho check (nome is null or char_length(nome) <= 120)
);

comment on table public.profiles is
  'Perfil mínimo dos usuários do Integra — Tecnologia que inclui. (um registro por conta em auth.users).';
comment on column public.profiles.email is
  'E-mail da conta (espelho de auth.users.email, usado apenas para exibição).';
comment on column public.profiles.nome is
  'Nome opcional informado pelo usuário.';

-- ----------------------------------------------------------------------------
-- 2. Row Level Security (RLS)
-- ----------------------------------------------------------------------------
alter table public.profiles enable row level security;
alter table public.profiles force row level security;

-- Nenhum acesso para visitantes não autenticados (anon).
revoke all on table public.profiles from public, anon, authenticated;

-- Usuário autenticado: pode ler o próprio perfil e alterar somente o nome.
grant select on table public.profiles to authenticated;
grant update (nome) on table public.profiles to authenticated;

drop policy if exists "profiles_select_own" on public.profiles;
create policy "profiles_select_own"
  on public.profiles
  for select
  to authenticated
  using ((select auth.uid()) = id);

drop policy if exists "profiles_update_own" on public.profiles;
create policy "profiles_update_own"
  on public.profiles
  for update
  to authenticated
  using ((select auth.uid()) = id)
  with check ((select auth.uid()) = id);

-- Não há políticas de INSERT nem DELETE para authenticated/anon:
--   • INSERT é feito apenas pelo trigger security definer abaixo;
--   • DELETE acontece em cascata quando a conta é apagada em auth.users.

-- ----------------------------------------------------------------------------
-- 3. Criação automática do perfil no cadastro (auth.users → public.profiles)
-- ----------------------------------------------------------------------------
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.profiles (id, email, nome)
  values (
    new.id,
    coalesce(new.email, ''),
    nullif(left(coalesce(new.raw_user_meta_data ->> 'nome', new.raw_user_meta_data ->> 'name', ''), 120), '')
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

comment on function public.handle_new_user() is
  'Cria o perfil em public.profiles quando um usuário se cadastra em auth.users.';

revoke all on function public.handle_new_user() from public, anon, authenticated;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row
  execute function public.handle_new_user();

-- ----------------------------------------------------------------------------
-- 4. Atualização automática de updated_at
-- ----------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

revoke all on function public.set_updated_at() from public, anon, authenticated;

drop trigger if exists profiles_set_updated_at on public.profiles;
create trigger profiles_set_updated_at
  before update on public.profiles
  for each row
  execute function public.set_updated_at();

-- ----------------------------------------------------------------------------
-- 5. Perfis para contas que já existiam antes deste script
-- ----------------------------------------------------------------------------
insert into public.profiles (id, email, nome)
select
  u.id,
  coalesce(u.email, ''),
  nullif(left(coalesce(u.raw_user_meta_data ->> 'nome', u.raw_user_meta_data ->> 'name', ''), 120), '')
from auth.users as u
on conflict (id) do nothing;

-- ----------------------------------------------------------------------------
-- 6. Exclusão da própria conta pelo usuário autenticado
-- ----------------------------------------------------------------------------
create or replace function public.delete_own_account()
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  uid uuid := auth.uid();
begin
  if uid is null then
    raise exception 'not_authenticated' using errcode = '42501';
  end if;

  delete from auth.users where id = uid;
end;
$$;

comment on function public.delete_own_account() is
  'Permite que o usuário autenticado exclua a própria conta em auth.users (e public.profiles em cascata).';

revoke all on function public.delete_own_account() from public, anon;
grant execute on function public.delete_own_account() to authenticated;

-- ----------------------------------------------------------------------------
-- 7. Verificação rápida (opcional — descomente e rode para conferir)
-- ----------------------------------------------------------------------------
-- select tablename, rowsecurity, forcerowsecurity
--   from pg_tables where schemaname = 'public' and tablename = 'profiles';
-- select policyname, cmd, roles from pg_policies where tablename = 'profiles';
-- select routine_name from information_schema.routines
--   where routine_schema = 'public' and routine_name = 'delete_own_account';
