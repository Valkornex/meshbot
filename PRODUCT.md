# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
The owner of a small private MeshCore group (a radio amateur in Bucharest) and their family. They open the map just as often on a desktop at home as on a phone on the go (through Tailscale). The job: see right away where each of their own devices is, how fresh and how precise its position is, and whether the bot and the radio are working.

## Product Purpose
MeshBot is a bot attached to a MeshCore radio that locates only the group's devices and draws them on a private live map, invisible to the public network. Success: one look tells you who is where, since when, and how much to trust the position.

## Positioning
Positions come over the LoRa radio network, not over the internet. The bot asks each member for its GPS by an encrypted DM, and for devices without GPS it infers an approximate position from the repeater it is heard through. Every position carries its source (GPS, advert, repeater, direct) and its error radius.

## Operating Context
- The bot runs next to the radio: today the Cardputer over USB on the owner's PC, later an LXC on Proxmox.
- The map is served by FastAPI and updated live over WebSocket.
- The network is MeshCore, Romania (meshcore.com.ro), with a 10% duty cycle, so every location request uses shared airtime.

## Capabilities and Constraints
- Members are chosen from the radio's contacts, with a name and a colour.
- Members can be removed.
- "Find them now" triggers a location round.
- A member's 24-hour trail.
- Repeaters on the map.
- Error circles for approximate positions.
- A live event log.
- The radio's connection status.
- Interface text in Romanian.
- The base maps are switchable (streets, satellite, terrain, dark).
- Private access only, with no public exposure.

## Evidence on Hand
- Real data: the user's members (the RO-VLK-REPZ repeater, TAG-OHM with GPS) and about 70 repeaters with positions.
- There are no member photos or brand assets.

## Product Principles
- Trust before decoration: every position shows its source, age and precision.
- Airtime is shared: actions that send on the radio are deliberate, never automatic or repeated by accident.
- The map is the product; the interface stays out of its way.
- Privacy first: nothing leaves for the public network.
