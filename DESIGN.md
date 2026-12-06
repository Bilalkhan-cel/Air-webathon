---
name: Shifa Q
description: Clinic tokens for Islamabad and Rawalpindi, booked by speaking Urdu or by searching.
colors:
  pine: "#0a3a35"
  pine-2: "#0e4c45"
  saffron: "#ffc65c"
  paper: "#fff3d9"
  teal: "#0f766e"
  teal-ink: "#0b5650"
  teal-50: "#e7f4f2"
  teal-100: "#cfe9e5"
  amber: "#f59e0b"
  amber-ink: "#8a5300"
  amber-50: "#fff6e5"
  ground: "#f3f5f2"
  surface: "#ffffff"
  ink: "#10201c"
  ink-2: "#33433f"
  muted: "#64746f"
  line: "#e1e8e5"
  line-2: "#cfdad6"
  red: "#c2410c"
  red-50: "#fdeee6"
  green: "#15803d"
  green-50: "#e8f5ec"
typography:
  display:
    fontFamily: "Archivo, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "clamp(2.6rem, 7vw, 5.2rem)"
    fontWeight: 780
    lineHeight: 0.98
    letterSpacing: "-0.035em"
  headline:
    fontFamily: "Archivo, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "clamp(1.9rem, 1.3rem + 2.4vw, 3rem)"
    fontWeight: 780
    lineHeight: 1.05
    letterSpacing: "-0.03em"
  title:
    fontFamily: "Archivo, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "clamp(1.45rem, 1.1rem + 1.4vw, 2rem)"
    fontWeight: 800
    lineHeight: 1.25
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Archivo, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
  body-urdu:
    fontFamily: "Noto Nastaliq Urdu, Jameel Noori Nastaleeq, serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 2
  label:
    fontFamily: "Archivo, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 600
    lineHeight: 1.3
  token-number:
    fontFamily: "Archivo, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "clamp(3.8rem, 10vw, 5rem)"
    fontWeight: 800
    lineHeight: 0.95
    letterSpacing: "-0.04em"
    fontFeature: "tnum"
rounded:
  xs: "6px"
  sm: "10px"
  md: "14px"
  ticket: "18px"
  panel: "24px"
  pill: "999px"
spacing:
  xs: "0.5rem"
  sm: "0.75rem"
  md: "1rem"
  lg: "1.5rem"
  xl: "2.5rem"
  section: "clamp(3.5rem, 7vw, 5.5rem)"
components:
  cta-speak:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.pine}"
    rounded: "{rounded.pill}"
    padding: "0.5rem 1.5rem 0.5rem 0.45rem"
    height: "3.5rem"
  cta-search:
    textColor: "{colors.surface}"
    rounded: "{rounded.pill}"
    padding: "0.5rem 1.5rem"
    height: "3.5rem"
  button-primary:
    backgroundColor: "{colors.teal}"
    textColor: "{colors.surface}"
    rounded: "{rounded.sm}"
    padding: "0.55rem 1.1rem"
    height: "2.6rem"
  button-primary-hover:
    backgroundColor: "{colors.teal-ink}"
  button-ghost:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "0.55rem 1.1rem"
  button-voice:
    backgroundColor: "{colors.amber}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "0.55rem 1.1rem"
  ticket:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.pine}"
    rounded: "{rounded.ticket}"
    padding: "1.4rem 1.5rem 1.2rem"
    width: "min(100%, 25rem)"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "clamp(1rem, 2.5vw, 1.4rem)"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "0.6rem 0.75rem"
    height: "2.75rem"
  chip-specialty:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-2}"
    rounded: "{rounded.pill}"
    padding: "0.45rem 0.9rem 0.45rem 0.5rem"
  chip-specialty-on:
    backgroundColor: "{colors.teal}"
    textColor: "{colors.surface}"
---

# Design System: Shifa Q

## Overview

**Creative North Star: "The Token in Your Hand"**

Shifa Q has two registers on one system. The front page is the persuasive one: a full-bleed daylight photo of an Islamabad avenue under a deep pine scrim, a huge Archivo headline with one saffron word, and a pale saffron paper ticket printed in pine ink. Below the hero the page settles onto a cool off-white ground with pine headings and ruled lists. The app screens (search, profile, live ticket, voice booking, doctor dashboard) are the working register: calm clinical teal, white cards with hairline borders, and amber reserved for anything live.

Density is moderate and phone-first. Urdu is a full peer to English: complete RTL mirroring, Nastaliq type with generous leading, and numbers kept in Archivo so tokens and times always read the same.

**Key Characteristics:**
- Pine and saffron carry the brand; teal carries app actions; amber means "live, now, your turn".
- The token number is the largest, heaviest type on any screen that shows one.
- Ruled lines and paper over boxes on the front page; soft cards in the app.
- Pill shapes for primary calls to action; gently rounded rectangles for everything else.
- One authored motion moment; everything else is quick state feedback.

## Colors

A deep pine and warm saffron brand pair over a clinical teal working palette, with amber held back for live state.

### Primary
- **Margalla Pine** (pine): hero scrim base, front-page headings, ticket ink, the dark band behind the queue strip, the pine pill on the closing call to action. Its lighter step **Pine Shade** (pine-2) is the in-family hover/depth tone.
- **Clinic Teal** (teal): the app's action color. Primary buttons, links, focus rings (at 45% mix), checked chips, selected days and payment options, chart bars. **Deep Teal** (teal-ink) is its hover and text-on-tint tone; **Teal Mist** (teal-50) and **Teal Wash** (teal-100) are tinted surfaces and focus halos.

### Secondary
- **Saffron** (saffron): the single accented headline word, the brand mark on the landing topbar, the mic disc inside the speak pill, the visitor's own square in the queue strip, text selection, focus outline inside the hero.
- **Ticket Paper** (paper): the ticket's stock and the clinic-pitch panel on the front page.

### Tertiary
- **Live Amber** (amber): anything happening now. Live token chips, the "your turn" alert, the listening voice orb, the voice button and mobile dock mic, star ratings, the latest chart bar. **Amber Ink** (amber-ink) and **Amber Cream** (amber-50) are its text and tint.

### Neutral
- **Cool Ground** (ground): page background everywhere below the hero.
- **Surface White** (surface): cards, inputs, topbar.
- **Clinic Ink** (ink), **Ink Soft** (ink-2), **Muted Sage** (muted): body text, secondary text, captions.
- **Hairline** (line) and **Rule** (line-2): card borders and dividers; Rule is also the front page's list and row rules.
- Status pairs **Brick** (red / red-50) and **Leaf** (green / green-50) for no-show, cancelled, errors, done and success only.

### Named Rules
**The Amber Means Now Rule.** Amber appears only for live or current state: your token, your turn, the doctor's current patient, listening. Never as decoration.

**The One Saffron Word Rule.** In a headline, exactly one word or phrase may be saffron. Saffron otherwise marks the visitor ("you") and the voice entry point.

## Typography

**Display / Body Font:** Archivo (self-hosted variable woff2, weights 100 to 900, with system-ui fallback)
**Urdu Font:** Noto Nastaliq Urdu (Google Fonts, 400/600/700, with Jameel Noori Nastaleeq fallback)

**Character:** A sturdy grotesque at near-black weight for headlines and numbers, paired with calligraphic Nastaliq that gets room to breathe.

### Hierarchy
- **Display** (780, clamp 2.6 to 5.2rem, 0.98, tight -0.035em tracking, max 11ch, balanced): the front-page hero headline only.
- **Headline** (780, clamp 1.9 to 3rem, 1.05): front-page section headings, in pine (white on the pine band).
- **Title** (800, clamp 1.45 to 2rem, 1.25): app page headings. Section h2 inside the app is 700 at 1.1rem.
- **Body** (400, 16px, 1.5): everything else; lead copy runs 1.05 to 1.25rem at 40 to 62ch.
- **Label** (600, 0.75rem): small captions over values (ticket fields, doctor facts, queue states).
- **Token Number** (800, clamp 3.8 to 5rem, 0.95, -0.04em, tabular): the ticket number; app variants run 3.5 to 5rem.

### Named Rules
**The Numbers Stay Latin Rule.** Token numbers, times, fees and counts are set in Archivo with tabular figures and wrapped `dir="ltr"`, even inside Urdu text.

**The Nastaliq Leading Rule.** Urdu never inherits English leading: body 2, headings 1.9, display 1.9, tracking 0, and display size drops one step (clamp 2.2 to 4.2rem).

## Layout

Content sits in a centred column of min(1120px, 100% - 2rem); the hero inner column is 1180px, app variants run 1280 / 860 / 460px. The hero fills the viewport (min 36rem, 100svh) with copy and ticket in a 1.35fr / 0.8fr two-column grid from 960px; below that the ticket stacks under the actions and the scrim turns vertical and lighter. Front-page sections breathe with clamp(3.5rem, 7vw, 5.5rem) vertical padding; the app uses a tighter 1rem gap rhythm. Breakpoints in use: 420, 480, 640, 760, 900, 960, 1000px. On phones under 760px the patient app gains a fixed bottom dock with a raised amber mic; under 480px hero pills go full width.

RTL is logical-property throughout (inline-start/end), the hero scrim gradient flips direction, and directional arrows mirror.

## Elevation & Depth

Mostly flat with a whisper of ambient shadow in the app; real depth is reserved for the hero objects.

### Shadow Vocabulary
- **Ambient** (`0 1px 2px rgb(16 32 28 / .05), 0 4px 16px rgb(16 32 28 / .04)`): app cards, the search bar, the live ticket.
- **Lifted pill** (`0 6px 20px rgb(4 26 23 / .25)`, hover `0 10px 28px rgb(4 26 23 / .3)`): the white speak pill on the photo.
- **Ticket drop** (`drop-shadow(0 18px 30px rgb(4 26 23 / .35)) drop-shadow(0 2px 4px rgb(4 26 23 / .2))`): the paper ticket, as a filter so the notches cast correctly.
- **Mic glow** (`0 6px 18px rgb(245 158 11 / .45)`): the mobile dock mic.

### Named Rules
**The Ground Is Flat Rule.** Below the hero, front-page content sits directly on the ground with rules, not cards; the doctor list drops its card box there and becomes ruled rows.

## Shapes

Gently rounded rectangles (10px controls, 14px cards, 18px ticket and avatar, 24px paper panel) with full pills for calls to action, chips, language toggle and status tags. The ticket is the signature silhouette: two masked halves with 12px semicircular notches at the tear line, a dashed pine perforation across the stub, tilted -2°. Front-page dividers are 2px pine top rules over 1px Rule list lines.

## Components

### Buttons
- **Hero pills:** 3.5rem tall, full pill, 700 weight. Speak is white with pine text and a 2.6rem saffron mic disc; search is a translucent white outline (1.5px at 55%). Hover lifts the speak pill 2px with an exponential ease-out.
- **App primary:** teal fill, white text, 10px radius, 2.6rem min height, 700 weight; hover to Deep Teal; press nudges down 1px.
- **Ghost / Quiet / Voice:** white with Rule border (hover border teal); transparent muted (hover brick); amber fill with near-black text. Sizes xs / sm / lg and block.
- **Focus:** 3px teal outline at 45% mix, 2px offset; saffron outline inside the hero.

### Chips
- **Specialty chips:** white pill with Hairline border and a teal-mist icon disc; selected state fills teal with white text.
- **Status pills:** small 700-weight pills tinted by state (teal booked, amber in consult, green done, brick no-show/cancelled).

### Cards / Containers
- **Corner Style:** 14px.
- **Background:** Surface White; soft variant Teal Mist with Teal Wash border and no shadow.
- **Shadow Strategy:** Ambient.
- **Border:** 1px Hairline.
- **Internal Padding:** clamp(1rem, 2.5vw, 1.4rem).

### Inputs / Fields
- **Style:** white, 1px Rule stroke, 10px radius, 2.75rem min height, 1rem text.
- **Focus:** border to teal with a 3px Teal Wash halo.
- **Search bar:** a 16px-radius white capsule holding icon, input, area select (divided by a hairline) and an icon-only primary button; the select never submits on change.

### Navigation
- Topbar: sticky, 92% white with blur and a hairline; pill nav links tinted Teal Mist on hover and current. On the front page it overlays the hero transparently: white links, saffron brand mark, translucent pine language toggle with a white border.
- Mobile: bottom dock (patients) with a raised amber mic.

### Paper Ticket (signature)
Ticket Paper stock in pine ink: label row with a tilted outlined date stamp, the Token Number, two fact columns (doctor, clinic) over a faint rule, then a perforated stub with the turn time (nowrap, tabular) and a pine pill link. Shows the visitor's own live token when signed in, otherwise the next open token from live data.

### Queue Strip
Six square tiles (max 4.75rem, 14px radius) on the pine band built from real token states: done and gone dashed and faded, now white, waiting translucent, you saffron with a saffron caption.

### Doctor Rows
On the front page: ruled rows (1px Rule top border, no box), pine avatar with paper initials, facts row, block primary button; limited to six with a "See all" link. In the app the same content is a boxed card.

### Motion
One authored moment: the ticket settles in (from 26px down and -7° to -2°, 1.1s, `cubic-bezier(.16, 1, .3, 1)`, 0.15s delay). Hover transitions are 0.15 to 0.35s. Functional loops exist only for live state (your-turn pulse, listening orb). All animation and transition is disabled under `prefers-reduced-motion`, and in-page scrolling switches to instant.

## Do's and Don'ts

### Do:
- **Do** keep the token number the heaviest element on any screen that shows one.
- **Do** use amber only for live state and saffron only for the one accented word, the visitor, and the voice entry.
- **Do** give every string an Urdu pair with full RTL, Nastaliq leading of 1.9 to 2, and Latin tabular numbers.
- **Do** use real data in proof objects (ticket, queue strip, next-token times); never placeholder numbers.
- **Do** credit hotlinked photography in the footer (hero: Usama Afzal on Unsplash, photo O0lzUeMMBm0, free Unsplash licence).

### Don't:
- **Don't** box content on the front page's ground; use rules and paper.
- **Don't** add a second authored motion to a surface that already has one, and never ship motion that ignores reduced-motion.
- **Don't** submit forms on select change.
- **Don't** let times or token strings wrap mid-value.
