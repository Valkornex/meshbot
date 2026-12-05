<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-light.png">
    <img src="meshbot/static/brand/logo-480.png" alt="MeshBot" width="220">
  </picture>
</p>

# MeshBot

[Română](README.ro.md) · **English**

**A private live map and helper bots for your MeshCore group, running on your own radio and your own computer.**

MeshBot connects to a MeshCore radio in *companion* mode, over USB or WiFi. It asks your group's devices
where they are and shows them on a map that only you can open. On the same radio it runs small bots that
answer commands, warn you when someone leaves an area or goes quiet, and send scheduled messages.
No cloud and no account: positions stay on your computer.

---

## Contents

- [What it is for](#what-it-is-for)
- [How it works](#how-it-works)
- [What it can do](#what-it-can-do)
- [What you need](#what-you-need)
- [Installation](#installation): [Windows](#windows) · [Linux / Raspberry Pi](#linux--raspberry-pi-service) · [Docker](#docker) · [From source](#from-source)
- [First run](#first-run)
- [Everyday use](#everyday-use)
- [Bots](#bots)
- [Channels](#channels)
- [Telegram and Signal](#telegram-and-signal)
- [Commands and placeholders](#commands-and-placeholders)
- [Privacy and safety](#privacy-and-safety)
- [Be kind to the mesh](#be-kind-to-the-mesh)
- [Configuration](#configuration)
- [Update, backup, uninstall](#update-backup-uninstall)
- [Troubleshooting](#troubleshooting)
- [For developers](#for-developers)
- [License](#license)

---

## What it is for

[MeshCore](https://meshcore.co.uk) is an off-grid LoRa mesh network: small radios that relay messages for each other,
without phone networks or internet. MeshBot is useful when a group uses MeshCore and wants to know where everyone is:

- **family or friends** in the mountains, on a trip, at a festival, where the phone network is weak or missing;
- **clubs and teams**: hikers, cyclists, radio amateurs, volunteers, search and rescue drills, event staff;
- **a home base** that keeps an eye on the group and answers questions over the mesh ("where is everyone?").

It is built for **one group, one install**: each person or group runs their own MeshBot with their own radio.
Nothing is shared with other users of the app.

## How it works

```
 group devices                 the mesh                  your home
┌──────────────┐          ┌───────────────┐       ┌─────────────────────────────┐
│ phone + radio│  ◄─────► │   repeaters   │ ◄───► │ companion radio (USB / WiFi)│
│ handheld GPS │   LoRa   │  (community)  │       │            │                │
└──────────────┘          └───────────────┘       │   MeshBot (this app)        │
                                                  │   map · bots · database     │
                                                  └────────────┬────────────────┘
                                                               │ browser, password
                                                       PC · phone · tablet
```

1. MeshBot talks to **its own radio** (companion firmware) over USB or WiFi.
2. Every few minutes the **Locator** bot asks each member of the map for its position, using an encrypted direct message (telemetry).
3. Devices that allowed location for the bot's contact answer with their GPS position. For the others, MeshBot estimates the position
   from their advert or from the repeater they are heard through.
4. Positions are saved in a local database and appear live on the map, with a 24-hour trail.
5. The other bots use the same radio to answer commands and send alerts.

## What it can do

- **Live private map** of your group: GPS position, accuracy circle, age of the fix, trail for 6 h / 24 h / 7 days, nearby repeaters, 5 base maps.
- **Five kinds of bots**, several on the same radio: Locator, Assistant (your own commands), Sentinel (area and silence alerts), Scheduled message, and a Telegram / Signal relay that copies what you pick to a chat on your phone.
- **Several radios**: each bot runs on the radio you choose, USB or WiFi.
- **Channels**: lists the radio's channels, adds private or `#` channels, lets bots answer `!commands` on a channel.
- **Phone guide**: an "Advertise now" button and the steps for adding the bot on a phone.
- **Setup guide**, password protection, English and Romanian.
- **Limits** that protect the mesh airtime (see [Be kind to the mesh](#be-kind-to-the-mesh)).

## What you need

| | |
|---|---|
| **A radio for the bot** | A MeshCore board with **companion** firmware, used only by MeshBot. Over USB: Heltec V3/V4, LilyGO T3-S3, RAK4631, Seeed XIAO, M5Stack Cardputer and others. Over WiFi: an ESP32 board with **companion WiFi** firmware. Flash it with the [MeshCore web flasher](https://flasher.meshcore.co.uk). |
| **A computer that stays on** | Windows, Linux or a Raspberry Pi; a mini PC or home server is ideal. Python 3.11+ (installed by the Linux script) or Docker. Very light: a Raspberry Pi 3 is enough. |
| **Mesh coverage** | The bot's radio must reach the group's devices directly or through repeaters. |
| **The group's devices** | Any MeshCore device. For a GPS position, the device needs GPS (or the phone's) and must **allow location for the bot's contact**. |

> The radio's companion connection serves one program at a time. Don't connect the MeshCore phone app to the bot's radio while MeshBot runs; your phone uses its own radio.

## Installation

Pick one of the ways below. After installing, open the address in a browser and follow the [first run](#first-run) guide.

### Windows

1. Install **Python 3.11 or newer** from [python.org](https://www.python.org/downloads/). In the installer, tick **"Add python.exe to PATH"**.
2. Download the project (green **Code** button → **Download ZIP**, or `git clone`) and unzip it, for example into `C:\MeshBot`.
3. Plug in the radio over USB.
4. Double-click **`scripts\start-windows.bat`**. The first start prepares Python (a minute or two), then the browser opens at `http://127.0.0.1:8080`.

To stop MeshBot, close the black window. Data is kept in the project's `data` folder.

By default the page opens only on this PC. To reach it from your phone on the home network, copy `config.example.json` to `config.json`,
set `"web_host": "0.0.0.0"`, restart, then open `http://<the PC's IP>:8080` (allow Python through the Windows firewall when asked).

### Linux / Raspberry Pi (service)

On Debian, Ubuntu or Raspberry Pi OS:

```
git clone https://github.com/Valkornex/meshbot.git
cd meshbot
sudo sh scripts/install-linux.sh
```

The script:
- installs Python;
- creates a `meshbot` system user with access to the serial ports (`dialout`);
- copies the app to `/opt/meshbot` and keeps data in `/var/lib/meshbot`;
- sets up a **systemd service** that starts on boot and restarts after errors.

At the end it prints the address to open, for example `http://192.168.1.20:8080`.
Useful commands: `systemctl status meshbot`, `sudo systemctl restart meshbot`, `journalctl -u meshbot -f` (live log).
To use another port, run it as `sudo MESHBOT_PORT=8090 sh scripts/install-linux.sh`.

### Docker

```
git clone https://github.com/Valkornex/meshbot.git
cd meshbot
mkdir -p data
docker compose up -d
```

Then open `http://<the computer>:8080`. Data is kept in `./data`.

- **WiFi radio:** works as it is, on any system with Docker.
- **USB radio (Linux only):** find the port with `ls /dev/ttyUSB* /dev/ttyACM*`, uncomment the `devices` section in `docker-compose.yml`,
  then run `docker compose up -d` again. Docker Desktop on Windows and macOS can't pass USB serial ports into a container.
- The container runs as user id 1000. If the app can't write its database, run `sudo chown -R 1000:1000 data`.

### From source

For any system with Python 3.11+:

```
git clone https://github.com/Valkornex/meshbot.git
cd meshbot
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt        # Windows: .venv\Scripts\pip ...
.venv/bin/python -m meshbot                      # Windows: .venv\Scripts\python -m meshbot
```

## First run

Open the page. A 4-step guide sets everything up:

1. **Language and password.** Pick English or Romanian (top right), then choose a password. The whole app sits behind it, because positions are personal data.
2. **Radio.** USB (pick the port) or WiFi (IP address and port, usually `5000`). **Test** connects for a moment and shows the radio's name. Nothing is transmitted. You can also skip this and add the radio later.
3. **Home.** Tap the map where the radio is, or use your location. Members heard directly by the radio, without repeaters, are drawn here.
4. **Done.** The **Locator** bot is created on your radio.

Next:
- **Add the bot on the phones** of your group (see [Phones](#phones-adding-the-bot)).
- **Add members to the map:** on the map, **Add member** → pick the device from the radio's contacts → name and colour.

## Everyday use

### The map
- The list on the left shows each member: where the position comes from (GPS, advert, direct, via repeater), its accuracy and how old it is. A lime age means fresh (under 30 minutes).
- Click a member for details and the trail (6 h, 24 h, 7 days). **Remove** takes them off the map; their history stays in the database.
- **Find them now** asks every member for a position right away. It uses airtime, so it's limited to once every 20 seconds.
- The top bar switches the base map (Plain, Streets, Satellite, Terrain, Dark). **Log** shows what the bots do, live.

### Phones: adding the bot
On the **Bots** page, open the radio. When it's connected:
1. Press **Advertise now**. The radio announces itself to the mesh.
2. On the phone, in the MeshCore app, the radio shows up under **Contacts** within a few minutes. Check that the first characters of its public key match the ones on the page.
3. Open the contact and **allow it location by telemetry**: Settings → Telemetry → Location, for chosen contacts only.
4. Send it a DM: `!ping`. If the phone is a map member (or an admin), the bot answers.

### Who may command the bots
- **Map members** and **admins** (Bots → Access → Admins) are trusted: the bots answer them.
- Strangers get no answer, unless you set an Assistant to answer "Anyone".

## Bots

> 📷 **[Visual guide to the Bots page](docs/bots.md)**: every editor, with screenshots.

All bots are created and edited on the **Bots** page. Every bot has a **preview** of what it would send, built with today's data; nothing goes on the air from the preview.
Several bots can share one radio; a DM is answered by the first bot that knows the command. A trusted sender who writes an unknown command gets the list of commands.

| Bot | What it does | Main settings |
|---|---|---|
| **Locator** | Asks members for their position and puts it on the map. Answers `!ping`, `!where`, `!now`. | How often (from 10 min), pause between members, GPS by telemetry on/off, home, which commands, channels it listens on. |
| **Assistant** | Your own commands: when it gets a command such as `!info`, it answers with your text, which can include placeholders. | Who it answers (group / anyone), pause per sender, up to 20 commands of 140 characters, channels. |
| **Sentinel** | Warns you when a member **enters or leaves an area**, or has **not been heard** for a while. | Which members, silence after N minutes (from 15), area on the map with radius, enter / exit / both, messages, where to send (channel and/or DMs). |
| **Scheduled message** | Sends a message at a set time, on chosen days. | Time, days, text, where to send. |
| **Telegram / Signal relay** | Copies what you pick from the mesh to a Telegram or Signal chat. One way only: nothing from the chat goes on the air. | Telegram or Signal, which radio it listens to, what it sends: DMs, channels, new GPS positions, messages of the bots you pick. See [Telegram and Signal](#telegram-and-signal). |

## Channels

MeshCore channels are group chats. A channel is a name plus a 16-byte key:
- **private**: random key, shared by hand with the group. Only those who have the key read it;
- **`#` channels** (open): the key comes from the name, so anyone who knows the name can join;
- **Public**: the well-known channel everyone has.

On the **Bots** page, the radio's page shows the channels **read straight from the radio**. The app keeps no list and no keys.
From there you can:
- add a **new private channel**: a key is generated and shown, for you to give to the group;
- join an **existing private channel**: type its name and paste its key (32 hex characters);
- add a **`#` channel**;
- show a private channel's key, or delete a channel from the radio.

**Bots on channels.** In the Locator and Assistant editors, tick the channels to listen on. On a channel, a bot answers only messages that start with `!`
(for example `!ping`, `!where`), at most once every 30 seconds per channel, and everyone in the channel sees the reply.
- The **Locator** answers only on **private** channels, so positions never reach open channels.
- The **Assistant** set to "Group only" answers only on private channels; on open channels `{where}` never shows positions.
- Anyone can write on an open channel under any name, so the sender of a channel message is never trusted.

## Telegram and Signal

The **Telegram / Signal relay** bot copies what happens on the mesh to a chat, so you see it on your phone even far from the radio.
It works **one way only**: it sends to the chat, and nothing written in the chat reaches the radio.

**What it can send** (you pick each one in the editor):
- **DMs** the radio receives, commands included: `DM from Ana: !ping`;
- **messages on the channels** you tick: `[Group] Ana: hi all`;
- **new GPS positions** of the members, with a map link;
- **what the bots you pick send**: replies, Sentinel alerts, scheduled messages, once they went on the air: `[Locator] → Ana: pong · direct`;
- **where the sender is** (on by default): under a DM or a bot's reply, the person's last known position (GPS, advert or estimated
  from a repeater, and how old it is) with an OpenStreetMap link that opens exactly that spot.

**Which radio.** Choose a radio to get its DMs and channels, or *All radios* for the DMs and GPS positions of every radio (channels then can't be picked,
since each radio has its own). The relay itself needs no radio.

At most 60 chat messages an hour per relay; past that, the rest is skipped and the log says so. **Send a test message** checks the settings before you save them.

### Telegram

1. In Telegram, open **@BotFather**, send `/newbot`, pick a name and a username. It replies with a **token** like `123456789:AA…`. Keep it secret.
2. Send your new bot a message (any text). For a group: add the bot to the group and write something there.
3. In MeshBot, create a **Telegram / Signal relay**, choose *Telegram*, paste the token, press **Find chat ID** and pick your chat. Press **Send a test message**.

The bot **doesn't answer** what you write to it: the relay only sends. Your messages are what lets MeshBot find the chat ID.
If **Find chat ID** shows nothing, write to the bot again (Telegram keeps new messages for about 24 hours); in a group, send `/start@yourbotname`.
To find the ID by hand, open `https://api.telegram.org/bot<TOKEN>/getUpdates` and look for `"chat":{"id":…}` (group IDs start with `-`).

Messages to and from Telegram bots are **not end-to-end encrypted**: Telegram's servers can read them.

### Signal

Signal has no official bots. MeshBot sends through [signal-cli-rest-api](https://github.com/bbernhard/signal-cli-rest-api), which you run yourself with a
phone number registered to it (a second number is best; linking it as a secondary device of your own account also works).

```
docker run -d --name signal-api --restart unless-stopped -p 8081:8080 \
  -v $HOME/signal-cli:/home/.local/share/signal-cli -e MODE=normal bbernhard/signal-cli-rest-api
```

Register or link the number as its documentation explains, then in MeshBot choose *Signal* and fill in:
- the **address**, for example `http://localhost:8081` (or the address of the computer that runs it);
- the **sending number**, with the country code: `+40700000000`;
- the **recipients**: numbers with the country code or group IDs (`group.…`), separated by commas.

Keep signal-cli-rest-api on your own network: it has no password.

## Commands and placeholders

**Commands start with `!`**, by DM or on a channel the bot listens on. By DM the bot also understands them without `!`
(handy for older habits); on a channel the `!` is required. Both languages work.

**Locator commands:**

| Command | Answer |
|---|---|
| `!ping` (`!p`) | `pong` with the route (direct, number of hops) and the signal (SNR) |
| `!where` / `!unde` | each member: where they are and how many minutes ago |
| `!now` / `!acum` | starts a round of position requests right away |

**Placeholders** for Assistant, Sentinel and Scheduled message texts. English and Romanian names mean the same thing:

| Placeholder | Meaning |
|---|---|
| `{time}` `{ora}` | current time, `14:05` |
| `{date}` `{data}` | today's date, `05.12` |
| `{members}` `{membri}` | number of map members |
| `{on_map}` `{pe_harta}` | members that have a position |
| `{where}` `{unde}` | short summary of where each member is (hidden for strangers and on open channels) |
| `{bot}` | the bot's name |
| `{name}` `{nume}` | who sent the command (Assistant) |
| `{snr}` | signal of the received message (Assistant) |
| `{member}` `{membru}` · `{zone}` `{zona}` · `{minutes}` `{minute}` | member, area name, minutes of silence (Sentinel) |

## Privacy and safety

- **Positions stay with you.** They are asked for and sent with encrypted direct messages and kept in a local SQLite database. Nothing goes to the internet, unless you set up a [Telegram / Signal relay](#telegram-and-signal): then only what you picked for it leaves, to that chat.
- **Relay tokens.** The Telegram token and the Signal settings are kept in the local database, like the rest; anyone who can open the Bots page can see them.
- **Password.** Every page and every API call needs it. Only a salted hash (PBKDF2) is stored; sessions last 30 days.
- **What goes on the air:** position requests to members, bot replies and alerts, adverts when you press the button, and channel messages. Nothing else.
- **Don't expose MeshBot to the internet.** For remote access use a private network such as [Tailscale](https://tailscale.com) or WireGuard.
- **WiFi radio:** the companion TCP connection has **no password**. Keep the radio on your home network, never on a public one.
- **Channel keys** stay in the radio; the app shows one only when you ask for it.

## Be kind to the mesh

Airtime is shared: every request and every message takes the frequency for everyone around. MeshBot sets limits that you can't switch off:
- members are looked up at most **once every 10 minutes**, with a pause between members;
- each bot sends at most **20 messages an hour**;
- on a channel a bot replies at most **once every 30 seconds**, and only to `!commands`;
- strangers get no answer by default;
- it warns you when you pick a public or open channel.

Don't put bots on public channels without your community's agreement.

## Configuration

Radios, bots, home, admins and language are set **in the app**. Only the web server is set outside it:

| Environment variable | `config.json` key | Default | Meaning |
|---|---|---|---|
| `MESHBOT_HOST` | `web_host` | `127.0.0.1` (Docker and Linux service: `0.0.0.0`) | address the page listens on; `0.0.0.0` = the whole home network |
| `MESHBOT_PORT` | `web_port` | `8080` | port of the page |
| `MESHBOT_DATA` | | `data/` in the project | folder of the database |
| `MESHBOT_CONFIG` | | `config.json` in the project | path of the optional config file |

`config.json` is optional: copy `config.example.json` and change what you need.

## Update, backup, uninstall

**Update**
- Windows / from source: replace the files with the new version (or `git pull`), then start again.
- Linux service: `cd meshbot && git pull && sudo sh scripts/install-linux.sh` (the data stays).
- Docker: `git pull && docker compose up -d --build`.

**Backup:** everything is in one file, `meshbot.db`, in the data folder (`data/`, `/var/lib/meshbot` or `./data`). Stop MeshBot and copy it.
**Forgot the password?** Stop MeshBot, back up `meshbot.db`, then delete the row `password` from its `kv` table (for example with `sqlite3 meshbot.db "DELETE FROM kv WHERE key='password'"`), start again and set a new one.

**Uninstall (Linux service)**
```
sudo systemctl disable --now meshbot
sudo rm /etc/systemd/system/meshbot.service && sudo systemctl daemon-reload
sudo rm -r /opt/meshbot            # the app
sudo rm -r /var/lib/meshbot        # the data, only if you no longer need it
sudo userdel meshbot
```

## Troubleshooting

| Problem | What to check |
|---|---|
| **"The port is used by another program"** | Close other programs that use the radio: MeshCore web app or flasher, serial monitors, another MeshBot. On Linux, the user must be in `dialout` (the script does this). |
| **"The port does not exist"** | Is the radio plugged in? Try another USB cable, as some only charge. Press the refresh button next to the port list. |
| **The radio doesn't answer** | It must run **companion** firmware (USB or WiFi), not repeater or room server. Cardputer: boot it in *companion*. |
| **WiFi radio unreachable** | Check its IP in your router (give it a fixed one), that the computer is on the same network, and the port (usually 5000). |
| **A member never gets a GPS position** | On that device: does it have a GPS fix, and is location allowed for the bot's contact (Settings → Telemetry → Location)? Is it a map member? The log says "answered, but does not share its location" or "did not answer". |
| **A member shows a big dotted circle** | That position is estimated from the repeater it is heard through, not GPS. |
| **The bot doesn't answer on a channel** | The message must start with `!`, for example `!ping`; the bot must listen on that channel; the Locator answers only on private channels; at most one reply in 30 seconds. |
| **Relay: "HTTP 401: Unauthorized"** | The Telegram token is wrong or belongs to another bot. In @BotFather: `/mybots` → your bot → **API Token**. |
| **Relay: the test message doesn't arrive** | Telegram: the chat ID must be the one picked with **Find chat ID**. Signal: is signal-cli-rest-api running, is the number registered, is the address reachable from MeshBot? The log shows the reason. |
| **Logged out after testing another copy** | Browsers keep the login per address, not per port: two MeshBots on the same address share it. Log in again. |
| **Can't open the page from the phone** | Set `web_host` to `0.0.0.0` (see [Configuration](#configuration)) and allow the port through the firewall. |

## For developers

```
meshbot/
  web.py       FastAPI app: pages, REST API, WebSocket for live updates, login
  manager.py   one RadioLink per radio that has bots; restarts only what changed
  link.py      the companion connection: contacts, DMs, channels, adverts
  bots.py      the bot types, their settings and limits
  relay.py     the Telegram / Signal relay: what it forwards and how it sends
  db.py        SQLite: nodes, members, positions, devices, bots, log, settings
  auth.py      password hash and session cookie
  i18n.py      the install's language (ro / en)
  static/      index.html (map), bot.html (bots and radios), setup.html (guide)
scripts/       Linux service install, Windows starter
tools/probe.py quick check that a USB companion radio answers
```

Built on [`meshcore`](https://pypi.org/project/meshcore/) (Python), FastAPI, SQLite and Leaflet. Contributions are welcome.

## License

MIT, see [LICENSE](LICENSE).
