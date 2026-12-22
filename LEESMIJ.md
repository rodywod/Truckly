# Truckly

Haalt elke nacht evenementen op uit de officiële bekendmakingen van gemeenten en toont ze in een agenda voor foodtrucks.

## Op je eigen computer
1. Installeer Python 3 van python.org.
2. Open een terminal in deze map en controleer de bron: `python3 ophalen.py --test` (op Windows: `py ophalen.py --test`).
3. Werkt dat, haal dan alles op: `python3 ophalen.py`. De eerste keer kijkt hij ruim een jaar terug en opent hij hoogstens 1500 losse publicaties. Dat kan een half uur duren.
4. Open `index.html` in je browser.

## Elke nacht vanzelf, gratis via GitHub
1. Maak een account op github.com en daarna een nieuwe, openbare repository.
2. Upload alle bestanden uit deze map, ook de map `.github`.
3. Ga naar *Actions*, kies *Evenementen ophalen* en klik op *Run workflow*.
4. Ga naar *Settings > Pages* en kies bij *Branch* voor `main`. Je agenda krijgt dan een eigen webadres.

De repository is openbaar. Zet er dus nooit klantgegevens of wachtwoorden in.

## Inloggen instellen met Supabase

Zolang `config.js` leeg is, opent de agenda op je eigen computer zonder inlog. Op een website blijft hij dan dicht.

1. Maak op supabase.com een nieuw project aan, los van je andere apps. Kies een regio in de EU.
2. Open *SQL Editor*, plak de inhoud van `supabase/1-database.sql` en klik op *Run*.
3. Kopieer de project-URL en de openbare sleutel (`sb_publishable_...`, onder *Settings > API Keys*) naar `config.js`. Gebruik nooit een sleutel met `sb_secret_` of `service_role`.
4. Ga naar *Authentication > URL Configuration* en vul bij *Site URL* en *Redirect URLs* het adres van je agenda in, bijvoorbeeld `https://jouwnaam.github.io/truckly/`.
5. Controleer bij *Authentication*, onder de instellingen voor e-mail, dat bevestigen van het e-mailadres en *Secure email change* aanstaan. Zet de minimale wachtwoordlengte op 10.
6. Stel onder *Authentication > Emails > SMTP Settings* een eigen maildienst in. Zonder maildienst krijgen alleen leden van je Supabase-team bevestigingsmails.
7. Upload alles, open je agenda en maak een account voor jezelf. Bevestig je e-mailadres.
8. Vul je e-mailadres in `supabase/2-beheerder.sql` in en voer dat uit in de *SQL Editor*. Log daarna opnieuw in; je ziet dan *Klanten beheren*.

### Een klant zijn eigen stijl geven
Vul bij *Klanten beheren > Bedrijf* het e-mailadres in waarmee de klant zich registreert. Na het inloggen krijgt die klant vanzelf zijn eigen stijl en strategie.

### Wie kan wat zien?
- Een gebruiker ziet en wijzigt alleen zijn eigen profiel, planning en notities. De database dwingt dat af.
- Een beheerder kan in de app stijlen beheren, maar geen planning of notities van gebruikers lezen.
- Als eigenaar van het Supabase-project kun je technisch wel bij alle gegevens. Zet daarom tweestapsverificatie aan en meld dit in je privacyverklaring.
- De lijst met evenementen (`events.js`) is openbare informatie en niet afgeschermd.

## Bestanden
- `ophalen.py`: ophalen, herkennen en volgende edities voorspellen
- `handmatig.json`: evenementen die je zelf toevoegt
- `events.js`: de lijst die de agenda laat zien
- `index.html` en `app.js`: de agenda
- `stijl.js` en `beheer.js`: stijlen en je beheeromgeving
- `klant.html`: hetzelfde als `index.html`, voor het voorbeeld in het beheer
- `konto.js`, `config.js` en `supabase.js`: inloggen en profiel
- `logo`: het Truckly-logo als SVG en PNG
- `supabase`: de database met privacyregels
- `voorbeeld/meldingen.json`: echte meldingen om mee te testen

## Goed om te weten
- `verwacht` is een schatting: het evenement was er vorig jaar, maar voor de nieuwe editie is nog niets gemeld.
- Adressen en namen van aanvragers worden niet bewaard.
- Bronnen: officiële bekendmakingen (KOOP, CC0), plaatsgegevens van GeoNames (CC BY 4.0), landsgrens van Natural Earth.
