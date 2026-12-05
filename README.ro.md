<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-light.png">
    <img src="meshbot/static/brand/logo-480.png" alt="MeshBot" width="220">
  </picture>
</p>

# MeshBot

**Română** · [English](README.md)

**O hartă privată, live, și boți ajutători pentru grupul tău MeshCore, pe radioul tău și pe calculatorul tău.**

MeshBot se conectează la un radio MeshCore în modul *companion*, prin USB sau WiFi. Întreabă dispozitivele grupului
unde sunt și le arată pe o hartă pe care doar tu o poți deschide. Pe același radio rulează boți mici care răspund la comenzi,
te anunță când cineva iese dintr-o zonă sau nu mai e auzit și trimit mesaje programate.
Fără cloud și fără cont: pozițiile rămân pe calculatorul tău.

---

## Cuprins

- [La ce folosește](#la-ce-folosește)
- [Cum funcționează](#cum-funcționează)
- [Ce poate face](#ce-poate-face)
- [Ce îți trebuie](#ce-îți-trebuie)
- [Instalare](#instalare): [Windows](#windows) · [Linux / Raspberry Pi](#linux--raspberry-pi-serviciu) · [Docker](#docker) · [Din sursă](#din-sursă)
- [Prima pornire](#prima-pornire)
- [Folosire zilnică](#folosire-zilnică)
- [Boții](#boții)
- [Canale](#canale)
- [Telegram și Signal](#telegram-și-signal)
- [Comenzi și variabile](#comenzi-și-variabile)
- [Confidențialitate și siguranță](#confidențialitate-și-siguranță)
- [Fii cuminte cu rețeaua](#fii-cuminte-cu-rețeaua)
- [Configurare](#configurare)
- [Actualizare, backup, dezinstalare](#actualizare-backup-dezinstalare)
- [Probleme frecvente](#probleme-frecvente)
- [Pentru dezvoltatori](#pentru-dezvoltatori)
- [Licență](#licență)

---

## La ce folosește

[MeshCore](https://meshcore.co.uk) e o rețea mesh LoRa care merge fără rețea de telefonie și fără internet: radiouri mici care își transmit
mesajele unul altuia. MeshBot ajută când un grup folosește MeshCore și vrea să știe unde e fiecare:

- **familie sau prieteni** pe munte, în excursie, la un festival, unde semnalul de telefon e slab sau lipsește;
- **cluburi și echipe**: drumeți, bicicliști, radioamatori, voluntari, exerciții de căutare-salvare, organizatori de evenimente;
- **o bază acasă** care urmărește grupul și răspunde la întrebări prin rețea („unde e toată lumea?”).

E gândit pentru **un grup, o instalare**: fiecare om sau grup își rulează propriul MeshBot, cu propriul radio.
Nimic nu se împarte cu alți utilizatori ai aplicației.

## Cum funcționează

```
 dispozitivele grupului         rețeaua                   acasă la tine
┌──────────────┐          ┌───────────────┐       ┌─────────────────────────────┐
│ telefon+radio│  ◄─────► │   repetoare   │ ◄───► │ radio companion (USB / WiFi)│
│ handheld GPS │   LoRa   │ (comunitatea) │       │            │                │
└──────────────┘          └───────────────┘       │   MeshBot (aplicația asta)  │
                                                  │   hartă · boți · bază date  │
                                                  └────────────┬────────────────┘
                                                               │ browser, parolă
                                                       PC · telefon · tabletă
```

1. MeshBot vorbește cu **propriul radio** (firmware companion), prin USB sau WiFi.
2. La câteva minute, botul **Localizator** cere fiecărui membru de pe hartă poziția, printr-un mesaj direct criptat (telemetrie).
3. Dispozitivele care au permis locația pentru contactul botului răspund cu poziția GPS. Pentru celelalte, MeshBot estimează poziția
   din advert sau după repetorul prin care sunt auzite.
4. Pozițiile se salvează într-o bază de date locală și apar live pe hartă, cu traseul pe 24 de ore.
5. Ceilalți boți folosesc același radio ca să răspundă la comenzi și să trimită alerte.

## Ce poate face

- **Hartă privată, live,** a grupului: poziția GPS, cercul de precizie, vechimea poziției, traseul pe 6 h / 24 h / 7 zile, repetoarele din zonă, 5 hărți de bază.
- **Cinci feluri de boți**, mai mulți pe același radio: Localizator, Asistent (comenzile tale), Santinelă (alerte de zonă și de tăcere), Mesaj programat și un releu Telegram / Signal care copiază ce alegi într-un chat de pe telefon.
- **Mai multe radiouri**: fiecare bot rulează pe radioul ales, USB sau WiFi.
- **Canale**: vezi canalele radioului, adaugi canale private sau `#`, iar boții pot răspunde la `!comenzi` pe canal.
- **Ghid pentru telefon**: butonul „Anunță-te acum” și pașii pentru a adăuga botul pe telefon.
- **Ghid de instalare**, parolă, română și engleză.
- **Limite** care protejează airtime-ul rețelei (vezi [Fii cuminte cu rețeaua](#fii-cuminte-cu-rețeaua)).

## Ce îți trebuie

| | |
|---|---|
| **Un radio pentru bot** | O placă MeshCore cu firmware **companion**, folosită doar de MeshBot. Pe USB: Heltec V3/V4, LilyGO T3-S3, RAK4631, Seeed XIAO, M5Stack Cardputer și altele. Pe WiFi: o placă ESP32 cu firmware **companion WiFi**. Îl instalezi cu [MeshCore web flasher](https://flasher.meshcore.co.uk). |
| **Un calculator pornit mereu** | Windows, Linux sau Raspberry Pi; ideal un mini-PC sau un server de acasă. Python 3.11+ (îl instalează scriptul de Linux) sau Docker. E foarte ușor: ajunge un Raspberry Pi 3. |
| **Acoperire** | Radioul botului trebuie să ajungă la dispozitivele grupului, direct sau prin repetoare. |
| **Dispozitivele grupului** | Orice dispozitiv MeshCore. Pentru poziție GPS, dispozitivul are nevoie de GPS (al lui sau al telefonului) și trebuie să **permită locația pentru contactul botului**. |

> Conexiunea companion a radioului servește un singur program odată. Nu conecta aplicația MeshCore de pe telefon la radioul botului cât rulează MeshBot; telefonul tău folosește radioul lui.

## Instalare

Alege una dintre variantele de mai jos. După instalare, deschide adresa în browser și urmează ghidul de la [prima pornire](#prima-pornire).

### Windows

1. Instalează **Python 3.11 sau mai nou** de pe [python.org](https://www.python.org/downloads/). În instalare bifează **„Add python.exe to PATH”**.
2. Descarcă proiectul (butonul verde **Code** → **Download ZIP**, sau `git clone`) și dezarhivează-l, de exemplu în `C:\MeshBot`.
3. Conectează radioul prin USB.
4. Dă dublu-clic pe **`scripts\start-windows.bat`**. La prima pornire se pregătește Python (un minut-două), apoi se deschide browserul la `http://127.0.0.1:8080`.

Ca să oprești MeshBot, închide fereastra neagră. Datele stau în folderul `data` al proiectului.

Implicit, pagina se deschide doar pe PC-ul ăsta. Ca s-o deschizi de pe telefon în rețeaua de acasă, copiază `config.example.json` în `config.json`,
pune `"web_host": "0.0.0.0"`, repornește, apoi deschide `http://<IP-ul PC-ului>:8080` (permite Python în firewall-ul Windows când te întreabă).

### Linux / Raspberry Pi (serviciu)

Pe Debian, Ubuntu sau Raspberry Pi OS:

```
git clone https://github.com/Valkornex/meshbot.git
cd meshbot
sudo sh scripts/install-linux.sh
```

Scriptul:
- instalează Python;
- creează utilizatorul de sistem `meshbot`, cu acces la porturile seriale (`dialout`);
- copiază aplicația în `/opt/meshbot` și ține datele în `/var/lib/meshbot`;
- face un **serviciu systemd**, care pornește la boot și repornește după erori.

La final afișează adresa de deschis, de exemplu `http://192.168.1.20:8080`.
Comenzi utile: `systemctl status meshbot`, `sudo systemctl restart meshbot`, `journalctl -u meshbot -f` (jurnal live).
Pentru alt port: `sudo MESHBOT_PORT=8090 sh scripts/install-linux.sh`.

### Docker

```
git clone https://github.com/Valkornex/meshbot.git
cd meshbot
mkdir -p data
docker compose up -d
```

Apoi deschide `http://<calculatorul>:8080`. Datele stau în `./data`.

- **Radio pe WiFi:** merge așa cum e, pe orice sistem cu Docker.
- **Radio pe USB (doar Linux):** află portul cu `ls /dev/ttyUSB* /dev/ttyACM*`, decomentează secțiunea `devices` din `docker-compose.yml`,
  apoi rulează din nou `docker compose up -d`. Docker Desktop pe Windows și macOS nu poate da porturile seriale USB unui container.
- Containerul rulează cu utilizatorul 1000. Dacă aplicația nu își poate scrie baza de date, rulează `sudo chown -R 1000:1000 data`.

### Din sursă

Pe orice sistem cu Python 3.11+:

```
git clone https://github.com/Valkornex/meshbot.git
cd meshbot
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt        # Windows: .venv\Scripts\pip ...
.venv/bin/python -m meshbot                      # Windows: .venv\Scripts\python -m meshbot
```

## Prima pornire

Deschide pagina. Un ghid în 4 pași configurează totul:

1. **Limba și parola.** Alege română sau engleză (dreapta sus), apoi o parolă. Toată aplicația stă în spatele ei, pentru că pozițiile sunt date personale.
2. **Radioul.** USB (alegi portul) sau WiFi (adresa IP și portul, de obicei `5000`). **Testează** se conectează o clipă și îți arată numele radioului. Nu se transmite nimic. Poți sări peste pas și adăuga radioul mai târziu.
3. **Acasă.** Atinge harta acolo unde stă radioul sau folosește locația ta. Membrii auziți direct de radio, fără repetoare, apar aici.
4. **Gata.** Se creează botul **Localizator** pe radioul tău.

Apoi:
- **Adaugă botul pe telefoanele** grupului (vezi [Telefoane](#telefoane-cum-adaugi-botul)).
- **Adaugă membrii pe hartă:** pe hartă, **Adaugă membru** → alegi dispozitivul din contactele radioului → nume și culoare.

## Folosire zilnică

### Harta
- Lista din stânga arată fiecare membru: de unde vine poziția (GPS, advert, direct, prin repetor), precizia și cât de veche e. Vechimea pe fond verde-lime înseamnă proaspătă (sub 30 de minute).
- Clic pe un membru pentru detalii și traseu (6 h, 24 h, 7 zile). **Scoate** îl ia de pe hartă; istoricul rămâne în baza de date.
- **Caută-i acum** cere imediat poziția tuturor membrilor. Consumă airtime, așa că merge cel mult o dată la 20 de secunde.
- Bara de sus schimbă harta de bază (Simplu, Străzi, Satelit, Teren, Întunecat). **Jurnalul** arată live ce fac boții.

### Telefoane: cum adaugi botul
În pagina **Boți**, deschide radioul. Când e conectat:
1. Apasă **Anunță-te acum**. Radioul se anunță în rețea.
2. Pe telefon, în aplicația MeshCore, radioul apare la **Contacte** în câteva minute. Verifică dacă primele caractere ale cheii publice sunt aceleași ca pe pagină.
3. Deschide contactul și **permite-i locația prin telemetrie**: Settings → Telemetry → Location, doar pentru contactele alese.
4. Trimite-i un DM: `!ping`. Dacă telefonul e membru pe hartă (sau admin), botul răspunde.

### Cine poate comanda boții
- **Membrii hărții** și **adminii** (Boți → Acces → Admini) sunt de încredere: boții le răspund.
- Străinii nu primesc răspuns, decât dacă setezi un Asistent să răspundă „Oricui”.

## Boții

> 📷 **[Ghid vizual al paginii Boți](docs/bots.md)** (în engleză): fiecare editor, cu capturi de ecran.

Toți boții se creează și se editează în pagina **Boți**. Fiecare bot are o **previzualizare** a ce ar trimite, cu datele de acum; din previzualizare nu pleacă nimic pe radio.
Mai mulți boți pot împărți un radio; la un DM răspunde primul bot care știe comanda. Un expeditor de încredere care scrie o comandă necunoscută primește lista de comenzi.

| Bot | Ce face | Setări principale |
|---|---|---|
| **Localizator** | Cere poziția membrilor și o pune pe hartă. Răspunde la `!ping`, `!unde`, `!acum`. | Cât de des (de la 10 min), pauza între membri, GPS prin telemetrie da/nu, acasă, ce comenzi, pe ce canale ascultă. |
| **Asistent** | Comenzile tale: când primește o comandă, de exemplu `!info`, răspunde cu textul tău, care poate conține variabile. | Cui răspunde (grup / oricui), pauză per expeditor, până la 20 de comenzi a câte 140 de caractere, canale. |
| **Santinelă** | Te anunță când un membru **intră sau iese dintr-o zonă**, ori **nu mai e auzit** de ceva vreme. | Ce membri, tăcere după N minute (de la 15), zona pe hartă cu rază, intrare / ieșire / amândouă, mesajele, unde trimite (canal și/sau DM-uri). |
| **Mesaj programat** | Trimite un mesaj la o oră fixă, în zilele alese. | Ora, zilele, textul, unde trimite. |
| **Releu Telegram / Signal** | Copiază ce alegi din rețeaua mesh într-un chat Telegram sau Signal. Într-un singur sens: nimic din chat nu pleacă pe radio. | Telegram sau Signal, ce radio ascultă, ce trimite: DM-uri, canale, poziții GPS noi, mesajele boților aleși. Vezi [Telegram și Signal](#telegram-și-signal). |

## Canale

Canalele MeshCore sunt chaturi de grup. Un canal e un nume plus o cheie de 16 octeți:
- **privat**: cheie aleatoare, dată de mână grupului. Doar cine are cheia îl citește;
- **canale `#`** (deschise): cheia se calculează din nume, deci oricine știe numele poate intra;
- **Public**: canalul cunoscut, pe care îl are toată lumea.

În pagina **Boți**, pagina radioului arată canalele **citite direct din radio**. Aplicația nu păstrează nicio listă și nicio cheie.
De acolo poți:
- adăuga un **canal privat nou**: se generează o cheie și ți se arată, ca s-o dai grupului;
- intra într-un **canal privat existent**: scrii numele și lipești cheia (32 de caractere hexazecimale);
- adăuga un **canal `#`**;
- vedea cheia unui canal privat sau șterge un canal de pe radio.

**Boții pe canale.** În editorul Localizatorului și al Asistentului bifezi canalele pe care ascultă. Pe canal, botul răspunde doar la mesajele care încep cu `!`
(de exemplu `!ping`, `!unde`), cel mult o dată la 30 de secunde pe canal, iar răspunsul îl văd toți din canal.
- **Localizatorul** răspunde doar pe canale **private**, ca pozițiile să nu ajungă niciodată pe canale deschise.
- **Asistentul** setat „Doar grupului” răspunde doar pe canale private; pe canalele deschise `{unde}` nu arată niciodată pozițiile.
- Pe un canal deschis oricine poate scrie sub orice nume, așa că expeditorul unui mesaj de pe canal nu e niciodată considerat de încredere.

## Telegram și Signal

Botul **Releu Telegram / Signal** copiază ce se întâmplă în rețeaua mesh într-un chat, ca să vezi pe telefon chiar și departe de radio.
Merge **într-un singur sens**: trimite în chat, iar nimic din ce scrii în chat nu ajunge pe radio.

**Ce poate trimite** (alegi fiecare în editor):
- **DM-urile** primite de radio, inclusiv comenzile: `DM de la Ana: !ping`;
- **mesajele de pe canalele** bifate: `[Grup] Ana: salut tuturor`;
- **pozițiile GPS noi** ale membrilor, cu un link spre hartă;
- **ce trimit boții aleși**: răspunsuri, alertele Santinelei, mesaje programate, după ce au plecat pe radio: `[Localizator] → Ana: pong · direct`;
- **locația celui care scrie** (pornită implicit): sub un DM sau sub răspunsul unui bot, ultima poziție cunoscută a persoanei (GPS, advert sau
  estimată după repetor, și cât de veche e), cu un link OpenStreetMap care deschide exact locul acela.

**Ce radio.** Alegi un radio ca să-i primești DM-urile și canalele, sau *Toate radiourile* pentru DM-urile și pozițiile GPS de pe toate (canalele nu se mai pot
alege atunci, fiindcă fiecare radio le are pe ale lui). Releul în sine nu are nevoie de radio.

Cel mult 60 de mesaje pe oră în chat, per releu; peste atât restul se sare, iar jurnalul spune asta. **Trimite un mesaj de test** verifică setările înainte să le salvezi.

### Telegram

1. În Telegram, deschide **@BotFather**, trimite `/newbot`, alege un nume și un username. Îți răspunde cu un **token** de forma `123456789:AA…`. Păstrează-l secret.
2. Trimite-i noului bot un mesaj (orice text). Pentru un grup: adaugă botul în grup și scrie ceva acolo.
3. În MeshBot, creează un **Releu Telegram / Signal**, alege *Telegram*, lipește tokenul, apasă **Găsește chat ID** și alege chat-ul. Apasă **Trimite un mesaj de test**.

Botul **nu răspunde** la ce îi scrii: releul doar trimite. Mesajele tale sunt cele din care MeshBot află chat ID-ul.
Dacă **Găsește chat ID** nu arată nimic, scrie-i din nou botului (Telegram păstrează mesajele noi cam 24 de ore); într-un grup, trimite `/start@numelebotului`.
Ca să afli ID-ul de mână, deschide `https://api.telegram.org/bot<TOKEN>/getUpdates` și caută `"chat":{"id":…}` (ID-urile de grup încep cu `-`).

Mesajele boților Telegram **nu sunt criptate cap-la-cap**: serverele Telegram le pot citi.

### Signal

Signal nu are boți oficiali. MeshBot trimite prin [signal-cli-rest-api](https://github.com/bbernhard/signal-cli-rest-api), pe care îl rulezi tu, cu un număr
de telefon înregistrat în el (ideal un al doilea număr; merge și legat ca dispozitiv secundar al contului tău).

```
docker run -d --name signal-api --restart unless-stopped -p 8081:8080 \
  -v $HOME/signal-cli:/home/.local/share/signal-cli -e MODE=normal bbernhard/signal-cli-rest-api
```

Înregistrează sau leagă numărul cum scrie în documentația lui, apoi în MeshBot alege *Signal* și completează:
- **adresa**, de exemplu `http://localhost:8081` (sau adresa calculatorului pe care rulează);
- **numărul care trimite**, cu prefixul țării: `+40700000000`;
- **destinatarii**: numere cu prefixul țării sau ID-uri de grup (`group.…`), separate prin virgulă.

Ține signal-cli-rest-api în rețeaua ta: nu are parolă.

## Comenzi și variabile

**Comenzile încep cu `!`**, prin DM sau pe un canal pe care botul ascultă. Prin DM, botul le înțelege și fără `!`;
pe canal, `!` e obligatoriu. Merg în ambele limbi.

**Comenzile Localizatorului:**

| Comandă | Răspuns |
|---|---|
| `!ping` (`!p`) | `pong` cu ruta (direct, câte hop-uri) și semnalul (SNR) |
| `!unde` / `!where` | fiecare membru: unde e și acum câte minute |
| `!acum` / `!now` | pornește imediat o rundă de cereri de poziție |

**Variabile** pentru textele Asistentului, Santinelei și Mesajului programat. Numele în română și în engleză înseamnă același lucru:

| Variabilă | Ce pune |
|---|---|
| `{ora}` `{time}` | ora curentă, `14:05` |
| `{data}` `{date}` | data de azi, `05.12` |
| `{membri}` `{members}` | câți membri are harta |
| `{pe_harta}` `{on_map}` | câți membri au poziție |
| `{unde}` `{where}` | rezumat scurt cu unde e fiecare membru (ascuns pentru străini și pe canale deschise) |
| `{bot}` | numele botului |
| `{nume}` `{name}` | cine a trimis comanda (Asistent) |
| `{snr}` | semnalul mesajului primit (Asistent) |
| `{membru}` `{member}` · `{zona}` `{zone}` · `{minute}` `{minutes}` | membrul, numele zonei, minutele de tăcere (Santinelă) |

## Confidențialitate și siguranță

- **Pozițiile rămân la tine.** Se cer și se trimit prin mesaje directe criptate și se păstrează într-o bază de date SQLite locală. Nimic nu pleacă pe internet, decât dacă pornești un [releu Telegram / Signal](#telegram-și-signal): atunci pleacă doar ce ai ales pentru el, în acel chat.
- **Tokenurile releului.** Tokenul Telegram și setările Signal stau în baza de date locală, ca restul; oricine poate deschide pagina Boți le poate vedea.
- **Parola.** Orice pagină și orice apel API o cer. Se păstrează doar un hash cu sare (PBKDF2); sesiunea ține 30 de zile.
- **Ce pleacă pe radio:** cererile de poziție către membri, răspunsurile și alertele boților, advertul când apeși butonul și mesajele pe canale. Altceva nimic.
- **Nu expune MeshBot pe internet.** Pentru acces din afară folosește o rețea privată, de exemplu [Tailscale](https://tailscale.com) sau WireGuard.
- **Radio pe WiFi:** conexiunea companion TCP **nu are parolă**. Ține radioul în rețeaua de acasă, niciodată într-una publică.
- **Cheile canalelor** stau în radio; aplicația îți arată una doar când o ceri.

## Fii cuminte cu rețeaua

Airtime-ul e comun: fiecare cerere și fiecare mesaj ocupă frecvența pentru toți din jur. MeshBot are limite pe care nu le poți opri:
- membrii sunt căutați cel mult **o dată la 10 minute**, cu pauză între ei;
- fiecare bot trimite cel mult **20 de mesaje pe oră**;
- pe un canal, botul răspunde cel mult **o dată la 30 de secunde**, și doar la `!comenzi`;
- străinii nu primesc răspuns, implicit;
- te avertizează când alegi un canal public sau deschis.

Nu pune boți pe canalele publice fără acordul comunității.

## Configurare

Radiourile, boții, acasă, adminii și limba se setează **în aplicație**. Doar serverul web se setează din afară:

| Variabilă de mediu | Cheie în `config.json` | Implicit | Ce face |
|---|---|---|---|
| `MESHBOT_HOST` | `web_host` | `127.0.0.1` (Docker și serviciul Linux: `0.0.0.0`) | adresa pe care ascultă pagina; `0.0.0.0` = toată rețeaua de acasă |
| `MESHBOT_PORT` | `web_port` | `8080` | portul paginii |
| `MESHBOT_DATA` | | `data/` în proiect | folderul bazei de date |
| `MESHBOT_CONFIG` | | `config.json` în proiect | calea fișierului opțional de configurare |

`config.json` e opțional: copiază `config.example.json` și schimbă ce îți trebuie.

## Actualizare, backup, dezinstalare

**Actualizare**
- Windows / din sursă: înlocuiește fișierele cu versiunea nouă (sau `git pull`), apoi pornește din nou.
- Serviciul Linux: `cd meshbot && git pull && sudo sh scripts/install-linux.sh` (datele rămân).
- Docker: `git pull && docker compose up -d --build`.

**Backup:** totul e într-un singur fișier, `meshbot.db`, în folderul de date (`data/`, `/var/lib/meshbot` sau `./data`). Oprește MeshBot și copiază-l.
**Ai uitat parola?** Oprește MeshBot, fă backup la `meshbot.db`, apoi șterge rândul `password` din tabelul `kv` (de exemplu cu `sqlite3 meshbot.db "DELETE FROM kv WHERE key='password'"`), pornește din nou și alege una nouă.

**Dezinstalare (serviciul Linux)**
```
sudo systemctl disable --now meshbot
sudo rm /etc/systemd/system/meshbot.service && sudo systemctl daemon-reload
sudo rm -r /opt/meshbot            # aplicația
sudo rm -r /var/lib/meshbot        # datele, doar dacă nu mai ai nevoie de ele
sudo userdel meshbot
```

## Probleme frecvente

| Problemă | Ce verifici |
|---|---|
| **„Portul e folosit de alt program”** | Închide alte programe care folosesc radioul: aplicația web MeshCore sau flasher-ul, monitoare seriale, alt MeshBot. Pe Linux, utilizatorul trebuie să fie în `dialout` (scriptul face asta). |
| **„Portul nu există”** | E radioul conectat? Încearcă alt cablu USB, unele sunt doar de încărcare. Apasă butonul de reîmprospătare de lângă lista de porturi. |
| **Radioul nu răspunde** | Trebuie să aibă firmware **companion** (USB sau WiFi), nu repeater sau room server. Cardputer: pornește-l în *companion*. |
| **Radioul WiFi nu e găsit** | Verifică IP-ul în router (dă-i unul fix), că PC-ul e în aceeași rețea și portul (de obicei 5000). |
| **Un membru nu primește niciodată poziție GPS** | Pe dispozitivul lui: are fix GPS, și e permisă locația pentru contactul botului (Settings → Telemetry → Location)? E membru pe hartă? Jurnalul spune „a răspuns, dar nu trimite locația” sau „nu a răspuns”. |
| **Un membru are un cerc mare punctat** | Poziția e estimată după repetorul prin care e auzit, nu din GPS. |
| **Botul nu răspunde pe canal** | Mesajul trebuie să înceapă cu `!`, de exemplu `!ping`; botul trebuie să asculte pe canalul ăla; Localizatorul răspunde doar pe canale private; cel mult un răspuns la 30 de secunde. |
| **Te-a delogat după ce ai testat altă copie** | Browserul ține login-ul pe adresă, nu pe port: două MeshBot pe aceeași adresă îl împart. Intră din nou. |
| **Nu deschizi pagina de pe telefon** | Pune `web_host` pe `0.0.0.0` (vezi [Configurare](#configurare)) și permite portul în firewall. |
| **Releu: „HTTP 401: Unauthorized”** | Tokenul Telegram e greșit sau e al altui bot. În @BotFather: `/mybots` → botul tău → **API Token**. |
| **Releu: mesajul de test nu ajunge** | Telegram: chat ID-ul trebuie să fie cel ales cu **Găsește chat ID**. Signal: rulează signal-cli-rest-api, e numărul înregistrat, se ajunge la adresă din MeshBot? Jurnalul arată motivul. |

## Pentru dezvoltatori

```
meshbot/
  web.py       aplicația FastAPI: pagini, API REST, WebSocket pentru live, login
  manager.py   un RadioLink pentru fiecare radio cu boți; repornește doar ce s-a schimbat
  link.py      conexiunea companion: contacte, DM-uri, canale, adverturi
  bots.py      tipurile de boți, setările și limitele lor
  relay.py     releul Telegram / Signal: ce trimite mai departe și cum
  db.py        SQLite: noduri, membri, poziții, radiouri, boți, jurnal, setări
  auth.py      hash-ul parolei și cookie-ul de sesiune
  i18n.py      limba instalării (ro / en)
  static/      index.html (harta), bot.html (boți și radiouri), setup.html (ghidul)
scripts/       instalarea ca serviciu pe Linux, pornirea pe Windows
tools/probe.py verificare rapidă că un radio companion pe USB răspunde
```

Construit pe [`meshcore`](https://pypi.org/project/meshcore/) (Python), FastAPI, SQLite și Leaflet. Contribuțiile sunt binevenite.

## Licență

MIT, vezi [LICENSE](LICENSE).
