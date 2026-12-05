---
version: 1
slug: "meshbot-static-index-html"
primary_target: "meshbot/static/index.html"
related_targets: []
---

Scope: MeshBot private live map (index.html), the only surface. Mode: Operate.
Audience: the owner and their family, on desktop and phone equally. Job: see who is where, since when, and how trustworthy the position is; check the bot is live.
Constraints: user-pinned look (frosted glass cards floating over a full-bleed map, light theme, pill tabs, big confident numbers, soft shadows). Switchable base maps. Romanian UI. Keep all existing functions.

## Direction contract
THESIS: The map is the whole screen; the instruments float above it like glass plates, and each member reads as a field waypoint whose age is the loudest number. Refuses the admin sidebar plus map split.
OWN-WORLD: Milk-glass plates (white 64% over 28px blur, 22px radius, one soft offset shadow) on a light street map (default "Simplu" = Esri World Light Gray Base: CARTO Voyager now requires an API key and the map must stay keyless and private; roads still read behind the glass); ink #14171c; black pill for active state; a single lime signal (#d7f75b) only for live freshness; member colours as waypoint pins. Manrope, tabular figures.
STORY: The visitor sees the people first, how fresh each fix is second, and the source and precision third. They tap a member to fly there and read its trail, switch the base map with the pills, and add or remove members in place.
FIRST VIEWPORT: Full-bleed map. A floating top bar: the MeshBot mark, the live radio pill, the base-map pill tabs and "Caută-i acum". A members plate at the left with a big age per row; a log plate at the bottom right; a detail plate rising at the bottom centre on selection. On phone the members plate becomes a bottom sheet.
FORM: Assigned grounded #7 (field notebook waypoints), translated into the pinned glass world: waypoint pins, a dotted blaze trail with stamped fixes, a logbook. Seed d68d7793.
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
