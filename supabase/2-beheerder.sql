-- Maak eerst zelf een account in de agenda. Vul daarna hier je e-mailadres in en klik op Run.
insert into public.beheerders (user_id) select id from auth.users where lower(email) = lower('JOUW@EMAIL.NL') and email_confirmed_at is not null on conflict do nothing returning 'Je bent nu beheerder' as resultaat;
