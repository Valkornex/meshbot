---
name: MeshBot
description: Private live map of a MeshCore group; frosted glass plates over a full-bleed map, each member a waypoint whose age is the loudest number.
colors:
  ink: "#14171c"
  ink-2: "#4a515c"
  ink-3: "#6b7380"
  fresh-lime: "#d7f75b"
  live-green: "#1f9d6b"
  alarm-red: "#d2453f"
  glass: "rgba(255, 255, 255, 0.66)"
  glass-strong: "rgba(255, 255, 255, 0.84)"
  glass-edge: "rgba(255, 255, 255, 0.9)"
  hair: "rgba(20, 23, 28, 0.08)"
  canvas: "#e9ecef"
  paper: "#ffffff"
  repeater-slate: "#6f7885"
  member-vermilion: "#e4572e"
  member-blue: "#2f6fde"
  member-green: "#1f9d6b"
  member-violet: "#8b5cf6"
  member-amber: "#b45309"
  member-pink: "#db2777"
  member-teal: "#0e7490"
  member-ink: "#14171c"
typography:
  display:
    fontFamily: "Manrope, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "36px"
    fontWeight: 800
    lineHeight: 1
    letterSpacing: "-0.045em"
    fontFeature: "\"tnum\""
  headline:
    fontFamily: "Manrope, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "30px"
    fontWeight: 800
    lineHeight: 1
    letterSpacing: "-0.04em"
    fontFeature: "\"tnum\""
  title:
    fontFamily: "Manrope, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "19px"
    fontWeight: 800
    letterSpacing: "-0.02em"
  title-sm:
    fontFamily: "Manrope, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "15px"
    fontWeight: 700
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Manrope, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.45
  body-sm:
    fontFamily: "Manrope, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "12.5px"
    fontWeight: 500
    lineHeight: 1.45
  label:
    fontFamily: "Manrope, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "11.5px"
    fontWeight: 600
  control:
    fontFamily: "Manrope, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "13px"
    fontWeight: 600
rounded:
  badge: "9px"
  tooltip: "10px"
  field: "14px"
  row: "16px"
  plate: "22px"
  plate-phone: "20px"
  pill: "999px"
spacing:
  gap: "16px"
  gap-phone: "10px"
  row: "12px"
  plate: "20px"
components:
  plate:
    backgroundColor: "{colors.glass}"
    rounded: "{rounded.plate}"
    padding: "20px"
  button:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.control}"
    rounded: "{rounded.pill}"
    padding: "0 16px"
    height: "40px"
  button-dark:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.pill}"
    padding: "0 16px"
    height: "40px"
  button-danger:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.alarm-red}"
    rounded: "{rounded.pill}"
    height: "40px"
  button-danger-confirm:
    backgroundColor: "{colors.alarm-red}"
    textColor: "{colors.paper}"
    rounded: "{rounded.pill}"
    height: "40px"
  icon-button:
    backgroundColor: "{colors.glass-strong}"
    textColor: "{colors.ink-2}"
    rounded: "{rounded.pill}"
    size: "36px"
  segmented-tab:
    backgroundColor: "transparent"
    textColor: "{colors.ink-2}"
    typography: "{typography.control}"
    rounded: "{rounded.pill}"
    padding: "0 14px"
    height: "32px"
  segmented-tab-active:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.pill}"
  chip:
    textColor: "{colors.ink-2}"
    rounded: "{rounded.pill}"
    padding: "0 8px"
    height: "20px"
  chip-gps:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.pill}"
  field:
    backgroundColor: "{colors.glass-strong}"
    textColor: "{colors.ink}"
    rounded: "{rounded.field}"
    padding: "0 14px"
    height: "42px"
  member-row:
    rounded: "{rounded.row}"
    padding: "12px"
  member-row-selected:
    backgroundColor: "{colors.glass-strong}"
    rounded: "{rounded.row}"
  age-fresh:
    backgroundColor: "{colors.fresh-lime}"
    textColor: "{colors.ink}"
    typography: "{typography.headline}"
    rounded: "{rounded.badge}"
    padding: "2px 7px"
  age-stale:
    textColor: "{colors.ink-3}"
    typography: "{typography.headline}"
---

# Design System: MeshBot

## Overview

**Creative North Star: "The Field Notebook Under Glass"**

The map is the whole screen. Every instrument floats above it as a milk-glass plate: a translucent white sheet over a heavy blur, with a soft long shadow, so the streets keep reading through the chrome. There is no sidebar and no app frame; the plates are placed at the screen edges and the map runs under all of them, edge to edge.

Inside the glass, the content is a field notebook. Each member is a waypoint pin in its own colour, the age of its last fix is the biggest number on its row, a 24-hour trail is a dotted blaze with stamped fixes, and events go into a logbook. Density is calm: a few plates, generous padding, one strong number per member. Ink is near-black; the only bright colour in the chrome is a lime that means "fresh". Member colours appear only on pins and on map overlays.

The interface is light-themed and in Romanian. Base maps can be switched (Simplu, Străzi, Satelit, Teren, Întunecat), and the glass must stay legible over all of them. The default "Simplu" is Esri World Light Gray Base, so the map stays keyless and private.

**Key Characteristics:**
- Full-bleed map with floating glass plates; no split layout.
- One loud number per member: the age of its last fix, in heavy tabular figures.
- Lime appears only when a fix is fresh.
- The active state is solid ink in a pill.
- Member colour belongs to the waypoint: pins, trails, error circles.
- Manrope only, with tabular figures for every number.

## Colors

A near-monochrome ink-on-milk-glass palette. Lime signals freshness, and a fixed set of eight member colours is used for map waypoints.

### Primary
- **Field Ink** (ink): text, the active segmented tab, the dark primary action ("Caută-i acum"), the GPS chip, the brand mark, the selected-pin outline and the focus ring. In this system, ink plays the role a brand colour usually plays.

### Secondary
- **Fresh Lime** (fresh-lime): marks only a fix younger than 30 minutes, as a filled badge behind the age number in the member row and in the detail headline. It also fills the brief arrival flash on a row's age and the text selection, and a 60% tint of it is the focus halo on text fields.

### Tertiary
- **Live Green** (live-green): the connected radio dot and its breathing ring. Nothing else.
- **Alarm Red** (alarm-red): the disconnected radio dot, the remove action ("Scoate"), and the solid confirm button and question in the inline remove confirmation.

### Neutral
- **Graphite** (ink-2): secondary text, inactive tabs, log entries, chip text.
- **Pencil Grey** (ink-3): metadata, units, labels, timestamps, and stale ages.
- **Milk Glass** (glass): the fill for every plate.
- **Strong Glass** (glass-strong): the selected member row, text fields and raised icon buttons.
- **Glass Edge** (glass-edge): the 1px rim on plates.
- **Hairline** (hair): every divider, control border and fact separator.
- **Canvas** (canvas): the page behind the tiles while they load.
- **Paper** (paper): default buttons, pin initials, and the waypoint pin's white rim.
- **Repeater Slate** (repeater-slate): the stroke of the small white diamond that marks a repeater.

### Member palette
Eight member colours: vermilion, blue, green, violet, amber, pink, teal and ink. A member's colour fills its pin and draws its trail, the borders of its stamped fixes and its dashed error circle.

### Named Rules
**The Lime Means Fresh Rule.** Lime appears only on an age under 30 minutes (and on its brief arrival flash). It is never decoration, a hover colour or a brand fill. If nothing on screen is fresh, there is no lime in the chrome.

**The Colour Belongs To The Waypoint Rule.** Member colours live on the map and on pins. The chrome never takes a member colour for a button, a heading or a surface.

**The Ink Is Active Rule.** The selected or active state is solid ink with white text, in a pill. There is no blue link colour and no tinted selection fill.

## Typography

**Display Font:** Manrope (with system-ui, -apple-system, Segoe UI, sans-serif)
**Body Font:** Manrope (same stack)

**Character:** A single geometric grotesque used at two volumes. Numbers are heavy (800) and set tight with negative tracking. Everything else is a quiet 500 to 700. All numbers use tabular figures, so ages, coordinates and times line up and stay still while they update live.

### Hierarchy
- **Display** (800, 36px, line-height 1, -0.045em; 30px on phone): the age headline in the detail plate.
- **Headline** (800, 30px, line-height 1, -0.04em; 26px on phone): each member's age in the list. This is the loudest element on its row.
- **Title** (800, 19px, -0.02em): the member name in the detail plate. The brand wordmark uses 800 at 16px.
- **Title small** (700, 15px, -0.01em): plate headings ("Membri", "Jurnal"). Member names in rows are 700 at 14.5px.
- **Body** (400, 14px, line-height 1.45): base text.
- **Body small** (500, 12.5px): sublines, row metadata, log entries and coordinates.
- **Control** (600 to 700, 13px): pill tabs, buttons and the radio pill.
- **Label** (600, 11.5px): units under ages ("min", "min în urmă") and fact captions. Chips are 700 at 11px.

### Named Rules
**The Age Is Loudest Rule.** In any member context, the age of the last fix is the largest and heaviest number. Counts, precision and coordinates stay smaller (precision and source in the facts row are 800 at 16px).

**The Tabular Rule.** Every number that can change live is set with `font-variant-numeric: tabular-nums`.

**The Sentence Case Rule.** All labels are sentence case at normal tracking. Nothing is uppercased or letter-spaced.

## Layout

The map is fixed full screen (`inset: 0`). Plates are fixed-position and placed relative to a single gap token (16px on desktop, 10px on phone):
- **Top bar:** a full-width pill 60px tall at the top gap. From left to right: brand, radio pill, spacer, base-map tabs, then the dark "Caută-i acum" action.
- **Members plate:** 360px wide at the left, 12px below the top bar, with its height capped to the viewport.
- **Log plate:** 360px at the bottom right, capped at 42vh. Its list fades out over the last 36px through a mask.
- **Detail plate:** rises at the bottom, just right of the members plate (min(560px, available), at least 420px). It appears only when a member is selected.
- **Zoom:** a vertical glass pill at the top right, under the top bar.

**Tablet (≤1180px):** the log becomes an icon button in the top bar that opens the log as a dropdown plate. The detail plate stretches from the members plate to the right gap.

**Phone (≤760px):** the gap shrinks to 10px and the plate radius to 20px. The top bar wraps into a 24px-radius block. The brand is hidden; the radio name is truncated (88px) and the "Caută-i acum" label stays. The base-map tabs take a full-width second row. The members plate becomes a bottom sheet with a grab handle (max 46vh, collapsible to 150px). When a member is selected, the detail plate replaces the sheet. Zoom controls and coordinates are hidden.

The rhythm is 4/8 based: rows have 12px padding and a 12px gap, plate heads have 20px padding, and control gaps are 8 to 14px.

## Elevation & Depth

Depth is material, not tonal. There is one plane of map and one plane of glass. Every plate has the same blur (`blur(28px) saturate(170%)`), the same 1px white rim and the same soft, long shadow, so no plate sits higher than another. Small lifts mark interaction: a selected row, a hovered button, and the drop shadow under a map pin.

### Shadow Vocabulary
- **Plate** (`box-shadow: 0 18px 40px -18px rgba(20,30,45,.35), 0 2px 6px rgba(20,30,45,.06)`): every glass plate and the map tooltip.
- **Selected row** (`box-shadow: 0 8px 20px -14px rgba(20,30,45,.4)`): the current member row inside the list.
- **Button hover** (`box-shadow: 0 6px 16px -8px rgba(20,30,45,.35)`): buttons, on hover only.
- **Pin drop** (`box-shadow: 0 8px 18px -6px rgba(20,30,45,.55), inset 0 0 0 2.5px #fff`): waypoint pins on the map.

### Named Rules
**The One Glass Rule.** Every floating surface is the same milk glass with the same blur, rim and shadow. Don't stack glass on glass for hierarchy; use the strong-glass fill inside a plate instead.

## Shapes

The corners are soft and generous, and the radius scales with the element: plates 22px (20px on phone), member rows 16px, fields 14px, tooltips 10px, fresh-age badges 9 to 11px, and full pills (999px) for the top bar, tabs, buttons, chips and zoom. The focus ring is a 2px ink outline offset by 2px that follows each element's own radius.

The signature silhouette is the waypoint pin: a square rotated -45° with three round corners and one 4px corner, so its tip points down. It carries white initials and a white inner rim. Repeaters are small 10px white diamonds with a slate stroke. Trail fixes are 8px white dots ringed in the member colour.

## Components

### Buttons
- **Shape:** full pill (999px), 40px tall, 16px side padding, 13px/700, SVG icon then label.
- **Default:** paper fill with a hairline border.
- **Dark (primary):** ink fill with white text. Used for the one radio-sending action, "Caută-i acum", and for "Adaugă" in the add form.
- **Hover / Active:** hover adds the soft hover shadow, and press scales to 0.97 on the expo-out ease. Disabled is 50% opacity with no shadow. While a request is running, the radar icon spins.
- **Danger:** "Scoate" is a default pill with alarm-red text. It opens an inline two-step confirmation in the same row (the question in red, "Renunță", then a solid alarm-red "Scoate"). The confirmation survives live redraws. There are no browser dialogs.
- **Icon button:** a 36px circle in strong glass with a hairline border and an ink-2 icon, which turns ink on hover. In the zoom pill it is 38px and borderless.

### Segmented tabs
- **Style:** a 4px-padded track tinted 5% ink, holding 32px pill buttons at 13px/600 in ink-2.
- **State:** hover gives a white glass fill and ink text; pressed (`aria-pressed="true"`) gives an ink fill and white text. Used for the base map and the trail interval (6 h / 24 h / 7 zile).

### Chips
- **Style:** a 20px pill at 11px/700, tinted 6% ink with ink-2 text, naming the position source.
- **GPS:** solid ink with white text, the only chip variant.

### Cards / Containers (glass plates)
- **Corner Style:** 22px (20px on phone); the top bar is a full pill.
- **Background:** milk glass over a 28px blur with 170% saturation.
- **Shadow Strategy:** the plate shadow; see Elevation & Depth.
- **Border:** a 1px glass-edge rim; inner dividers are hairlines.
- **Internal Padding:** heads 20px 20px 14px; lists 0 10px 10px.

### Inputs / Fields
- **Style:** 42px tall, 14px radius, strong-glass fill, hairline border, placeholder in #8a919c.
- **Focus:** an ink border plus a 3px lime halo at 60%.

### Navigation (top bar)
- A 60px glass pill containing the brand mark (a 30px ink circle with a white signal icon), a radio pill (a white glass pill with a live dot and the radio name), the base-map tabs and the dark primary action. For phone behaviour, see Layout.

### Member row (signature)
- A three-column grid: a 34px waypoint pin, the name with a meta line (source chip and ±precision), and the age, right-aligned.
- **Age:** 30px/800 tabular, with the unit below in 11.5px/600 ink-3. A fresh age (<30 min) sits on a lime badge (9px radius); otherwise the age is ink-3.
- **States:** hover gives a white glass fill at 60%. The selected row (`aria-current`) gets strong glass, a hairline border and the selected-row shadow. A new fix flashes lime behind the age for 1.6s.

### Detail plate
- Header: pin, then the name (19px/800) with the long source sentence below, the headline age (36px, lime badge when fresh) and a close icon button.
- **Facts row:** three unboxed facts (Precizie, Sursă or Repetor, Puncte traseu) between top and bottom hairlines and separated by vertical hairlines. Each has an 11.5px label over a 16px/800 value. There are no boxed stat cards.
- **Footer:** the trail-interval tabs, the tabular coordinates and the danger action.
- **Entry:** rises 12px from 55% opacity over 0.5s on the expo-out ease (`cubic-bezier(0.16, 1, 0.3, 1)`).

### Map marks
- **Waypoint pin:** 32px, anchored at its drawn tip. The selected pin gets a 3px ink outline. A new fix plays a two-cycle ripple ring in the member colour.
- **Trail:** the member colour, 3px, dotted (`2 8`, round caps) at 85% opacity. Fixes are stamped as dots whose opacity rises from 35% (oldest) to 100% (newest).
- **Error circle:** the member colour, 1.5px dashed (`5 6`) stroke, 7% fill. Drawn for approximate positions.
- **Log:** a timestamp column 50px wide (600, ink-3) and the entry text in 12.5px ink-2, separated by hairlines. The list fades out at its bottom edge.

## Do's and Don'ts

### Do:
- **Do** keep the map full-bleed and place every control on a milk-glass plate with the shared blur, rim, 22px radius and plate shadow.
- **Do** make each member's age the largest number in its context (30px row, 36px detail; 26px and 30px on phone), in Manrope 800 with tabular figures.
- **Do** reserve lime (#d7f75b) for ages under 30 minutes and their arrival flash.
- **Do** mark active or pressed states with a solid ink pill and white text.
- **Do** separate facts with hairlines in one unboxed row.
- **Do** confirm destructive actions inline, in two steps, inside the plate.
- **Do** honour `prefers-reduced-motion` by removing all animation and transitions.

### Don't:
- **Don't** split the screen into an admin sidebar and a map; plates float over the map.
- **Don't** use lime for decoration, hover, branding or any non-freshness meaning.
- **Don't** paint chrome (buttons, headings, plate fills) in member colours.
- **Don't** box stats into cards inside a plate.
- **Don't** use browser `confirm()` or `alert()` dialogs.
- **Don't** uppercase or letter-space labels.
