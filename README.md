<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-light.png">
    <img src="meshbot/static/brand/logo-480.png" alt="MeshBot" width="220">
  </picture>
</p>

# MeshBot

[Română](README.ro.md) · **English**

A private, live map of your MeshCore devices, plus bots that run on your own radio.
The bot sits next to a MeshCore radio in **companion** mode (over USB or WiFi), finds out where your group's
devices are and shows them on a map that only you can see, behind a password.

Everything runs at home: positions don't go to the internet and don't show up on the public mesh.

## What you need

- **A MeshCore radio with companion firmware**, dedicated to the bot:
  - **over USB:** for example Heltec V3/V4, LilyGO T3-S3, RAK4631 or Cardputer;
  - **over WiFi:** an ESP32 board with "companion WiFi" firmware.
- **A computer that is always on** to run the bot: a Raspberry Pi, a mini PC, a server or your own PC. The radio has to reach a repeater in your area.
- **On the tracked devices, location allowed for the bot's contact:** in the MeshCore app, Settings → Telemetry → Location.

## Install

### Raspberry Pi / Linux (Debian, Ubuntu, Raspberry Pi OS)
```
git clone <project address> meshbot && cd meshbot
sudo sh scripts/install-linux.sh
```
The script installs MeshBot as a service that starts on its own after a reboot. Data lives in `/var/lib/meshbot`.
Follow the log with `journalctl -u meshbot -f`.

### Docker
```
docker compose up -d
```
For a USB radio, uncomment the `devices` section in `docker-compose.yml`. This works on Linux; Docker Desktop on Windows can't pass COM ports through.
A WiFi radio works anywhere. Data lives in `./data`.

### Windows
Install Python 3.11 or newer from python.org and tick "Add python.exe to PATH". Then double-click `scripts\start-windows.bat`.

## First run

Open `http://<the computer>:8080`. A 4-step guide walks you through setup:
1. **Password.** The whole app sits behind it, because people's positions are personal data.
2. **Radio.** USB or WiFi; the "Test" button checks that it answers.
3. **Home.** Where members heard directly by the radio show up.
4. **Done.** The **Locator** bot is created.

Pick the language (English or Romanian) on the first screen; change it any time on the Bots page → Access → Language.
It applies to the pages, the log and the replies the bots send on the mesh.

Then add members to the map from the radio's contacts.

## How positions are found

1. **GPS by telemetry.** The bot asks each member for its position with an encrypted direct message. Only devices that allowed location for the bot's contact answer.
2. **From the advert.** Repeaters and devices that announce their position.
3. **Approximate, by repeater.** For devices without GPS, the repeater they are heard through is used. On the map they get a large dotted circle.
4. **Home.** Devices heard directly, without repeaters, are near the bot.

## Bots and radios (the "Bots" page)

- **Radios**: each radio, over USB or WiFi (IP + port 5000). A radio connects only when it has at least one bot switched on.
- **Bots**: four kinds. Several can run on the same radio; a DM is answered by the bot that knows the command.
  - **Locator**: asks for positions and puts them on the map. DM commands: `ping`, `where`, `now` (also `unde`, `acum`).
  - **Assistant**: your own commands, word → reply, with `{name}`, `{time}`, `{members}`, `{where}`…
  - **Sentinel**: tells you when someone enters or leaves an area, or a member goes quiet.
  - **Scheduled message**: a message at a set time, on your private channel or by DM.
- **Admins**: other devices that can command the bots, besides the map members.

## Channels and phones

- **Channels come from the radio.** The radio's page reads them straight from the connected radio; the app keeps no list and no keys.
  From there you add a new private channel (a key is generated for you to give the group), join an existing one (paste its key) or add a `#` channel.
- **Bots on channels.** The Locator and the Assistant can listen on the channels you pick. On a channel they answer only commands starting with `!`
  (`!ping`, `!where`), at most once every 30 seconds. The Locator answers on private channels only.
- **The bot on a phone.** The "Advertise now" button sends the radio's advert; the page shows the steps: the contact shows up in the MeshCore app,
  you allow it location by telemetry and send it `ping`.

## Be kind to the mesh

Airtime is shared: every request and every message takes up the frequency for everyone. That's why MeshBot sets a few limits:
- it looks for members at most once every 10 minutes;
- each bot sends at most 20 messages an hour;
- it warns you when you pick a public channel.

Don't put bots on public channels without the community's agreement.

## Safety

- **Password:** the app asks for a password for everything. Only a hash of it is kept in the database.
- **Access from outside:** don't expose the app directly to the internet. For remote access use a private network, such as Tailscale or WireGuard.
- **WiFi radio:** the companion connection has no password. Keep the radio on your home network only.

## Advanced settings

Environment variables: `MESHBOT_HOST` (default `127.0.0.1`, in Docker `0.0.0.0`), `MESHBOT_PORT` (default 8080) and `MESHBOT_DATA` (the database folder).

## License

MIT, see [LICENSE](LICENSE).
