<p align="center"><img src="meshbot/static/brand/logo-480.png" alt="MeshBot" width="220"></p>

# MeshBot

O hartă privată, live, pentru dispozitivele tale MeshCore, plus boți care rulează pe radioul tău.
Botul stă lângă un radio MeshCore în modul **companion** (pe USB sau WiFi), află unde sunt dispozitivele
grupului tău și le arată pe o hartă pe care o vezi doar tu, cu parolă.

Totul rulează la tine acasă: pozițiile nu pleacă pe internet și nu apar în rețeaua publică.

## Ce îți trebuie

- **Un radio MeshCore cu firmware companion**, dedicat botului:
  - **pe USB:** de exemplu Heltec V3/V4, LilyGO T3-S3, RAK4631 sau Cardputer;
  - **pe WiFi:** o placă ESP32 cu firmware „companion WiFi”.
- **Un calculator pornit mereu**, pe care stă botul: Raspberry Pi, un mini-PC, un server sau PC-ul tău. Radioul trebuie să ajungă la un repetor din zonă.
- **Pe dispozitivele urmărite, locația permisă pentru contactul botului:** în aplicația MeshCore, Settings → Telemetry → Location.

## Instalare

### Raspberry Pi / Linux (Debian, Ubuntu, Raspberry Pi OS)
```
git clone <adresa proiectului> meshbot && cd meshbot
sudo sh scripts/install-linux.sh
```
Scriptul instalează MeshBot ca serviciu, care pornește singur după restart. Datele stau în `/var/lib/meshbot`.
Jurnalul se vede cu `journalctl -u meshbot -f`.

### Docker
```
docker compose up -d
```
Pentru un radio pe USB, decomentează secțiunea `devices` din `docker-compose.yml`. Merge pe Linux; Docker Desktop pe Windows nu poate da acces la porturile COM.
Un radio pe WiFi merge oriunde. Datele stau în `./data`.

### Windows
Instalează Python 3.11 sau mai nou de pe python.org și bifează „Add python.exe to PATH”. Apoi dă dublu-clic pe `scripts\start-windows.bat`.

## Prima pornire

Deschide `http://<calculatorul>:8080`. Un ghid în 4 pași te duce prin configurare:
1. **Parola.** Toată aplicația stă în spatele ei, pentru că pozițiile oamenilor sunt date personale.
2. **Radioul.** USB sau WiFi; butonul „Testează” verifică dacă răspunde.
3. **Acasă.** Unde apar membrii auziți direct de radio.
4. **Gata.** Se creează botul **Localizator**.

Apoi adaugi membrii pe hartă din contactele radioului.

## Cum află pozițiile

1. **GPS prin telemetrie.** Botul cere, prin mesaj direct criptat, poziția fiecărui membru. Răspunde doar dispozitivul care a permis locația pentru contactul botului.
2. **Din advert.** Repetoarele și dispozitivele care își anunță poziția.
3. **Aproximativ, după repetor.** Pentru dispozitive fără GPS se folosește repetorul prin care sunt auzite. Pe hartă apar cu un cerc mare punctat.
4. **Acasă.** Dispozitivele auzite direct, fără repetoare, sunt lângă bot.

## Boți și radiouri (pagina „Boți”)

- **Radiouri**: fiecare radio, pe USB sau WiFi (IP + port 5000). Un radio se conectează doar când are cel puțin un bot pornit.
- **Boți**: patru tipuri. Mai mulți pot rula pe același radio; la un DM răspunde botul care știe comanda.
  - **Localizator**: cere pozițiile și le pune pe hartă. Comenzi prin DM: `ping`, `unde`, `acum`.
  - **Asistent**: comenzile tale, cuvânt → răspuns, cu `{nume}`, `{ora}`, `{membri}`, `{unde}`…
  - **Santinelă**: anunță intrarea sau ieșirea dintr-o zonă, ori un membru care nu mai e auzit.
  - **Mesaj programat**: un mesaj la oră fixă, pe canalul tău privat sau prin DM.
- **Admini**: alte dispozitive care pot comanda boții, pe lângă membrii hărții.

## Fii cuminte cu rețeaua

Airtime-ul e comun: fiecare cerere și fiecare mesaj ocupă frecvența pentru toți. De aceea MeshBot impune câteva limite:
- caută membrii cel mult o dată la 10 minute;
- fiecare bot trimite cel mult 20 de mesaje pe oră;
- avertizează când alegi un canal public.

Nu pune boți pe canalele publice fără acordul comunității.

## Siguranță

- **Parola:** aplicația cere parolă pentru tot. Doar un hash al ei se păstrează în baza de date.
- **Acces de afară:** nu expune aplicația direct pe internet. Pentru acces din afară folosește o rețea privată, de exemplu Tailscale sau WireGuard.
- **Radioul WiFi:** conexiunea companion nu are parolă. Ține radioul doar în rețeaua de acasă.

## Setări avansate

Variabile de mediu: `MESHBOT_HOST` (implicit `127.0.0.1`, iar în Docker `0.0.0.0`), `MESHBOT_PORT` (implicit 8080) și `MESHBOT_DATA` (folderul bazei de date).

## Licență

MIT, vezi [LICENSE](LICENSE).
