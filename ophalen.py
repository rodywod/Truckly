#!/usr/bin/env python3
"""Haalt evenementen op uit de officiële bekendmakingen (KOOP, open data, CC0) en maakt er events.js van.

  python3 ophalen.py            nieuwe meldingen van de laatste 14 dagen, plus een jaar terug bij de eerste keer
  python3 ophalen.py --dagen 60 verder terugkijken
  python3 ophalen.py --test     alleen kijken of de bron werkt; er wordt niets opgeslagen
  python3 ophalen.py --bestand voorbeeld/meldingen.json   meldingen uit een bestand in plaats van internet

Alleen standaard-Python nodig. Er worden bewust geen adressen of namen van aanvragers bewaard.
"""
import argparse, datetime as dt, html, json, math, os, re, shutil, ssl, subprocess, sys, time, unicodedata, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

MAP = Path(__file__).resolve().parent
SRU = 'https://repository.overheid.nl/sru'
KOP = {'User-Agent': 'Truckly/1.0 (open data hergebruik)'}
RUBRIEKEN = ['evenementenvergunning', 'evenementmelding']
MND = {m: i + 1 for i, m in enumerate('januari februari maart april mei juni juli augustus september oktober november december'.split())}
MND.update(jan=1, feb=2, mrt=3, apr=4, jun=6, jul=7, aug=8, sep=9, sept=9, okt=10, nov=11, dec=12)
PLAATSEN = json.loads((MAP / 'plaatsen.json').read_text('utf-8'))
PK = {k.lower(): v for k, v in PLAATSEN.items()}
# Gemeenten die niet naar een plaats heten, met een centrale plaats voor de afstand.
GEMEENTE = {'Aa en Hunze': 'Gieten', 'Alphen-Chaam': 'Chaam', 'Altena': 'Almkerk', 'Ameland': 'Nes', 'Beekdaelen': 'Schinveld', 'Berg en Dal': 'Groesbeek', 'Bernheze': 'Heesch', 'BghU': 'Utrecht', 'Bodegraven-Reeuwijk': 'Bodegraven', 'Borger-Odoorn': 'Borger', 'Bronckhorst': 'Hengelo', 'Capelle aan den IJssel': 'Capelle aan den IJssel', 'Dantumadiel': 'Damwâld', 'De Bilt': 'Bilthoven', 'De Fryske Marren': 'Joure', 'De Ronde Venen': 'Mijdrecht', 'De Wolden': 'Zuidwolde', 'Den Bosch': "'s-Hertogenbosch", 'Dijk en Waard': 'Heerhugowaard', 'Dinkelland': 'Denekamp', 'Drechterland': 'Venhuizen', 'Echt-Susteren': 'Echt', 'Eemsdelta': 'Delfzijl', 'Eijsden-Margraten': 'Eijsden', 'Geldrop-Mierlo': 'Geldrop', 'Gemert-Bakel': 'Gemert', 'Gilze en Rijen': 'Rijen', 'Goeree-Overflakkee': 'Middelharnis', 'Gooise Meren': 'Bussum', 'Gulpen-Wittem': 'Gulpen', 'Haarlemmermeer': 'Hoofddorp', 'Halderberge': 'Oudenbosch', 'Heeze-Leende': 'Heeze', 'Het Hogeland': 'Winsum', 'Hoeksche Waard': 'Oud-Beijerland', 'Hof van Twente': 'Goor', 'Almere': 'Almere Stad', 'Katwijk': 'Katwijk aan Zee', 'Zoeterwoude': 'Zoeterwoude-Dorp', 'Borsele': 'Goes', 'Achtkarspelen': 'Surhuisterveen', 'Terschelling': 'West-Terschelling', 'Noordoostpolder': 'Emmeloord', 'Montferland': 'Didam', 'Landgraaf': 'Ubach over Worms', 'Lingewaard': 'Bemmel', 'Berkelland': 'Eibergen', 'Zwartewaterland': 'Hasselt', 'Vlieland': 'Oost-Vlieland', 'Bergen (L)': 'Nieuw-Bergen', 'Bergen (NH)': 'Bergen', 'Roerdalen': 'Sint Odiliënberg', 'Hollands Kroon': 'Wieringerwerf', 'Horst aan de Maas': 'Horst', 'Hulst': 'Hulst', 'Kaag en Braassem': 'Roelofarendsveen', 'Krimpenerwaard': 'Schoonhoven', 'Laarbeek': 'Beek en Donk', 'Land van Cuijk': 'Cuijk', 'Lansingerland': 'Bergschenhoek', 'Leidschendam-Voorburg': 'Voorburg', 'Leudal': 'Heythuysen', 'Loon op Zand': 'Loon op Zand', 'Maasdriel': 'Kerkdriel', 'Maasgouw': 'Maasbracht', 'Maashorst': 'Uden', 'Medemblik': 'Medemblik', 'Meierijstad': 'Veghel', 'Midden-Delfland': 'Schipluiden', 'Midden-Drenthe': 'Beilen', 'Midden-Groningen': 'Hoogezand', 'Moerdijk': 'Zevenbergen', 'Molenlanden': 'Hoornaar', 'Neder-Betuwe': 'Opheusden', 'Nissewaard': 'Spijkenisse', 'Noardeast-Fryslân': 'Dokkum', 'Noord-Beveland': 'Wissenkerke', 'Noordenveld': 'Roden', 'Nuenen, Gerwen en Nederwetten': 'Nuenen', 'Oldambt': 'Winschoten', 'Oost Gelre': 'Lichtenvoorde', 'Ooststellingwerf': 'Oosterwolde', 'Opsterland': 'Gorredijk', 'Oude IJsselstreek': 'Terborg', 'Overbetuwe': 'Elst', 'Peel en Maas': 'Panningen', 'Pekela': 'Oude Pekela', 'Pijnacker-Nootdorp': 'Pijnacker', 'Reimerswaal': 'Yerseke', 'Reusel-De Mierden': 'Reusel', 'Rozendaal': 'Velp', 'Rijssen-Holten': 'Rijssen', 'Schouwen-Duiveland': 'Zierikzee', 'Sittard-Geleen': 'Sittard', 'Sluis': 'Oostburg', 'Smallingerland': 'Drachten', 'Son en Breugel': 'Son', 'Stede Broec': 'Enkhuizen', 'Steenwijkerland': 'Steenwijk', 'Stichtse Vecht': 'Maarssen', 'Súdwest-Fryslân': 'Sneek', 'Texel': 'Den Burg', 'Tholen': 'Tholen', 'Twenterand': 'Vroomshoop', 'Tynaarlo': 'Vries', 'Tytsjerksteradiel': 'Burgum', 'Utrechtse Heuvelrug': 'Doorn', 'Valkenburg aan de Geul': 'Valkenburg', 'Velsen': 'IJmuiden', 'Vijfheerenlanden': 'Vianen', 'Voorne aan Zee': 'Hellevoetsluis', 'Waadhoeke': 'Franeker', 'Waterland': 'Monnickendam', 'West Betuwe': 'Geldermalsen', 'West Maas en Waal': 'Beneden-Leeuwen', 'Westerkwartier': 'Leek', 'Westerveld': 'Diever', 'Westerwolde': 'Ter Apel', 'Westland': 'Naaldwijk', 'Weststellingwerf': 'Wolvega', 'Wijdemeren': 'Loosdrecht', 'Zaanstad': 'Zaandam', 'Zuidplas': 'Zevenhuizen'}

# Volgorde telt: de eerste die past, wint. Kans 3 = eten centraal, 2 = publiek dat eet, 1 = kleinere kans.
SOORTEN = [('Foodfestival', 3, r'food|culinair|culinaire|culikaravaan|smaakmarkt|smaak aan|\bproeft\b|proeverij|street ?eat|bier ?fest|wijn ?fest|(?:bbq|barbecue|vreet|terrassen).?(?:fest|markt)|happen ?& ?tappen|stoer voer'),
           ('Koningsdag', 2, r'koningsda|koningsna|konings(?:markt|feest)|oranjefeest'), ('Carnaval', 1, r'carnaval|vastelao|hakken en stampen'), ('Kermis', 2, r'kermis'),
           ('Markt', 1, r'rommelmarkt|vlooienmarkt|vlomarkt|kofferbak|plant\w*markt|kleed\w* ?markt|snuffelmarkt|boekenmarkt|stoffenmarkt|vrijmarkt|kinder\w*markt'), ('Markt', 2, r'markt|braderie|fair\b|market\b'),
           ('Sport', 1, r'\brun\b|loop\b|marathon|wieler|avond ?-?(?:4|vier)[ -]?daagse|toernooi|triat|classic|obstacle|rit\b|\brace\b'),
           ('Festival', 2, r'festival|\blive\b|dance|openlucht(?!th)|verknipt|valley|\balive\b'), ('Festival', 1, r'concert|muziek|koren|theater'),
           ('Feest', 2, r'dorpsfeest|tentfeest|feestweek|feestweekend|volksfeest|stadsfeest|havenfeest|havendagen|zomerfeest|oogstfeest|bevrijding|oktoberf|pleinfeest|schuttersfeest|piratenf|dorpsdag|visserijdag'),
           ('Feest', 1, r'feest|fest\b|jubileum|event\b|zomer|veluwade|samen sterker|\btour\b|wijk')]
# Besloten, te klein of geen evenement voor een foodtruck.
NIET = r"""herdenk|stille tocht|(?:straat|buurt|hofjes?|tuin|kinder|schoolverlaters)[- ]?(?:feest|bbq|barbecue|borrel|markt|rommelmarkt)|\bstraat|\bbuurt|burendag|personeel|bedrijfsf|bedrijfsb|besloten|borrel|begrafenis|uitvaart|sint[ -]?maarten|sinterklaas|intocht|optocht|lampion|bruiloft|huwelijk|verjaardag|vuurwerk|filmopname|opnamedag|processie|collecte|vrijheidsmaaltijd
|leden(?:feest|vereniging|dag)|school|student|studie|kerkdienst|viering|openluchtdienst|kerkelijk|receptie|re[uü]nie|vergader|bijeenkomst|diploma|incidentele|festiviteit|schenk|sluitingstijd|kantine|bezwaar|besluit|prijsuitreiking|loterij|geluid|overkapping|standplaats|uw naam|doorkomst|informeren|bingo|klaverjas|dart|oud (?:en|&) ?nieuw|nieuwjaar|vreugdevu|opening|busvervoer|\bmijn\b|friend|(?<!\w)bbq$|^bbq|barbecue$|verkeersmaatregel|tijdelijke|plaatsen van|innemen|toertocht|rondrit|dagenregeling|afsluit|(?:bbq|barbecue)(?!.{0,3}(?:fest|markt))|slaapfeest|banenmarkt|bedrijventoernooi|kaartlees|\bburen\b|verloting|jubileumverkoping|clubtour|overnachting|openluchtzang|naamsbekendheid|kieptrekken|vaste sponsoren|\boprit\b|\bcafe\b.{0,3}$""".replace('\n', '')
STRAAT = r"(?:[A-Z][\w'’.-]*\s){0,3}[A-Z]?[\w'’.-]*(?:straat|weg|laan|plein|plantsoen|dijk|hof|singel|kade|pad|gracht|dreef|markt|baan|steeg|park|brink|dam|wal|ring|kamp)"
VOOR = r"^(?:(?:csi )?(?:terrein|weiland) nabij|aangepaste datum|geaccepteerde|evenement(?:en)?(?:melding|vergunning)?|melding|gemeld|ontvangen|kennisgeving|besluit|acceptatie|toestemming|toegekend|binnengekomen|verleende?|aangevraagd|aanvraag|vergunning|klein(?:schalig)?|niet belastend|organiseren(?: van)?|organisatie|organiseert|houden van|het houden|event(?=\s+[A-Z(])|voor|over|op|van|a|het|de|een|t\.?b\.?v\.?|jaarlijkse?)\b[ .:,/()–-]*"


def poets(n):
    """Maakt van een ruwe naam een nette. Geeft '' als er alleen een adres of ambtelijke tekst overblijft."""
    n = netjes(html.unescape(n)); n = re.sub(r'[|#]+', ' ', n).strip(); m = re.match(r'(?:stichting|vereniging|[A-Z][\w &.]+ B\.?V\.?)\b.{0,50}? voor (?:het |de |een )?(.{6,})', n); n = m[1] if m else n
    while True:
        k = re.sub(VOOR, '', n, flags=re.I).strip()
        if k == n: break
        n = k
    n = re.sub(r"\(?\b" + STRAAT + r"\s+\d+[\w-]*(?:\s+t/m\s+\d+)?\)?(?:,?\s*\d{4} ?[A-Z]{2}\b(?:\s+[A-Z][\w'-]+(?:[ -](?:aan|den|de|en|[A-Z][\w-]*))*)?)?", ' ', n)
    n = re.sub(r"\b(?:[A-Z]\w+ )?\d{4} ?[A-Z]{2}\b.*$", ' ', n)
    n = re.sub(r"\s+(?:op de locatie|op het perceel|ter hoogte van|ter gelegenheid|waarbij|welke plaats|bestaande uit|aan de|aan het|aan|in het centrum|in de|in het|op het|op de|vanaf|route|d\.d|t/m|tot en met|op volgende|op locatie|voor de jongere)\b.*$", '', n) or n
    n = re.sub(r"\s+(?:op|in|te|aan|bij|van|voor|en|o|de|het|a|d\.?|met|tijdens|\d{1,2},?\d* en|op \d.*)$", '', n.strip(' .,;:/()–-'))
    n = re.sub(r'\s+(?:t\.h\.v|t\.b\.v|inzake|nabij|in en nabij)\b.*$', '', n) or n
    n = re.sub(r'(?:\s+(?:op diverse dagen|tussen|editie|dd|tm|\d{1,2}[.-]\d{1,2}|dd \d+))+$', '', n) or n; n = re.sub(r'\s*@\s*', ' @ ', n)
    n = re.sub(r'\s+', ' ', n).strip(' .,;:/–-'); n = n + ')' if n.count('(') > n.count(')') else n.lstrip(')')
    if len(n) < 4 or len(n) > 80 or not re.search('[A-Za-z]{3}', n) or re.fullmatch(r'(?:grote |oude |nieuwe |vis|boter|haven|korte |lange )?markt(?: \d+\w*)?', n, re.I) or (re.fullmatch(STRAAT + r'(?:\s+(?:in|te)\s+.*)?', n) and not re.search(r'markt|konings|kermis|braderie|fair|feest|fest|loop\b|race|carnaval|concert|muziek|live|run\b|daagse|toernooi|culinair|food', n, re.I)): return ''
    if re.fullmatch(r'(?:grote|lokale|week|oude|nieuwe)? ?markt|muziek|live ?muziek|muziekoptreden|feest(?:je|avond)?|carnaval|festival|event|kermis horeca|open dag|optreden|concert|activiteiten?|diverse.*|jubileum(?:feest)?|toernooi|evenement.*|\d+ ?feest|zomer|live|fair|havenplein.*|locatie .*|test event.*|.*\) finish .*|zomeractiviteit|muziekevenement|festiviteiten', n, re.I): return n if n.lower() == 'carnaval' else ''
    return 'IJ' + n[2:] if n[:2].lower() == 'ij' else n[0].upper() + n[1:]



def netjes(s): return re.sub(r'\s+', ' ', s or '').strip()
def slug(s): return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode()).strip('-')
def dag(j, m, d):
    try: return dt.date(int(j), int(m), int(d))
    except ValueError: return None


# ---------- Datums ----------
WEG = [r'(?:datum\s+)?(?:ontvangst|ontvangen|ingekomen|besluitdatum|verzenddatum|verzonden|publicatie|ingediend|besluit(?:en)?|besloten|datum aanvraag|datum besluit|datum ontvangst)(?:\s+(?:aanvraag|op|door|is|genomen|verzonden))*\s*:?\s*(?:op\s+)?\d{1,2}[- ](?:\d{1,2}|[a-z]+)[- ]\d{4}',
       r'\bop\s+\d{1,2}[- ](?:\d{1,2}|[a-z]+)[- ]\d{4},?\s+(?:is|heeft|hebben|ontving|besloten|een besluit|een aanvraag|een verzoek)', r'(?:uiterlijk|tot en met|voor|vóór|vanaf)\s+(?:op\s+)?\d{1,2}[- ](?:\d{1,2}|[a-z]+)[- ]\d{4}\s+(?:een|of|kenbaar|bij|besl)',
       r'(?:besluit|beslissing)[^.\n]{0,40}uiterlijk op \d{1,2} [a-z]+ \d{4}', r'(?:opbouw|afbouw)[^\n]*']
M = '(' + '|'.join(sorted(MND, key=len, reverse=True)) + r')\.?'
TM = r'(?:t/m|tm|tot(?: en met)?|–|—|-)'


def datums(tekst):
    """Geeft [(begin, eind), ...] voor alle evenementdatums in de tekst."""
    s = ' ' + re.sub(r'[ \t]+', ' ', tekst.lower()) + ' '
    for w in WEG: s = re.sub(w, ' ', s)
    s = re.sub(r'\([^)]*\d{1,2}[.:]\d\d[^)]*\)', ' ', s)
    s = re.sub(r'\b(?:maan|dins|woens|donder|vrij|zater|zon)dag\b', '', s); s = re.sub(r'[ \t]+', ' ', s); uit = []
    def pak(rx, f):
        nonlocal s
        def g(m):
            for a, b in f(m) or []:
                if a and b and a <= b and (b - a).days <= 45: uit.append((a, b))
            return ' ~ '
        s = re.sub(rx, g, s)
    n = r'(\d{1,2})[-/](\d{1,2})[-/](\d{4})'
    pak(rf'begin ?datum:? (\d{{1,2}}) {M} (\d{{4}})\s+eind ?datum:? (\d{{1,2}}) {M} (\d{{4}})', lambda m: [(dag(m[3], MND[m[2]], m[1]), dag(m[6], MND[m[5]], m[4]))])
    pak(rf'datum van:? {n}\s+datum t/m:? {n}', lambda m: [(dag(m[3], m[2], m[1]), dag(m[6], m[5], m[4]))])
    pak(rf'{n} ?{TM} ?{n}', lambda m: [(dag(m[3], m[2], m[1]), dag(m[6], m[5], m[4]))])
    pak(rf'(\d{{1,2}}) {M} (?:(\d{{4}}) )?{TM} (\d{{1,2}}) {M} (\d{{4}})', lambda m: [(dag(m[3] or m[6], MND[m[2]], m[1]), dag(m[6], MND[m[5]], m[4]))])
    pak(rf'(\d{{1,2}}) ?{TM} ?(\d{{1,2}}) {M} (\d{{4}})', lambda m: [(dag(m[4], MND[m[3]], m[1]), dag(m[4], MND[m[3]], m[2]))])
    def reeks(m):
        jaar, r = m[0].split()[-1], []
        for stuk in re.finditer(rf'((?:\d{{1,2}}(?: ?(?:,|&|\+|en) ?)?)+) ?{M}', m[0]):
            ds = [dag(jaar, MND[stuk[2]], x) for x in re.findall(r'\d{1,2}', stuk[1])]; r += [d for d in ds if d]
        r.sort(); g = []
        for d in r:
            if g and (d - g[-1][1]).days == 1: g[-1] = (g[-1][0], d)
            else: g.append((d, d))
        return g
    s = re.sub(r'\(\+[^)]*\)', '', s)
    pak(rf'\d{{1,2}}(?: ?(?:,|&|\+|en|{M}) ?(?:en )?\d{{1,2}})* {M} \d{{4}}', reeks)
    pak(n, lambda m: [(dag(m[3], m[2], m[1]),) * 2])
    return sorted(set(uit))


# ---------- Naam, soort en plaats ----------
EIND = rf'(?=\s*(?:\n|$|;|(?<! \w)(?<!\.\w)\.\s(?-i:[A-Z])|\.$|\bdatum\b|\blocatie\b|,? (?:op|van|vanaf|periode|voor) (?:de |zaterdag |zondag |maandag |vrijdag |donderdag |woensdag |dinsdag )?\d|,? \d{{1,2}} (?:t/m|en|&|{M})|,? \d{{1,2}}[-/]\d| ter hoogte| te (?-i:[A-Z])|, (?-i:[A-Z])| aan de? | op de locatie| in de? | \(zaak))'
NAAM = [r'naam evenement:\s*(.+?)', r'voor [“"](.+?)[”"]', r'•\s*(?!evenement:|onderwerp:|datum|locatie|aanvraag|meerjarige)(?:[^\n]{3,40}? (?:--|–|-) (?=[^\n]*[a-z]{3}[^\n]*\d))?(.+?)', r'omschrijving:?\s*(?:het houden van (?:de |het |een )?)?(?:toelichting: )?["“]?(.+?)["”]?', r'omschrijving "(.+?)"', r'onderwerp:\s*(.+?)', r'\bevenement:\s*(.+?)', r'\bvoor:\s*(.+?)',
        r'vergunning voor (?:het )?(foodtruck.+?)', r'(?:voor het evenement|het mogen houden van (?:evenement|event))\s+(.+?)', r'organiseren van (?:het |de |een )?(.+?)', r'(?:vergunningaanvraag|vergunning aangevraagd|aangevraagd|aanvraag is|is aangevraagd) voor (?:het evenement |de |het )?(.+?)',
        r'houden van (?:het |de |een )?(.+?)', r'toestemming voor (?:het |de )?(?:voor )?(?:evenement )?(.+?)', r'aanvraag ontvangen voor (?:een |de |het )?(.+?)', r'aanvraag (?:evenement(?:envergunning)?|vergunning)(?: voor| ontvangen)?[,:]? (?:voor )?(.+?)', r'verleend (?:voor|aan) (.+?)']
VOORAF = r'^(?:gemeente [\w\'’ -]+? - |burgemeester van [\w ]+ - |kennisgeving |ontvangst |ontvangen |ingekomen |verleende? |besluit |publicatie |aangevraagde? |evenementaanvraag |aanvraag |een |de |het |event |evenementenvergunning(?:en)?|evenementvergunning|evenement |vergunning |meerjarige |voor |het organiseren van |[ :,\-–])+'
SAAI = r'^(?:een evenement|evenement|evenementenvergunning|vergunning|activiteit.*|diverse.*|een|horeca|voor|op|het|)$'


def naam(titel, tekst):
    for bron in (tekst, titel):
        for rx in NAAM:
            for m in re.finditer(rx + EIND, bron, re.I):
                x = schoon(m[1])
                if len(x) > 3 and len(x) < 90 and not re.match(SAAI, x, re.I) and re.search('[a-z]', x, re.I) and not re.search(r'vergunning|aanvraag|zaaknummer|gemeente', x, re.I): return x
    for d in re.split(r' - |, ', titel):      # "Gemeente X - evenementenvergunning - datum - naam"
        if not re.search(r'vergunning|aanvraag|gemeente|^\d|\d{4} ?[A-Z]{2}\b', d, re.I) and any(re.search(q[2], d, re.I) for q in SOORTEN): return schoon(d)
    m = re.search(r'\b((?:Kermis|Braderie|Jaarmarkt|Koningsdag|Foodtruckfestival|Oktoberfeest) (?:in )?[A-Z][\w-]+)', titel)
    if m: return schoon(m[1])
    x = schoon(re.sub(VOORAF, '', titel, flags=re.I)); x = re.split(r',|\(|: | op \d', x)[0].strip()
    return x if len(x) > 3 and not re.match(SAAI, x, re.I) and not re.search(r'vergunning|aanvraag|^gemeente|\d{4} ?[A-Z]{2}\b', x, re.I) else ''


def schoon(x):
    x = html.unescape(netjes(x)); x = re.sub(rf'[,–—-]?\s*(?:op |van )?\d{{1,2}}(?: ?(?:,|&|en|t/m|tm|-) ?\d{{1,2}})* (?:{M})(?: \d{{4}})?.*$', '', x, flags=re.I); x = re.sub(r'\b20\d\d(?:[-, ]+20\d\d)*\b', '', x)
    x = re.sub(r'^(?:evenement: ?|het organiseren van |het houden van |het evenement |de |het |een )', '', x, flags=re.I)
    x = re.sub(r"[“”‘\"]|(?<!\w)['’]|['’](?!\w)", '', x)
    return re.sub(r'\s+', ' ', x).strip(' .,;:-–—')


def soort(n, tekst):
    for bron in (n, re.sub(r'evenementen?\w*', '', tekst)):
        for s, k, rx in SOORTEN:
            if re.search(rx, bron, re.I): return s, k
    return None, 0


def plek(gemeente, tekst):
    """Alleen gemeente en plaatsnaam; straat en huisnummer worden niet bewaard."""
    g = PK.get(GEMEENTE.get(gemeente, gemeente).lower()); basis = g[0] if g else None; kand = []
    for m in re.finditer(r"\d{4} ?[A-Z]{2},? ([A-Z][\w'’-]+(?: (?:aan|den|de|en|op|in|van|[A-Z])[\w'’-]*)*)|\b(?:te|in|centrum(?: van)?) ((?:'s-)?[A-Z][\w'’-]+(?: (?:aan|den|de|en|op|[A-Z])[\w'’-]*)*)", tekst): kand.append(m[1] or m[2])
    kand += re.findall(r"[A-Z][\w'’-]{3,}", tekst)
    for k in kand:
        while k:
            r = PK.get(k.lower().rstrip('.,'))
            if r:
                b = min(r, key=lambda q: afstand(q, basis)) if basis else r[0]
                if not basis or afstand(b, basis) < 22: return next((p for p in PLAATSEN if p.lower() == k.lower().rstrip('.,')), k), b
            k = k.rpartition(' ')[0]
    return gemeente, basis


def afstand(a, b):
    p = math.pi / 180; h = math.sin((b[0] - a[0]) * p / 2) ** 2 + math.cos(a[0] * p) * math.cos(b[0] * p) * math.sin((b[1] - a[1]) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


# ---------- Melding naar evenement ----------
def lees(r):
    r = {**r, 'gemeente': 'Den Haag' if r['gemeente'] == "'s-Gravenhage" else r['gemeente']}; return lees_(r)


def lees_(r):
    """r: {id, titel, gemeente, datum, tekst, url}. Geeft evenementen terug, of een reden om over te slaan."""
    alles = r['titel'] + '\n' + r.get('tekst', ''); pub = dt.date.fromisoformat(r['datum'][:10]); n = poets(naam(r['titel'], r.get('tekst', '')))
    if not n: return [], 'geen naam'
    if re.search(NIET, n, re.I) and not re.search('foodtruck', n, re.I): return [], 'niet geschikt'
    s, k = soort(n, '')
    if not s: return [], 'niet geschikt'
    # Meerjarige vergunning: "2026, 2027 en 2028"
    jaren = [int(x) for x in re.findall(r'\b(20\d\d)\b', alles)] if re.search(r'meerjarig|in de jaren|20\d\d ?- ?20\d\d ?- ?20\d\d', alles, re.I) else []
    meer = re.search(r'20\d\d t/m (20\d\d)', alles); tot = max(jaren + ([int(meer[1])] if meer else []), default=0)
    ds = [(a, b) for a, b in datums(alles) if a >= pub - dt.timedelta(days=30) and a <= pub + dt.timedelta(days=560)]
    ds = [x for x in ds if x[1] >= pub - dt.timedelta(days=2)] or ds     # ontvangstdatums liggen altijd voor de publicatie
    if not ds: return [], 'geen datum'
    status = 'verleend' if re.search(r'verleen(?:d|t|de)\b|verleende|toestemming voor|besloten (?:een|de) \w*vergunning', alles, re.I) and not re.search(r'nog niet|ontvangen aanvraag|aanvraag ontvangen|heeft de volgende aanvraag', alles, re.I) else 'aangevraagd'
    if re.search(r'geweigerd|ingetrokken|buiten behandeling|geannuleerd', alles, re.I): status = 'vervallen'
    if re.search('foodtruck', alles, re.I): k = max(k, 3)
    p, xy = plek(r['gemeente'], alles)
    return [dict(id=slug(f"{r['gemeente']}-{n}-{a}"), naam=n[0].upper() + n[1:], soort=s, kans=k, begin=str(a), eind=str(b), gemeente=r['gemeente'], plaats=p, provincie=xy[2] if xy else '', xy=xy[:2] if xy else None, status=status, gepubliceerd=str(pub), bron=r['url'], gezien=[a.year], tot=tot) for a, b in ds], ''


KERN = r'\b(?:het|de|een|van|en|in|op|te|festival|evenement|20\d\d|editie|mini)\b'
def zelfde(a, b):
    if a['gemeente'] != b['gemeente']: return False
    w = lambda e: {x for x in re.split(r'\W+', re.sub(KERN, ' ', e['naam'].lower().replace('foodtruckfestival', 'foodtruck'))) if len(x) > 2} - {e['plaats'].lower(), e['gemeente'].lower()}
    x, y = w(a), w(b)
    return bool(x and y) and len(x & y) / min(len(x), len(y)) >= .6 or slug(a['naam']) == slug(b['naam'])


def pasen(j):
    a, b, c = j % 19, j // 100, j % 100; d, e = b // 4, b % 4; g = (8 * b + 13) // 25; h = (19 * a + b - d - g + 15) % 30; i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7; m = (a + 11 * h + 22 * l) // 451; return dt.date(j, (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1)


def volgend_jaar(d, n):
    """Zelfde weekdag een jaar later; vaste feestdagen houden hun datum."""
    j = d.year + 1
    if re.search('koningsdag', n, re.I) or (d.month, d.day) == (4, 27): x = dt.date(j, 4, 27); return x - dt.timedelta(days=1) if x.weekday() == 6 else x
    if re.search('bevrijding', n, re.I) and (d.month, d.day) == (5, 5): return dt.date(j, 5, 5)
    if re.search('carnaval|vastelaoves|hemelvaart|pinkster|paas|pasen', n, re.I): return pasen(j) + (d - pasen(d.year))
    return d + dt.timedelta(days=364 if (d + dt.timedelta(days=364)).year == j else 371)


def opschonen(E):
    """Past de huidige regels ook toe op evenementen die eerder zijn opgeslagen."""
    uit = []
    for e in E:
        if not e['bron'].startswith('https://zoek.officielebekendmakingen.nl/'): uit.append(e); continue
        n = poets(e['naam']); s, k = soort(n, '') if n else (None, 0)
        if not s or (re.search(NIET, n, re.I) or re.search(NIET, e['naam'], re.I)) and not re.search('foodtruck', n, re.I): continue
        g = 'Den Haag' if e['gemeente'] == "'s-Gravenhage" else e['gemeente']; p, xy = (e['plaats'], e['xy'])
        if not xy or g == 'Almere':
            p, q = plek(g, n); xy = q[:2] if q else None; e = {**e, 'provincie': q[2] if q else ''}
        uit.append({**e, 'naam': n, 'soort': s, 'kans': k, 'gemeente': g, 'plaats': p, 'xy': xy})
    return uit


def voeg_samen(oud, nieuw, vandaag):
    """Dubbele meldingen samenvoegen en voor elk evenement van afgelopen jaar de volgende editie verwachten."""
    E, per = [], {}
    for e in sorted(oud + nieuw, key=lambda e: e['gepubliceerd']):
        if e['status'] == 'verwacht': continue
        buur = per.setdefault(e['gemeente'], [])
        z = next((x for x in buur if x['begin'][:4] == e['begin'][:4] and abs((dt.date.fromisoformat(x['begin']) - dt.date.fromisoformat(e['begin'])).days) <= 2 and zelfde(x, e)), None)
        if z: z.update({k: e[k] for k in ('begin', 'eind', 'status', 'gepubliceerd', 'bron')}, kans=max(z['kans'], e['kans']), tot=max(z['tot'], e['tot']))
        else: x = dict(e); E.append(x); buur.append(x)
    V = []
    for e in sorted(E, key=lambda e: e['begin'], reverse=True):
        b, f = dt.date.fromisoformat(e['begin']), dt.date.fromisoformat(e['eind'])
        if e['status'] == 'vervallen' or f >= vandaag or ((vandaag - f).days > 400 and e['tot'] < vandaag.year): continue
        nb = volgend_jaar(b, e['naam'])
        while nb < vandaag and nb.year < e['tot']: nb = volgend_jaar(nb, e['naam'])
        if nb < vandaag or any(abs((dt.date.fromisoformat(x['begin']) - nb).days) < (3 if x['bron'] == e['bron'] else 60) and zelfde(x, e) for x in per[e['gemeente']]): continue
        jr = sorted({int(x['begin'][:4]) for x in per[e['gemeente']] if zelfde(x, e)})
        v = {**e, 'id': slug(f"{e['gemeente']}-{e['naam']}-verwacht-{nb}"), 'begin': str(nb), 'eind': str(nb + (f - b)), 'vorige': e['begin'], 'status': 'vast' if e['tot'] >= nb.year else 'verwacht', 'gezien': jr}; V.append(v); per[e['gemeente']].append(v)
    for v in V:
        if v['status'] == 'vast': v['status'] = 'meerjarig'
    return E, V


# ---------- Internet ----------
VIA_CURL = False


def haal_curl(url):
    """Haalt op met curl van het systeem. Dat controleert het certificaat ook, maar met de certificaten van Windows zelf."""
    curl = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'curl.exe') if os.name == 'nt' else shutil.which('curl')
    if not curl or not os.path.exists(curl): raise RuntimeError('curl staat niet op deze computer.')
    p = subprocess.run([curl, '-q', '-sS', '--fail', '-L', '--proto', '=https', '--proto-redir', '=https', '--max-time', '60', '--max-filesize', '20000000', '-A', KOP['User-Agent'], '--url', url], capture_output=True)
    if p.returncode: raise RuntimeError(f'curl-fout {p.returncode}: ' + p.stderr.decode('utf-8', 'replace').strip()[:300])
    return p.stdout


def haal(url, pogingen=3):
    global VIA_CURL
    for i in range(pogingen):
        try:
            if VIA_CURL: return haal_curl(url)
            with urllib.request.urlopen(urllib.request.Request(url, headers=KOP), timeout=60) as r: return r.read(20_000_000)
        except Exception as f:
            if not VIA_CURL and isinstance(getattr(f, 'reason', f), ssl.SSLCertVerificationError):
                print('Python herkent het certificaat niet. Ik gebruik de certificaatcontrole van je computer.'); VIA_CURL = True
                return haal(url, pogingen)
            if i == pogingen - 1 or getattr(f, 'code', 500) in (400, 403, 404) or 'curl-fout 60' in str(f): raise
            time.sleep(3 * (i + 1))


def lok(e): return e.tag.rsplit('}', 1)[-1]
def records(xml):
    w = ET.fromstring(xml); fout = [netjes(''.join(x.itertext())) for x in w.iter() if lok(x) == 'diagnostic']
    if fout: raise RuntimeError('De bron meldt: ' + fout[0][:300])
    tot = next((int(x.text) for x in w.iter() if lok(x) == 'numberOfRecords' and (x.text or '').isdigit()), 0); uit = []
    for r in (x for x in w.iter() if lok(x) == 'record'):
        v = {}
        for x in r.iter():
            if not len(x) and x.text and x.text.strip(): v.setdefault(lok(x), []).append(x.text.strip())
        i = next((q for q in v.get('identifier', []) if re.match(r'^[a-z]+-\d{4}-\d+$', q)), None); een = lambda *k: next((v[q][0] for q in k if q in v), '')
        if i and een('title'): uit.append(dict(id=i, titel=netjes(een('title')), gemeente=re.sub(r'^gemeente ', '', een('creator'), flags=re.I), datum=(een('available', 'issued', 'date', 'modified') or '')[:10], tekst='\n'.join(v.get('abstract', [])), url=f'https://zoek.officielebekendmakingen.nl/{i}.html'))
    return tot, uit


def zoek(van, tot, rubriek, maximum=1000):
    start, alles = 1, []
    while True:
        q = f'(c.product-area==officielepublicaties AND dt.type=="{rubriek}" AND dt.modified>={van} AND dt.modified<{tot})'
        n, r = records(haal(SRU + '?' + urllib.parse.urlencode({'query': q, 'startRecord': start, 'maximumRecords': maximum}))); alles += r; start += maximum
        if not r or start > n or start > 9000: return n, alles
        time.sleep(.5)


def paginatekst(url):
    t = haal(url).decode('utf-8', 'replace'); m = re.search(r'(?is)<(?:main|article|div[^>]+(?:id|class)="[^"]*(?:broodtekst|content|publicatie)[^"]*")[^>]*>(.*)', t); t = m[0] if m else t
    t = re.sub(r'(?is)<(script|style|nav|header|footer)\b.*?</\1>', ' ', t); t = re.sub(r'(?i)<(?:br|/p|/li|/tr|/h\d|/div)[^>]*>', '\n', t); t = html.unescape(re.sub(r'<[^>]+>', ' ', t))
    return '\n'.join(x for x in map(netjes, t.splitlines()) if x)[:6000]


def main():
    a = argparse.ArgumentParser(); a.add_argument('--dagen', type=int); a.add_argument('--test', action='store_true'); a.add_argument('--bestand'); a.add_argument('--vandaag'); a.add_argument('--paginas', type=int, default=1500, help='hoogstens zoveel losse publicaties openen'); a = a.parse_args()
    vandaag = dt.date.fromisoformat(a.vandaag) if a.vandaag else dt.date.today()
    if a.test:
        n, r = zoek(vandaag - dt.timedelta(days=4), vandaag + dt.timedelta(days=1), RUBRIEKEN[0], 5); print(f'De bron werkt: {n} meldingen in de laatste dagen.'); [print(' -', x['gemeente'], '|', x['titel']) for x in r[:5]]
        if r: print('Tekst van de eerste publicatie:', paginatekst(r[0]['url'])[:300]); return
        sys.exit('Er kwamen geen meldingen terug. Kijk of de zoekvraag nog klopt met de handleiding.')
    f = MAP / 'events.json'; oud = json.loads(f.read_text('utf-8')) if f.exists() else {'evenementen': [], 'verwerkt': []}; eerste = not oud.get('live')
    klaar = set(oud.get('verwerkt', [])); ruw = []
    if a.bestand: ruw = json.loads(Path(a.bestand).read_text('utf-8')); klaar = set(); oud = {'evenementen': []}
    else:
        if eerste: oud = {'evenementen': [], 'verwerkt': []}; klaar = set()
        achter = oud.get('achter', True); dagen = a.dagen or (400 if eerste or achter else 14); d = vandaag - dt.timedelta(days=dagen)
        while d <= vandaag:
            e = min(d + dt.timedelta(days=15), vandaag + dt.timedelta(days=1))
            for q in RUBRIEKEN: n, r = zoek(d, e, q); ruw += r; print(f'{d} tot {e} {q}: {len(r)} van {n}')
            d = e
            if d > vandaag: break
    N, weg, open_, over = [], {}, 0, 0; verwerkt = set(klaar)
    for r in ruw:
        if r['id'] in klaar or not r['datum'] or not r['gemeente']: continue
        ev, reden = lees(r)
        if not ev and reden != 'niet geschikt' and not a.bestand and not re.search(NIET, r['titel'], re.I):
            if open_ >= a.paginas: over += 1; continue      # de volgende keer verder
            open_ += 1
            try: r['tekst'] = paginatekst(r['url']); ev, reden = lees(r); time.sleep(.3)
            except Exception as x: print('  overgeslagen:', r['id'], x); continue
        verwerkt.add(r['id']); N += ev
        if not ev: weg[reden] = weg.get(reden, 0) + 1
        if not ev and a.bestand: print('  niet gebruikt:', reden, '|', r['titel'][:90])
    extra = MAP / 'handmatig.json'
    if extra.exists():
        for x in json.loads(extra.read_text('utf-8')):
            p, xy = plek(x['gemeente'], x.get('plaats', '')); s, k = soort(x['naam'], x['naam'])
            N.append(dict(id=slug(f"{x['gemeente']}-{x['naam']}-{x['begin']}"), naam=x['naam'], soort=x.get('soort', s or 'Festival'), kans=x.get('kans', k or 2), begin=x['begin'], eind=x.get('eind', x['begin']), gemeente=x['gemeente'], plaats=x.get('plaats', p), provincie=xy[2], xy=xy[:2], status=x.get('status', 'aangekondigd'), gepubliceerd=x.get('gepubliceerd', '2000-01-01'), bron=x['bron'], gezien=[int(x['begin'][:4])], tot=0))
    E, V = voeg_samen(opschonen(oud['evenementen']), N, vandaag); grens = str(vandaag - dt.timedelta(days=800)); E = [e for e in E if e['eind'] >= grens]
    f.write_text(json.dumps({'live': not a.bestand, 'achter': over > 0, 'bijgewerkt': str(vandaag), 'evenementen': E, 'verwerkt': sorted(verwerkt)[-60000:] if not a.bestand else []}, ensure_ascii=False, indent=0), 'utf-8')
    toon = sorted([e for e in E if e['eind'] >= str(vandaag) and e['status'] != 'vervallen'] + V, key=lambda e: e['begin'])
    toon = [{k: v for k, v in e.items() if k not in ('tot', 'gepubliceerd', 'provincie')} for e in toon]
    (MAP / 'events.js').write_text('window.AGENDA = ' + json.dumps({'live': not a.bestand, 'bijgewerkt': str(vandaag), 'evenementen': toon}, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c') + ';\n', 'utf-8')
    print(f'{len(toon)} komende evenementen: {sum(e["status"] in ("verwacht", "meerjarig") for e in toon)} verwacht, de rest gemeld. Niet gebruikt: {weg or "geen"}' + (f' Nog {over} meldingen te openen; de volgende keer gaat het script verder.' if over else ''))


if __name__ == '__main__':
    try: main()
    except KeyboardInterrupt: sys.exit('Gestopt.')
    except Exception as f: sys.exit(f'Het ophalen is niet gelukt.\nReden: {type(f).__name__}: {f}')
