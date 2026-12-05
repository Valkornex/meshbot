# MeshBot bots: a visual guide

This guide walks through the **Bots** page: the radios the bots talk through, the five kinds of bots, and the
Telegram / Signal relay. For installation and everything else, see the [README](../README.md).

> The screenshots come from a demo install with made-up people, places and radios. Your page shows your own.

- [The Bots page](#the-bots-page)
- [Radios](#radios)
- [Creating a bot](#creating-a-bot)
- [Locator](#locator)
- [Assistant](#assistant)
- [Sentinel](#sentinel)
- [Scheduled message](#scheduled-message)
- [Telegram / Signal relay](#telegram--signal-relay)
- [Tips](#tips)

---

## The Bots page

Open it with the bots button at the top right of the map (**Bots and radios**), or at `http://<your-server>:8080/boti`.

![The Bots page](img/bots/bots-page.webp)

The panel on the left has three parts:

- **Bots**: every bot with its type, its radio and its state:
  - **running**: the bot works;
  - **starting**: its radio is connecting;
  - **radio disconnected**: the radio is unplugged or busy;
  - **no radio**: the bot has no radio yet;
  - **off**: you turned it off.
- **Radios**: the MeshCore companion radios MeshBot uses, how they are connected (USB or WiFi), and the name the radio reports.
- **Access**:
  - **Admins**: extra people allowed to command the bots;
  - **Password**: change the password of the page;
  - **Language**: switch between English and Romanian. Pages, log and bot replies all switch.

Click any row to open its editor on the right. Nothing changes until you press **Save**.

## Radios

A radio is a MeshCore board running **companion** firmware, used only by MeshBot. Add one with **New radio**.

![Radio editor](img/bots/radio.webp)

- **Connection**: *USB (serial)* with the port picked from the list, or *WiFi (TCP)* with the radio's address and port (usually 5000).
- **Bots on this radio**: the bots that use this radio share one connection to it.
- **Add the bot on a phone**: the steps to let phones talk to the bot:
  1. Press **Advertise now**.
  2. On the phone, the radio shows up under **Contacts** in the MeshCore app.
  3. Allow it **location by telemetry**.
  4. Send it `!ping`.

  **Copy the public key** lets you check it is the right contact.

Further down are the **channels stored on the radio**, read live from it:

![Channels on the radio](img/bots/radio-channels.webp)

- **private**: random key, shared by hand with your group. **Key** shows it so you can pass it on.
- **open** (`#name`): the key comes from the name, so anyone who knows the name can join.
- **public**: the channel everyone has.

You can add a **new private** channel (a key is generated for you), join an **existing private** one by pasting its key,
add a **`#` channel**, or delete one. Each row says which bots listen there.

## Creating a bot

Press **New bot** and pick a kind:

![Pick the kind of bot](img/bots/new-bot.webp)

Every bot has the same top part:
- **Name**: what it is called in the list and in the log.
- **Runs on radio**: the radio it uses.
- **On**: when off, it sends and answers nothing.

Every editor ends with a **preview**: what the bot would send, filled with today's data.
Nothing goes on the air from the preview.

Commands are written with **`!`** in front, for example `!ping`. By DM the bot also understands them without `!`.
On a channel the `!` is required, and a bot answers at most once every 30 seconds per channel.

## Locator

Asks the members of the map for their position and puts it on the map. It also answers `!ping`, `!where` and `!now`.

![Locator, top](img/bots/locator.webp)

- **How often**:
  - how often it looks for every member (10 minutes at least, to spare the mesh);
  - the pause between two members.
- **Ask for GPS by telemetry**: asks each device for its GPS. Otherwise it uses only the position in the device's advert
  and the repeater it is heard through.
- **Home**: where members heard directly, without any repeater, are placed. Type the coordinates or use **Pick on the map**.

![Locator, commands and channels](img/bots/locator-commands.webp)

- **Commands**: turn each one on or off:
  - `!ping`: replies with the route and the signal;
  - `!where`: where each member is;
  - `!now`: starts a round of lookups right away.
- **Listens on channels**: the channels where it answers commands. The Locator works on **private channels only**, so
  positions never reach open ones; the others are greyed out.

## Assistant

Your own commands: when it gets a command such as `!info`, it answers with the text you wrote.

![Assistant](img/bots/assistant.webp)

- **Who it answers**: *Group only* (map members and admins) or *Anyone*. Answering anyone uses airtime for strangers too.
- **Pause per sender**: the time before it answers the same person again.
- **Commands**: up to 20. On the left is the word after `!`, on the right the reply, 140 characters at most. Click a
  placeholder such as `{time}`, `{name}` or `{on_map}` to insert it at the cursor. The [README](../README.md#commands-and-placeholders)
  lists them all.
- **Listens on channels**: as for the Locator. On open channels `{where}` never shows positions.

## Sentinel

Warns you when a member **goes quiet** or **enters or leaves an area**.

![Sentinel](img/bots/sentinel.webp)

- **Who it watches**: pick members, or none for all of them.
- **Silence**: after how many minutes without a reply, an advert or a new position it warns you, and the message to send.
- **Area**:
  - its name, radius and centre (or **Pick on the map**; the area is drawn on the map);
  - warn **on enter**, **on exit** or **both**, each with its own message.

  Only positions more precise than the radius count (GPS, advert), so an estimate from a far repeater never triggers it.
- **Where it sends**: a channel, DMs to chosen contacts, or both.

## Scheduled message

Sends a message at a set time, on the days you pick.

![Scheduled message](img/bots/schedule.webp)

- **When**: the time and the days of the week.
- **Message**: up to 140 characters, with placeholders such as `{on_map}` or `{members}`.
- **Where it sends**: a channel and/or DMs. The preview says when the next one goes out.

## Telegram / Signal relay

Copies what you choose from the mesh to a **Telegram** or **Signal** chat, so you can follow the group from your phone, far from
the radio. It works **one way only**: nothing written in the chat reaches the mesh.

![Relay, where it sends](img/bots/relay.webp)

**Telegram**
1. In Telegram, open **@BotFather**, send `/newbot` and follow the steps. You get a **token** like `123456789:AA…`.
   Keep it secret.
2. Send your new bot any message. For a group, add the bot to it and write something there.
   The bot doesn't answer; that's expected.
3. Paste the token, press **Find chat ID** and pick your chat.
4. Press **Send a test message**. "MeshBot: test passed" should appear in the chat.

**Signal** has no official bots. MeshBot sends through [signal-cli-rest-api](https://github.com/bbernhard/signal-cli-rest-api),
which you run yourself with a registered number. Fill in its address, the sending number and the recipients
(numbers with the country code or `group.…` IDs). The [README](../README.md#signal) has the setup.

**Runs on radio** works a little differently here:
- a specific radio: you get that radio's DMs and channels;
- *All radios*: you get DMs and GPS positions from every radio, but no channels.

![Relay, what it sends](img/bots/relay-what.webp)

**What it sends**: turn each part on or off.

| Option | In the chat |
|---|---|
| **DMs the radio receives** | `DM from Maria: !ping` |
| **Where the sender is** | under a DM or a bot's reply: the sender's last known position, its source and age, and a map link |
| **Members' new GPS positions** | `Alex: new GPS position` with a map link, every time the Locator gets a fix |
| **Messages on the channels** | `[Hiking Club] Tom: on the summit!` for the channels you tick |
| **What the bots send** | `[Locator] → Maria: pong · direct` for the bots you tick, once their message went on the air |

The preview at the bottom shows how each message will look. The relay sends at most 60 messages an hour; past that, the rest is
skipped and the log says so.

> **Privacy.** Everything you tick here leaves the mesh and goes to Telegram's or Signal's servers. Telegram bot messages are
> not end-to-end encrypted. Send only what your group is fine with leaving the mesh.

## Tips

- **Several bots, one radio.** They share the connection. A DM is answered by the first bot that knows the command. A map
  member who writes an unknown command gets the list of commands.
- **Strangers get no answer** from the Locator, and from an Assistant set to *Group only*. This saves airtime.
- **Be kind to the mesh.** Every message uses airtime for everyone. Keep polling at 15 minutes or more, and keep replies short.
- **Nothing happens?** Check the bot shows **running**. The log on the map page says what each bot did and why it stayed quiet.
