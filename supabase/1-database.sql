-- Truckly: tabellen en privacyregels. Plak alles in Supabase bij SQL Editor en klik op Run.
-- Opnieuw uitvoeren kan geen kwaad: bestaande gegevens blijven staan.

create table if not exists public.beheerders (user_id uuid primary key references auth.users on delete cascade);

create table if not exists public.profielen (
  user_id uuid primary key default auth.uid() references auth.users on delete cascade,
  naam text not null default '' check (char_length(naam) <= 80),
  truck text not null default '' check (char_length(truck) <= 60),
  keuken text not null default '' check (char_length(keuken) <= 80),
  instellingen jsonb not null default '{}' check (pg_column_size(instellingen) < 4000)
);

create table if not exists public.opvolging (
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  evenement_id text not null check (char_length(evenement_id) <= 200),
  status text not null default '' check (status in ('', 'interessant', 'benaderd', 'geboekt', 'nee')),
  notitie text not null default '' check (char_length(notitie) <= 1000),
  evenement jsonb not null default '{}' check (pg_column_size(evenement) < 4000),
  primary key (user_id, evenement_id)
);

create table if not exists public.klanten (
  id text primary key check (char_length(id) <= 80),
  email text check (char_length(email) <= 200),
  user_id uuid unique references auth.users on delete set null,
  config jsonb not null default '{}',
  prive jsonb not null default '{}'
);
create unique index if not exists klanten_email on public.klanten (lower(email));

-- Rijbeveiliging: zonder passende regel krijgt niemand iets te zien.
alter table public.beheerders enable row level security;
alter table public.profielen enable row level security;
alter table public.opvolging enable row level security;
alter table public.klanten enable row level security;

create or replace function public.ben_beheerder() returns boolean language sql stable security definer set search_path = '' as
$$ select exists (select 1 from public.beheerders b where b.user_id = (select auth.uid())) $$;

drop policy if exists "alleen eigen profiel" on public.profielen;
create policy "alleen eigen profiel" on public.profielen for all to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
drop policy if exists "alleen eigen opvolging" on public.opvolging;
create policy "alleen eigen opvolging" on public.opvolging for all to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
drop policy if exists "alleen beheerder" on public.klanten;
create policy "alleen beheerder" on public.klanten for all to authenticated using ((select public.ben_beheerder())) with check ((select public.ben_beheerder()));

-- Een klant leest alleen zijn eigen stijl en strategie, nooit de prijs of notities. De koppeling gaat op het bevestigde e-mailadres.
create or replace function public.mijn_klant() returns jsonb language plpgsql security definer set search_path = '' as $$
declare ik uuid := auth.uid(); mail text; uit jsonb;
begin
  if ik is null then return null; end if;
  select k.config into uit from public.klanten k where k.user_id = ik;
  if found then return uit; end if;
  select lower(u.email) into mail from auth.users u where u.id = ik and u.email_confirmed_at is not null;
  if mail is null then return null; end if;
  update public.klanten k set user_id = ik where lower(k.email) = mail and k.user_id is null returning k.config into uit;
  return uit;
end $$;

create or replace function public.klant_ontkoppelen() returns trigger language plpgsql set search_path = '' as
$$ begin if lower(new.email) is distinct from lower(old.email) then new.user_id := null; end if; return new; end $$;
drop trigger if exists klant_ontkoppelen on public.klanten;
create trigger klant_ontkoppelen before update of email on public.klanten for each row execute function public.klant_ontkoppelen();

-- Een gebruiker kan alleen zijn eigen account verwijderen. Profiel en planning verdwijnen mee.
create or replace function public.verwijder_mijn_account() returns void language plpgsql security definer set search_path = '' as
$$ begin if auth.uid() is null then raise exception 'niet ingelogd'; end if; delete from auth.users where id = auth.uid(); end $$;

-- Bezoekers zonder account krijgen nergens toegang toe.
revoke all on public.beheerders, public.profielen, public.opvolging, public.klanten from anon, authenticated;
grant select, insert, update, delete on public.profielen, public.opvolging, public.klanten to authenticated;
revoke execute on function public.ben_beheerder(), public.mijn_klant(), public.verwijder_mijn_account(), public.klant_ontkoppelen() from public, anon, authenticated;
grant execute on function public.ben_beheerder(), public.mijn_klant(), public.verwijder_mijn_account() to authenticated;
