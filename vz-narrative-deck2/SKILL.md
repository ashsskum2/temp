---
name: "vz-narrative-deck"
description: "Render slides in the VZ deck format: cream canvas, editable native visuals with bundled lucide icons, eyebrow, claim title, opening line, optional side panel, closing band; plus infographic and flow compositions (layered architecture, anatomy, persona pyramid, day timeline, whiteboard map, spine, pipeline, panel-and-bus) and adapting reference styles into the VZ palette."
---

# VZ Deck Format

This skill defines only the PowerPoint format: visual language, slide anatomy, icons, layouts and the build kit. Topic, content and narrative come from the user's request.

## Files this skill ships

The skill carries three files, all embedded below. Write them verbatim into the build folder before building any slide:

| File | Purpose |
|---|---|
| `lucide_icons.js` | Bundled icon set: 107 curated lucide icons (ISC license). No download needed. |
| `deck_kit.js` | Format primitives. Loads icons from `lucide_icons.js` first; uses `lucide-static` from npm only for names outside the bundle. |
| `deck_graphics.js` | Infographic compositions and mini illustrations built on `deck_kit.js`: layered architecture bands, exploded anatomy, persona pyramid, fan-in hub, day timeline, window/lock/folder/timeline/dashboard drawings, plus flow helpers (curved connectors, whiteboard frame, underlined cluster headings, bullets, bus connector). |

Setup: `npm i pptxgenjs sharp` (`sharp` is optional; without it icons are embedded as native SVG images, which PowerPoint and LibreOffice render). `lucide-static` is optional. Curved connectors use native custom geometry and need pptxgenjs 3.12 or later (4.x works).

## Visual language

- 16:9, 1280x720 px stage (LAYOUT_WIDE), font Arial.
- Colors: cream `F6F0E2` canvas; white `FFFFFF` cards; black `000000` structure, headers and bands; red `EE001E` for enforcement, gateways or critical items; yellow `F8FF3C` for the selected or most important item; warm `EDE5D3` for secondary groups; line `E0D8C8` for low-emphasis borders; gray `55504A` and mid `8A8378` for secondary text.
- Use color for meaning only, not decoration.
- Every visible element is a native, editable PowerPoint shape or text box. Icons are small images rendered from lucide SVGs. Never use a full-slide image.

## Reference styles: adopt the composition, keep the VZ look

When the user shares reference images (a whiteboard sketch, a vertical infographic, an editorial diagram, a vendor stack diagram) and asks for slides "like these", copy only the composition: the arrangement, the connectors, the rhythm of panels. Keep the VZ palette and Arial; the user has confirmed the colours must stay VZ.

- Map the reference's accents onto VZ colours: coloured section headings become red caps labels; a coloured bus or connector becomes black; pastel panels alternate white and warm; a coral or alert bar becomes red with white text; a highlighted card becomes warm or yellow; checkmarks and status lists use black for pass and red for fail.
- Never reproduce logos, brand marks, product names or artwork from a reference; recreate only the structure with generic shapes and lucide icons.
- When asked to "try" a style, build one slide per reference composition on the same content, so the user can compare and pick. Each slide still has the full VZ frame (eyebrow, claim title, opening line, closing band) and speaker notes explaining how to read it.

## Icons (required)

Icons are part of the format, not an optional extra. A slide without icons is not in this format.

- Every content slide carries at least 3 icons. Title, divider and pure-table slides still carry at least 1.
- Every card, flow step, actor, system box and stage gets an icon. Use `iconCard` for cards and `iconStep` for flow nodes rather than plain `card`.
- Style: black line icon inside a white disc with a black ring. The key or selected item uses a yellow disc (`fill: C.YEL`). Red ring (`ring: C.RED`) or red icon only for enforcement or critical items.
- Size: 16 to 20 px inside cards, 26 to 32 px for flow steps, 36 to 44 px for a hero element. Never larger than 48 px.
- One concept, one icon: reuse the same icon for the same concept across the deck.
- Prefer names from the bundle (list them with `node -e "console.log(Object.keys(require('./lucide_icons.js')).join(' '))"`). Pass an array (`['brain-circuit', 'cpu']`) to give fallbacks. If no name resolves, the kit draws a letter glyph and `save()` prints `Missing icons (fix names): ...`; treat that as a defect and fix the names.

| Concept | Bundled icons |
|---|---|
| People, roles, org | `users`, `user-round`, `user-round-check`, `user-cog`, `building-2`, `store`, `headset` |
| Agent, AI, ideas | `bot`, `brain-circuit`, `sparkles`, `lightbulb` |
| Compute, infra | `cpu`, `server`, `cloud`, `container`, `hard-drive`, `terminal`, `code` |
| Data, storage | `database`, `boxes`, `box`, `package`, `inbox`, `upload`, `download` |
| Documents, knowledge | `file-text`, `files`, `book-open`, `scroll-text`, `notebook-pen` |
| Search, observe | `search`, `eye`, `filter` |
| Flow, routing | `workflow`, `git-branch`, `git-fork`, `git-merge`, `split`, `route`, `network`, `arrow-right-left`, `send`, `share-2`, `link` |
| Platform, layout | `layers`, `layout-grid`, `layout-dashboard`, `globe`, `map`, `compass` |
| Tools, config | `wrench`, `settings`, `cog`, `puzzle`, `plug`, `zap` |
| Security, identity | `shield`, `shield-check`, `shield-alert`, `lock`, `key-round`, `fingerprint`, `id-card` |
| Approval, status | `hand`, `clipboard-check`, `list-checks`, `circle-check`, `circle-x`, `triangle-alert`, `info`, `flag` |
| Governance, goals | `landmark`, `scale`, `target` |
| Quality, metrics | `test-tube`, `gauge`, `chart-bar`, `chart-line`, `trending-up`, `trending-down` |
| Monitoring, ops | `activity`, `bell`, `siren`, `radio` |
| Time | `timer`, `clock`, `hourglass`, `calendar`, `pause`, `play` |
| Loops | `repeat`, `refresh-cw`, `rotate-ccw` |
| Money | `receipt`, `dollar-sign`, `credit-card`, `wallet` |
| Channels | `message-square`, `messages-square`, `mail`, `smartphone`, `phone-call` |
| Delivery | `rocket`, `truck` |
| Other | `circle-stop`, `scissors`, `waves` |

## Slide anatomy (positions in px)

| Element | Position | Style |
|---|---|---|
| Eyebrow | x48 y30 | 11 px, bold, red caps, letter-spaced |
| Title | x48 y50, w1000 | 32 px bold black |
| Opening line | x48 y96, w1100 | 16 px gray, at most 2 lines (one line is about 115 characters or fewer) |
| Page number | x1192 y30 | 11 px bold, mid gray, right-aligned |
| Body | y140 to y612 | x48 to x822 with a side panel; x48 to x1232 without |
| Side panel (optional) | x860 y140 w372 h470 | white card, 2 to 4 labelled sections |
| Closing band | x48 y632 w1184 h50 | black band, yellow label chip, 16 px bold white sentence, at most 2 lines |
| Sources (optional) | x48 y690 | 9.5 px mid gray |

Side panel labels are chosen per slide to fit its content (e.g. WHY IT MATTERS, DECISION, TRADE-OFF, WATCH OUT, EVIDENCE). Use WHAT / WHY / HOW only when the user asks for that structure. Leave the panel out when the visual needs the full width. The closing band label defaults to RULE; TAKEAWAY or similar is fine.

## Creative direction

These rules decide what a slide looks like before any layout is picked.

- **Graphic first.** Every point the slide makes gets its own small picture: a window mock-up for instructions, a lock and key for identity, a folder stack for memory, a branching timeline for threads, an approval window, a tool hub, a dashboard, a speech bubble for a request. A region meant for content is never a table or a grid of text cards.
- **One device per slide.** Never use the same visual device twice on a slide (for example two hub-and-spoke diagrams). If one region radiates, the other stacks (pyramid), hangs (ID badges), climbs (staircase) or runs (timeline, subway line).
- **Fill the stage.** Plan the body as two or three tiers that use the full 1184 px width; no empty regions. Put a gray or red caps label over each region. If a row of cards leaves a vertical gap, make the cards taller and the text larger rather than leaving the gap.
- **Executive altitude.** Lead with who uses it, what goes in, what comes out, and a concrete example. Admin mechanics (policy evaluation order, governance funnels, protocol details) go to speaker notes unless the audience is technical or the user asks.
- **Concrete examples.** Use examples from the user's domain (e.g., telecom: NOC brief, cell-site KPIs, field repair). Mark them illustrative unless they come from a source.
- **Cover the subtle features.** When the user shares sources, give each distinct capability a place on the slide as an icon, tag or mini-graphic, not prose. Cite the sources in the sources line.
- **Notes carry the detail.** The slide compresses; the speaker notes give the full talk track, including anything left off the slide.
- **New iteration, new form.** When asked for another iteration or variant, change the visual composition, not only the words. Keep what the user explicitly kept.

## Layout catalogue

Each layout names where its icons go.

- **Capability map**: labelled rows (gray caps labels on the left) of `iconCard`s, with a black tool or control band at the bottom.
- **Flow / spine**: 4 to 7 `iconStep`s joined by arrows; the key step has a yellow disc.
- **Snake / journey**: numbered `iconCard`s in two rows with arrows turning at the end.
- **Decision board / table**: black header row with a small icon per column header, cream label column, white cells.
- **Policy grid**: matrix with white (allowed), yellow (approval) and black-with-red-border (not allowed) cells; an icon per row label.
- **Comparison matrix**: rows vs columns with ● / ◐ / – marks and short cell text; an icon per row or column header.
- **Card grid**: 2x3 or 4x2 `iconCard`s with an icon, title and one line.
- **Stacked boxes / before-after**: two or three wide boxes or bars, each led by an icon.
- **Loop**: `iconStep` stages with a red return line or a red-bordered feedback bar labelled in words (with `repeat` or `refresh-cw`).
- **Callout**: dashed cream box for notes; red-bordered white box for cautions (with `shield-alert`); yellow dashed box for placeholders.

### Infographic compositions (`deck_graphics.js`)

Use these when the user wants visual, attention-grabbing slides. Each fills the whole body.

- **Layered architecture ("from trigger to action")**: five full-width bands from `g.layer(s, i, label, sub, fill)` read top to bottom, alternating white and warm, with the last band black for runtime, governance or observability. Each band holds two to four mini-illustrations, each paired with `g.item` (title + one line). Typical bands: entry or triggers (`g.fanIn` flanked by two `g.note` callouts, one with a domain example), core (`g.win`, a model tile, `g.lockKey`), action (`g.toolHub`, skills, sandbox, `g.approvalWin`), persistence (`g.folders`, `g.timeline`, store), runtime (`g.darkItem`s + `g.dashboard`). A workflow can be drawn inside a band as `iconStep`-style nodes with a red return loop. A band can also hold a status ladder: chips for each outcome (yellow for success, red for failure, red outline for a second failure) each followed by a short arrow and its consequence.
- **Split board**: left two thirds an exploded `g.anatomy` (black core, five callouts each side on leader lines, `g.bubble` request above the core, chips below); right third a different device such as `g.pyramid` or ID badges, with `g.strip` (black pill strip with a yellow label) and `g.benefits` under it; bottom tier a `g.dayline` day-in-the-life timeline with time chips and tag pills.
- **Persona pyramid**: trapezoid layers from a narrow top (fewest, deepest builders) to a wide base (most users), each with a side icon and a dotted lead-out to an IN → OUT row (output icon on yellow). Colours carry roles: yellow for the main builders, black for the bridge to code, red outline for sponsors.
- **Persona ID badges** (alternative to the pyramid, built from `d.box`/`d.ico`): five hanging cards with a lanyard slot; top to bottom: persona icon, name and roles, input icon and text, a dashed line through a small black spark disc, output icon on yellow with bold text, and a role chip (USES, BUILDS, SPONSORS, GRADUATES). Make the most technical persona a black card.
- **Day in the life**: `g.dayline` with four or five events, each with a time chip, title, one line and identity/feature tags.
- **Batch lanes**: one row per actor (user icon + name) with a segment per stage (yellow = first step done, black = later steps done); a failed actor shows a red first segment and a red dashed remainder with a `pause` icon and a short red status, proving the others continue. Pair it with a decision diamond (`g.shp(s, g.T.diamond, ...)`) feeding a message mock-up (black title bar, bot icon, body text, yellow action chip) and a subway line of `iconStep`s for the recovery path.
- **Other devices that worked**: chevron spectrum (`homePlate` + `chevron` shapes) for a choice along an axis; yes/no decision diamonds; staircase for maturity steps; a two-position switch for an either/or setting; gate chain of icons for a check sequence; a black "rack" of modules with status lights; a subway line of stops for an end-to-end example; a black request chip with yellow text for an HTTP header or payload.

### Flow compositions (reference-inspired, VZ palette)

Four full-body ways to draw one end-to-end flow. They were validated on the same content and each reads differently, so offer them as alternatives or use different ones on different slides.

- **Whiteboard map** (from a hand-drawn whiteboard): `g.board(s)` draws a white board with a thick black frame and a marker tray (eraser, red and yellow markers). Centre hero: a 36 px icon on yellow above a 44 px bold two-line title with a thick red `g.curve` swoosh under it (no head). Around it, up to six clusters, three per side, each led by `g.head` (underlined caps heading, red for the problem side, black for the platform side) with a mini sketch (boxes joined by short arrows, a black chip for a header, a white box of pseudo-code, a row of tool icons, a speech bubble) and `g.bullets`. Connect the hero to every cluster with `g.curve`, mixing solid and dashed, black and red; red only for failure or risk paths. Left cluster x 80 to 520, right cluster x 860 to 1210, hero x 480 to 800.
- **Spine** (from a vertical infographic, rotated to fit 16:9): four or five full-width rows (h 86, gap 6 from y 140) alternating white and warm. Each row: a white illustration card x 58 to 308, a short connector into a dot on a vertical spine at x 340 (dots black; the decision point yellow with a black ring; the failure branch red), a mid-gray caps label, a 20 px claim (red for the failure row) and one gray line. Draw the spine as one line with small arrowheads between dots.
- **Pipeline** (from a minimal editorial diagram): four tall cards (w 262, h about 240) with an icon, a 21 px title and four 14 px gray lines; red arrows between them; the deciding card warm with a yellow icon disc. A red arrow drops from the deciding card into a full-width red bar (white text, icon at each end) for the failure or exception path, and three warm notes with red text and red-ringed icons carry the design rules underneath.
- **Panel and bus** (from a vendor stack diagram): two warm panels stacked on the left (red caps label above each, white boxes inside: a hero row with a thick double-headed black arrow between two actors, then a row of three component boxes plus three gray dots for "and more"; a 2x2 grid of capability boxes), and one warm column on the right with three outcome boxes (failure box red-bordered with a red title). Join them with `g.bus`: thick black stubs from each left panel into a vertical trunk, then branches into each outcome box.

## File 1: `lucide_icons.js`

Save verbatim (do not retype or trim the path data):

```javascript
// lucide_icons.js: curated lucide icons (ISC license, lucide-static v0.469.0). Inner SVG of a 24x24, stroke-2 icon.
module.exports = {
  'users': '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  'user-round': '<circle cx="12" cy="8" r="5"/><path d="M20 21a8 8 0 0 0-16 0"/>',
  'user-round-check': '<path d="M2 21a8 8 0 0 1 13.292-6"/><circle cx="10" cy="8" r="5"/><path d="m16 19 2 2 4-4"/>',
  'building-2': '<path d="M6 22V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18Z"/><path d="M6 12H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2"/><path d="M18 9h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-2"/><path d="M10 6h4"/><path d="M10 10h4"/><path d="M10 14h4"/><path d="M10 18h4"/>',
  'bot': '<path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2"/><path d="M20 14h2"/><path d="M15 13v2"/><path d="M9 13v2"/>',
  'brain-circuit': '<path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z"/><path d="M9 13a4.5 4.5 0 0 0 3-4"/><path d="M6.003 5.125A3 3 0 0 0 6.401 6.5"/><path d="M3.477 10.896a4 4 0 0 1 .585-.396"/><path d="M6 18a4 4 0 0 1-1.967-.516"/><path d="M12 13h4"/><path d="M12 18h6a2 2 0 0 1 2 2v1"/><path d="M12 8h8"/><path d="M16 8V5a2 2 0 0 1 2-2"/><circle cx="16" cy="13" r=".5"/><circle cx="18" cy="3" r=".5"/><circle cx="20" cy="21" r=".5"/><circle cx="20" cy="8" r=".5"/>',
  'sparkles': '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/><path d="M20 3v4"/><path d="M22 5h-4"/><path d="M4 17v2"/><path d="M5 18H3"/>',
  'cpu': '<rect width="16" height="16" x="4" y="4" rx="2"/><rect width="6" height="6" x="9" y="9" rx="1"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/>',
  'server': '<rect width="20" height="8" x="2" y="2" rx="2" ry="2"/><rect width="20" height="8" x="2" y="14" rx="2" ry="2"/><line x1="6" x2="6.01" y1="6" y2="6"/><line x1="6" x2="6.01" y1="18" y2="18"/>',
  'cloud': '<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>',
  'database': '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/>',
  'hard-drive': '<line x1="22" x2="2" y1="12" y2="12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><line x1="6" x2="6.01" y1="16" y2="16"/><line x1="10" x2="10.01" y1="16" y2="16"/>',
  'boxes': '<path d="M2.97 12.92A2 2 0 0 0 2 14.63v3.24a2 2 0 0 0 .97 1.71l3 1.8a2 2 0 0 0 2.06 0L12 19v-5.5l-5-3-4.03 2.42Z"/><path d="m7 16.5-4.74-2.85"/><path d="m7 16.5 5-3"/><path d="M7 16.5v5.17"/><path d="M12 13.5V19l3.97 2.38a2 2 0 0 0 2.06 0l3-1.8a2 2 0 0 0 .97-1.71v-3.24a2 2 0 0 0-.97-1.71L17 10.5l-5 3Z"/><path d="m17 16.5-5-3"/><path d="m17 16.5 4.74-2.85"/><path d="M17 16.5v5.17"/><path d="M7.97 4.42A2 2 0 0 0 7 6.13v4.37l5 3 5-3V6.13a2 2 0 0 0-.97-1.71l-3-1.8a2 2 0 0 0-2.06 0l-3 1.8Z"/><path d="M12 8 7.26 5.15"/><path d="m12 8 4.74-2.85"/><path d="M12 13.5V8"/>',
  'package': '<path d="M11 21.73a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73z"/><path d="M12 22V12"/><path d="m3.3 7 7.703 4.734a2 2 0 0 0 1.994 0L20.7 7"/><path d="m7.5 4.27 9 5.15"/>',
  'box': '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
  'file-text': '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
  'files': '<path d="M20 7h-3a2 2 0 0 1-2-2V2"/><path d="M9 18a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h7l4 4v10a2 2 0 0 1-2 2Z"/><path d="M3 7.6v12.8A1.6 1.6 0 0 0 4.6 22h9.8"/>',
  'book-open': '<path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>',
  'scroll-text': '<path d="M15 12h-5"/><path d="M15 8h-5"/><path d="M19 17V5a2 2 0 0 0-2-2H4"/><path d="M8 21h12a2 2 0 0 0 2-2v-1a1 1 0 0 0-1-1H11a1 1 0 0 0-1 1v1a2 2 0 1 1-4 0V5a2 2 0 1 0-4 0v2a1 1 0 0 0 1 1h3"/>',
  'notebook-pen': '<path d="M13.4 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7.4"/><path d="M2 6h4"/><path d="M2 10h4"/><path d="M2 14h4"/><path d="M2 18h4"/><path d="M21.378 5.626a1 1 0 1 0-3.004-3.004l-5.01 5.012a2 2 0 0 0-.506.854l-.837 2.87a.5.5 0 0 0 .62.62l2.87-.837a2 2 0 0 0 .854-.506z"/>',
  'search': '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  'eye': '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/>',
  'filter': '<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/>',
  'workflow': '<rect width="8" height="8" x="3" y="3" rx="2"/><path d="M7 11v4a2 2 0 0 0 2 2h4"/><rect width="8" height="8" x="13" y="13" rx="2"/>',
  'git-branch': '<line x1="6" x2="6" y1="3" y2="15"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/>',
  'git-fork': '<circle cx="12" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><circle cx="18" cy="6" r="3"/><path d="M18 9v2c0 .6-.4 1-1 1H7c-.6 0-1-.4-1-1V9"/><path d="M12 12v3"/>',
  'git-merge': '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M6 21V9a9 9 0 0 0 9 9"/>',
  'split': '<path d="M16 3h5v5"/><path d="M8 3H3v5"/><path d="M12 22v-8.3a4 4 0 0 0-1.172-2.872L3 3"/><path d="m15 9 6-6"/>',
  'route': '<circle cx="6" cy="19" r="3"/><path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15"/><circle cx="18" cy="5" r="3"/>',
  'network': '<rect x="16" y="16" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="9" y="2" width="6" height="6" rx="1"/><path d="M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3"/><path d="M12 12V8"/>',
  'layers': '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.830l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"/><path d="M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12"/><path d="M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17"/>',
  'layout-grid': '<rect width="7" height="7" x="3" y="3" rx="1"/><rect width="7" height="7" x="14" y="3" rx="1"/><rect width="7" height="7" x="14" y="14" rx="1"/><rect width="7" height="7" x="3" y="14" rx="1"/>',
  'layout-dashboard': '<rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/><rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/>',
  'wrench': '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
  'settings': '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>',
  'puzzle': '<path d="M15.39 4.39a1 1 0 0 0 1.68-.474 2.5 2.5 0 1 1 3.014 3.015 1 1 0 0 0-.474 1.68l1.683 1.682a2.414 2.414 0 0 1 0 3.414L19.61 15.39a1 1 0 0 1-1.68-.474 2.5 2.5 0 1 0-3.014 3.015 1 1 0 0 1 .474 1.68l-1.683 1.682a2.414 2.414 0 0 1-3.414 0L8.61 19.61a1 1 0 0 0-1.68.474 2.5 2.5 0 1 1-3.014-3.015 1 1 0 0 0 .474-1.68l-1.683-1.682a2.414 2.414 0 0 1 0-3.414L4.39 8.61a1 1 0 0 1 1.68.474 2.5 2.5 0 1 0 3.014-3.015 1 1 0 0 1-.474-1.68l1.683-1.682a2.414 2.414 0 0 1 3.414 0z"/>',
  'plug': '<path d="M12 22v-5"/><path d="M9 8V2"/><path d="M15 8V2"/><path d="M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8Z"/>',
  'zap': '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
  'shield-check': '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
  'shield-alert': '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="M12 8v4"/><path d="M12 16h.01"/>',
  'shield': '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
  'lock': '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
  'key-round': '<path d="M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z"/><circle cx="16.5" cy="7.5" r=".5" fill="currentColor"/>',
  'fingerprint': '<path d="M12 10a2 2 0 0 0-2 2c0 1.02-.1 2.51-.26 4"/><path d="M14 13.12c0 2.38 0 6.38-1 8.88"/><path d="M17.29 21.02c.12-.6.43-2.3.5-3.02"/><path d="M2 12a10 10 0 0 1 18-6"/><path d="M2 16h.01"/><path d="M21.8 16c.2-2 .131-5.354 0-6"/><path d="M5 19.5C5.5 18 6 15 6 12a6 6 0 0 1 .34-2"/><path d="M8.65 22c.21-.66.45-1.32.57-2"/><path d="M9 6.8a6 6 0 0 1 9 5.2v2"/>',
  'id-card': '<path d="M16 10h2"/><path d="M16 14h2"/><path d="M6.17 15a3 3 0 0 1 5.66 0"/><circle cx="9" cy="11" r="2"/><rect x="2" y="5" width="20" height="14" rx="2"/>',
  'hand': '<path d="M18 11V6a2 2 0 0 0-2-2a2 2 0 0 0-2 2"/><path d="M14 10V4a2 2 0 0 0-2-2a2 2 0 0 0-2 2v2"/><path d="M10 10.5V6a2 2 0 0 0-2-2a2 2 0 0 0-2 2v8"/><path d="M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15"/>',
  'clipboard-check': '<rect width="8" height="4" x="8" y="2" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
  'list-checks': '<path d="m3 17 2 2 4-4"/><path d="m3 7 2 2 4-4"/><path d="M13 6h8"/><path d="M13 12h8"/><path d="M13 18h8"/>',
  'circle-check': '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
  'circle-x': '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>',
  'triangle-alert': '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
  'info': '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
  'landmark': '<line x1="3" x2="21" y1="22" y2="22"/><line x1="6" x2="6" y1="18" y2="11"/><line x1="10" x2="10" y1="18" y2="11"/><line x1="14" x2="14" y1="18" y2="11"/><line x1="18" x2="18" y1="18" y2="11"/><polygon points="12 2 20 7 4 7"/>',
  'scale': '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
  'target': '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
  'flag': '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" x2="4" y1="22" y2="15"/>',
  'test-tube': '<path d="M14.5 2v17.5c0 1.4-1.1 2.5-2.5 2.5c-1.4 0-2.5-1.1-2.5-2.5V2"/><path d="M8.5 2h7"/><path d="M14.5 16h-5"/>',
  'gauge': '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
  'chart-bar': '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M7 16h8"/><path d="M7 11h12"/><path d="M7 6h3"/>',
  'chart-line': '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="m19 9-5 5-4-4-3 3"/>',
  'trending-up': '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
  'trending-down': '<polyline points="22 17 13.5 8.5 8.5 13.5 2 7"/><polyline points="16 17 22 17 22 11"/>',
  'activity': '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
  'bell': '<path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>',
  'siren': '<path d="M7 18v-6a5 5 0 1 1 10 0v6"/><path d="M5 21a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-1a2 2 0 0 0-2-2H7a2 2 0 0 0-2 2z"/><path d="M21 12h1"/><path d="M18.5 4.5 18 5"/><path d="M2 12h1"/><path d="M12 2v1"/><path d="m4.929 4.929.707.707"/><path d="M12 12v6"/>',
  'radio': '<path d="M4.9 19.1C1 15.2 1 8.8 4.9 4.9"/><path d="M7.8 16.2c-2.3-2.3-2.3-6.1 0-8.5"/><circle cx="12" cy="12" r="2"/><path d="M16.2 7.8c2.3 2.3 2.3 6.1 0 8.5"/><path d="M19.1 4.9C23 8.8 23 15.1 19.1 19"/>',
  'timer': '<line x1="10" x2="14" y1="2" y2="2"/><line x1="12" x2="15" y1="14" y2="11"/><circle cx="12" cy="14" r="8"/>',
  'clock': '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
  'hourglass': '<path d="M5 22h14"/><path d="M5 2h14"/><path d="M17 22v-4.172a2 2 0 0 0-.586-1.414L12 12l-4.414 4.414A2 2 0 0 0 7 17.828V22"/><path d="M7 2v4.172a2 2 0 0 0 .586 1.414L12 12l4.414-4.414A2 2 0 0 0 17 6.172V2"/>',
  'calendar': '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
  'pause': '<rect x="14" y="4" width="4" height="16" rx="1"/><rect x="6" y="4" width="4" height="16" rx="1"/>',
  'play': '<polygon points="6 3 20 12 6 21 6 3"/>',
  'repeat': '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/>',
  'refresh-cw': '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
  'rotate-ccw': '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
  'receipt': '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/><path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8"/><path d="M12 17.5v-11"/>',
  'dollar-sign': '<line x1="12" x2="12" y1="2" y2="22"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>',
  'credit-card': '<rect width="20" height="14" x="2" y="5" rx="2"/><line x1="2" x2="22" y1="10" y2="10"/>',
  'wallet': '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
  'message-square': '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  'messages-square': '<path d="M14 9a2 2 0 0 1-2 2H6l-4 4V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2z"/><path d="M18 9h2a2 2 0 0 1 2 2v11l-4-4h-6a2 2 0 0 1-2-2v-1"/>',
  'mail': '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
  'smartphone': '<rect width="14" height="20" x="5" y="2" rx="2" ry="2"/><path d="M12 18h.01"/>',
  'phone-call': '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.910a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/><path d="M14.05 2a9 9 0 0 1 8 7.94"/><path d="M14.05 6A5 5 0 0 1 18 10"/>',
  'headset': '<path d="M3 11h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-5Zm0 0a9 9 0 1 1 18 0m0 0v5a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3Z"/><path d="M21 16v2a4 4 0 0 1-4 4h-5"/>',
  'globe': '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/>',
  'link': '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
  'rocket': '<path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z"/><path d="m12 15-3-3a22 22 0 0 1 2-3.950A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z"/><path d="M9 12H4s.55-3.03 2-4c1.620-1.08 5 0 5 0"/><path d="M12 15v5s3.03-.55 4-2c1.08-1.62 0-5 0-5"/>',
  'circle-stop': '<circle cx="12" cy="12" r="10"/><rect x="9" y="9" width="6" height="6" rx="1"/>',
  'scissors': '<circle cx="6" cy="6" r="3"/><path d="M8.12 8.12 12 12"/><path d="M20 4 8.12 15.88"/><circle cx="6" cy="18" r="3"/><path d="M14.8 14.8 20 20"/>',
  'waves': '<path d="M2 6c.6.5 1.2 1 2.5 1C7 7 7 5 9.5 5c2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M2 12c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M2 18c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/>',
  'code': '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
  'terminal': '<polyline points="4 17 10 11 4 5"/><line x1="12" x2="20" y1="19" y2="19"/>',
  'container': '<path d="M22 7.7c0-.6-.4-1.2-.8-1.5l-6.3-3.9a1.72 1.72 0 0 0-1.7 0l-10.3 6c-.5.2-.9.8-.9 1.4v6.6c0 .5.4 1.2.8 1.5l6.3 3.9a1.72 1.72 0 0 0 1.7 0l10.3-6c.5-.3.9-1 .9-1.5Z"/><path d="M10 21.9V14L2.1 9.1"/><path d="m10 14 11.9-6.9"/><path d="M14 19.8v-8.1"/><path d="M18 17.5V9.4"/>',
  'cog': '<path d="M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16Z"/><path d="M12 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4Z"/><path d="M12 2v2"/><path d="M12 22v-2"/><path d="m17 20.66-1-1.73"/><path d="M11 10.27 7 3.34"/><path d="m20.66 17-1.73-1"/><path d="m3.34 7 1.73 1"/><path d="M14 12h8"/><path d="M2 12h2"/><path d="m20.66 7-1.73 1"/><path d="m3.34 17 1.73-1"/><path d="m17 3.34-1 1.73"/><path d="m11 13.73-4 6.93"/>',
  'lightbulb': '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
  'compass': '<path d="m16.24 7.76-1.804 5.411a2 2 0 0 1-1.265 1.265L7.76 16.24l1.804-5.411a2 2 0 0 1 1.265-1.265z"/><circle cx="12" cy="12" r="10"/>',
  'map': '<path d="M14.106 5.553a2 2 0 0 0 1.788 0l3.659-1.83A1 1 0 0 1 21 4.619v12.764a1 1 0 0 1-.553.894l-4.553 2.277a2 2 0 0 1-1.788 0l-4.212-2.106a2 2 0 0 0-1.788 0l-3.659 1.83A1 1 0 0 1 3 19.381V6.618a1 1 0 0 1 .553-.894l4.553-2.277a2 2 0 0 1 1.788 0z"/><path d="M15 5.764v15"/><path d="M9 3.236v15"/>',
  'arrow-right-left': '<path d="m16 3 4 4-4 4"/><path d="M20 7H4"/><path d="m8 21-4-4 4-4"/><path d="M4 17h16"/>',
  'send': '<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path d="m21.854 2.147-10.94 10.939"/>',
  'inbox': '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
  'upload': '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/>',
  'download': '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
  'share-2': '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" x2="15.42" y1="13.51" y2="17.49"/><line x1="15.41" x2="8.59" y1="6.51" y2="10.49"/>',
  'user-cog': '<circle cx="18" cy="15" r="3"/><circle cx="9" cy="7" r="4"/><path d="M10 15H6a4 4 0 0 0-4 4v2"/><path d="m21.7 16.4-.9-.3"/><path d="m15.2 13.9-.9-.3"/><path d="m16.6 18.7.3-.9"/><path d="m19.1 12.2.3-.9"/><path d="m19.6 18.7-.4-1"/><path d="m16.8 12.3-.4-1"/><path d="m14.3 16.6 1-.4"/><path d="m20.7 13.8 1-.4"/>',
  'store': '<path d="m2 7 4.41-4.41A2 2 0 0 1 7.83 2h8.34a2 2 0 0 1 1.42.59L22 7"/><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><path d="M15 22v-4a2 2 0 0 0-2-2h-2a2 2 0 0 0-2 2v4"/><path d="M2 7h20"/><path d="M22 7v3a2 2 0 0 1-2 2a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 16 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 12 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 8 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 4 12a2 2 0 0 1-2-2V7"/>',
  'truck': '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
};
```

## File 2: `deck_kit.js`

Save next to `lucide_icons.js`:

```javascript
// deck_kit.js: VZ deck format primitives (pptxgenjs). 1280x720 px stage, native editable shapes + lucide icons.
const pptxgen = require('pptxgenjs');
const fs = require('fs');
const path = require('path');
let sharp = null; try { sharp = require('sharp'); } catch (e) {} // optional: PNG icons; falls back to native SVG images
let BUNDLED = {}; try { BUNDLED = require('./lucide_icons'); } catch (e) {} // icon set shipped with the skill

const C = { CREAM: 'F6F0E2', WHITE: 'FFFFFF', BLACK: '000000', RED: 'EE001E', YEL: 'F8FF3C', LINE: 'E0D8C8', WARM: 'EDE5D3', GRAY: '55504A', MID: '8A8378' };
const FONT = 'Arial';
const I = v => +(v / 96).toFixed(4);            // px -> inches
const P = px => Math.round(px * 0.75 * 10) / 10; // px -> pt

function findIconDir(given) {
  const tries = [given, 'node_modules/lucide-static/icons', path.join(__dirname, 'node_modules/lucide-static/icons')].filter(Boolean);
  try { tries.push(path.join(path.dirname(require.resolve('lucide-static/package.json')), 'icons')); } catch (e) {}
  return tries.find(d => fs.existsSync(path.join(d, 'circle.svg')));
}

function createDeck({ title = 'Deck', author = 'VZ Enterprise Architecture', iconDir } = {}) {
  const pptx = new pptxgen();
  pptx.layout = 'LAYOUT_WIDE'; pptx.title = title; pptx.author = author;
  let pageNo = 0; const slides = []; const iconCache = {}; const missing = new Set();
  const ICONS = findIconDir(iconDir); // optional full lucide set from npm, used for names not in the bundle
  if (!Object.keys(BUNDLED).length && !ICONS) throw new Error('No icons: keep lucide_icons.js next to deck_kit.js (or npm i lucide-static)');
  const hasIcon = n => !!BUNDLED[n] || (!!ICONS && fs.existsSync(path.join(ICONS, `${n}.svg`)));
  const svgFor = n => BUNDLED[n]
    ? `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${BUNDLED[n]}</svg>`
    : fs.readFileSync(path.join(ICONS, `${n}.svg`), 'utf8');

  async function icon(name, color = C.BLACK) {
    const k = name + color; if (iconCache[k]) return iconCache[k];
    let svg = svgFor(name);
    svg = svg.replace(/currentColor/g, '#' + color).replace(/width="24"/, 'width="192"').replace(/height="24"/, 'height="192"').replace(/stroke-width="2"/, 'stroke-width="1.8"');
    if (!sharp) return (iconCache[k] = 'image/svg+xml;base64,' + Buffer.from(svg).toString('base64'));
    return (iconCache[k] = 'image/png;base64,' + (await sharp(Buffer.from(svg)).png().toBuffer()).toString('base64'));
  }
  const box = (s, x, y, w, h, o = {}) => s.addShape(o.round === false ? pptx.ShapeType.rect : pptx.ShapeType.roundRect, {
    x: I(x), y: I(y), w: I(w), h: I(h), rectRadius: o.r ?? 0.08, fill: { color: o.fill ?? C.WHITE },
    line: o.line === null ? { type: 'none' } : { color: o.line ?? C.LINE, width: o.lw ?? 1, dashType: o.dash ? 'dash' : 'solid' } });
  const txt = (s, t, x, y, w, h, o = {}) => s.addText(t, {
    x: I(x), y: I(y), w: I(w), h: I(h), fontFace: FONT, fontSize: P(o.size ?? 14), bold: !!o.bold, color: o.color ?? C.BLACK,
    align: o.align ?? 'left', valign: o.valign ?? 'top', margin: 0, lineSpacingMultiple: o.ls ?? 1.08, charSpacing: o.cs, italic: !!o.italic, fit: 'none', wrap: true });
  const card = (s, x, y, w, h, t, o = {}) => { box(s, x, y, w, h, o); txt(s, t, x + 6, y + 4, w - 12, h - 8, { size: o.size ?? 13, bold: o.bold ?? true, color: o.color ?? C.BLACK, align: 'center', valign: 'middle', ls: 1.0 }); };
  const chip = (s, x, y, w, h, t, o = {}) => { box(s, x, y, w, h, { fill: o.fill ?? C.BLACK, line: o.line ?? null, r: 0.5 }); txt(s, t, x, y, w, h, { size: o.size ?? 11, bold: true, color: o.color ?? C.WHITE, align: 'center', valign: 'middle', cs: o.cs ?? 0.5 }); };
  const arrow = (s, x1, y1, x2, y2, o = {}) => s.addShape(pptx.ShapeType.line, {
    x: I(Math.min(x1, x2)), y: I(Math.min(y1, y2)), w: I(Math.max(Math.abs(x2 - x1), 0.5)), h: I(Math.max(Math.abs(y2 - y1), 0.5)), flipH: x2 < x1, flipV: y2 < y1,
    line: { color: o.color ?? C.BLACK, width: o.w ?? 1.5, dashType: o.dash ? 'dash' : 'solid', endArrowType: o.head === false ? undefined : 'triangle', beginArrowType: o.both ? 'triangle' : undefined } });
  const line = (s, x1, y1, x2, y2, o = {}) => arrow(s, x1, y1, x2, y2, { ...o, head: false });
  const circle = (s, cx, cy, r, o = {}) => s.addShape(pptx.ShapeType.ellipse, { x: I(cx - r), y: I(cy - r), w: I(2 * r), h: I(2 * r), fill: { color: o.fill ?? C.WHITE }, line: o.line === null ? { type: 'none' } : { color: o.line ?? C.BLACK, width: o.lw ?? 1.25 } });

  // Icon in a ring. `name` may be a string or an array of fallbacks; the first existing name is used.
  // If none exists, a native initial-letter glyph is drawn and the name is reported by missingIcons().
  async function ico(s, name, cx, cy, size, o = {}) {
    const names = Array.isArray(name) ? name : [name];
    const found = names.find(hasIcon);
    if (o.disc !== false) circle(s, cx, cy, size * 0.82, { fill: o.fill ?? C.WHITE, line: o.ring ?? C.BLACK, lw: o.lw ?? 1.25 });
    if (!found) { names.forEach(n => missing.add(n)); txt(s, String(names[0])[0].toUpperCase(), cx - size / 2, cy - size / 2, size, size, { size: size * 0.6, bold: true, align: 'center', valign: 'middle', color: o.color ?? C.BLACK }); return; }
    s.addImage({ data: await icon(found, o.color ?? C.BLACK), x: I(cx - size / 2), y: I(cy - size / 2), w: I(size), h: I(size) });
  }
  // Card with an icon, a title and an optional body line. The standard building block for grids and flows.
  async function iconCard(s, x, y, w, h, iconName, title, body, o = {}) {
    box(s, x, y, w, h, { fill: o.fill ?? C.WHITE, line: o.line ?? C.BLACK, lw: o.lw ?? 1 });
    const isz = o.iconSize ?? 18;
    await ico(s, iconName, x + 14 + isz * 0.82, y + 14 + isz * 0.82, isz, { fill: o.iconFill ?? C.WHITE });
    const tx = x + 26 + isz * 1.64;
    txt(s, title, tx, y + 10, w - (tx - x) - 10, isz * 1.64 + 8, { size: o.titleSize ?? 14, bold: true, valign: 'middle' });
    if (body) txt(s, body, x + 14, y + 22 + isz * 1.64, w - 28, h - 30 - isz * 1.64, { size: o.bodySize ?? 12, color: o.bodyColor ?? C.GRAY });
  }
  // Icon step for flows: icon circle with a label (and optional sub-label) underneath.
  async function iconStep(s, cx, cy, iconName, label, sub, o = {}) {
    const size = o.size ?? 28;
    await ico(s, iconName, cx, cy, size, { fill: o.fill ?? C.WHITE, lw: 1.75 });
    txt(s, label, cx - 70, cy + size * 0.82 + 6, 140, 20, { size: o.labelSize ?? 14, bold: true, align: 'center' });
    if (sub) txt(s, sub, cx - 70, cy + size * 0.82 + 28, 140, 30, { size: 11, color: C.GRAY, align: 'center', italic: true });
  }
  // Slide frame: eyebrow, title, opening line, page number, optional notes.
  function frame(eyebrow, title, opening, notes) {
    const s = pptx.addSlide(); pageNo++; slides.push(s); s.background = { color: C.CREAM };
    txt(s, eyebrow.toUpperCase(), 48, 30, 700, 18, { size: 11, bold: true, color: C.RED, cs: 1.5 });
    txt(s, title, 48, 50, 1000, 44, { size: 32, bold: true });
    if (opening) txt(s, opening, 48, 96, 1100, 26, { size: 16, color: C.GRAY });
    txt(s, String(pageNo).padStart(2, '0'), 1192, 30, 40, 18, { size: 11, bold: true, color: C.MID, align: 'right' });
    if (notes) s.addNotes(notes);
    return s;
  }
  // Side panel with dynamic labels: sections = [{label, body, accent: 'yellow'|'red'|undefined}], 2-4 sections.
  function panel(s, sections, o = {}) {
    const x = o.x ?? 860, y = o.y ?? 140, w = o.w ?? 372, h = o.h ?? 470;
    box(s, x, y, w, h, { fill: C.WHITE, line: C.LINE });
    const bh = (h - 24) / sections.length;
    sections.forEach((sec, i) => {
      const by = y + 14 + i * bh, lw = Math.max(58, sec.label.length * 8 + 24);
      const hl = sec.accent === 'yellow', red = sec.accent === 'red';
      chip(s, x + 18, by, lw, 22, sec.label, { fill: hl ? C.YEL : red ? C.RED : C.BLACK, color: hl ? C.BLACK : C.WHITE, line: hl ? C.BLACK : null, size: 10.5 });
      txt(s, sec.body, x + 18, by + 30, w - 36, bh - 36, { size: o.size ?? 13.5, ls: 1.12 });
      if (i < sections.length - 1) line(s, x + 18, by + bh - 4, x + w - 18, by + bh - 4, { color: C.LINE, w: 1 });
    });
  }
  // Closing band.
  function closing(s, t, label = 'RULE') {
    box(s, 48, 632, 1184, 50, { fill: C.BLACK, line: null, r: 0.12 });
    const lw = Math.max(62, label.length * 9 + 20);
    chip(s, 62, 645, lw, 24, label, { fill: C.YEL, color: C.BLACK });
    txt(s, t, 76 + lw, 632, 1140 - lw, 50, { size: 16, bold: true, color: C.WHITE, valign: 'middle' });
  }
  const sources = (s, t) => txt(s, 'Sources: ' + t, 48, 690, 1184, 22, { size: 9.5, color: C.MID });
  const missingIcons = () => [...missing];
  const save = async file => { if (missing.size) console.warn('Missing icons (fix names):', [...missing].join(', ')); return pptx.writeFile({ fileName: file }); };
  return { pptx, C, I, P, box, txt, card, chip, arrow, line, circle, ico, iconCard, iconStep, hasIcon, frame, panel, closing, sources, save, missingIcons, slides, get pageNo() { return pageNo; } };
}
module.exports = { createDeck, C, iconNames: () => Object.keys(BUNDLED) };
```

Example (a flow of icon steps above a grid of icon cards, with a side panel). `ico`, `iconCard` and `iconStep` are async: always `await` them, and use `for` loops rather than `forEach`.

```javascript
const { createDeck, C } = require('./deck_kit');
(async () => {
  const d = createDeck({ title: 'Example' });
  const s = d.frame('Section 1', 'Claim-style title for the slide', 'One-line opening statement for the slide.');
  const steps = [['target', 'Define', 'what good looks like'], ['test-tube', 'Test', 'every change'], ['shield-check', 'Gate', 'before release'], ['activity', 'Watch', 'in production']];
  for (let i = 0; i < steps.length; i++) {
    await d.iconStep(s, 120 + i * 190, 200, ...steps[i], { fill: i === 0 ? C.YEL : C.WHITE });
    if (i < steps.length - 1) d.arrow(s, 150 + i * 190, 200, 280 + i * 190, 200);
  }
  const cards = [['users', 'People', 'Who is affected'], ['database', 'Data', 'What it touches'], ['key-round', 'Access', 'Whose identity'],
                 [['policy', 'scale'], 'Policy', 'Fallback name list'], ['rocket', 'Run', 'Where it runs'], ['bell', 'Alert', 'Who gets told']];
  for (let i = 0; i < cards.length; i++)
    await d.iconCard(s, 48 + (i % 3) * 262, 330 + Math.floor(i / 3) * 140, 250, 128, ...cards[i], { fill: i === 0 ? C.YEL : C.WHITE });
  d.panel(s, [{ label: 'WHY IT MATTERS', body: '...' }, { label: 'WATCH OUT', body: '...', accent: 'red' }]);
  d.closing(s, 'The one sentence to remember.');
  await d.save('Example.pptx');
  if (d.missingIcons().length) process.exitCode = 1;
})();
```

## File 3: `deck_graphics.js`

Save next to `deck_kit.js`. Call `const g = require('./deck_graphics')(d);` after `createDeck`. All `async` helpers must be awaited.

```javascript
// deck_graphics.js: infographic compositions for the VZ deck format. Requires deck_kit.js.
// Usage: const g = require('./deck_graphics')(d);  where d = createDeck(...)
const { C } = require('./deck_kit');
const LIGHT = 'D9D3C7';

module.exports = function graphics(d) {
  const T = d.pptx.ShapeType;
  const shp = (s, type, x, y, w, h, o = {}) => s.addShape(type, {
    x: d.I(x), y: d.I(y), w: d.I(w), h: d.I(h),
    fill: o.fill ? { color: o.fill } : { color: 'FFFFFF', transparency: 100 },
    line: o.line === null ? { type: 'none' } : { color: o.line ?? C.BLACK, width: o.lw ?? 1.25, dashType: o.dash ? 'dash' : 'solid' } });
  const label = (s, t, x, y, w = 700, color = C.MID) => d.txt(s, t, x, y, w, 16, { size: 11, bold: true, color, cs: 1.2 });
  const cw = t => t.length * 6.1 + 16;
  // Pill tag; returns its width. list form: tags(s, [[text, fill, color, line]], x, y)
  const tag = (s, t, x, y, fill = C.WARM, color = C.BLACK, line = null) => { const w = cw(t); d.chip(s, x, y, w, 18, t, { fill, color, size: 9.5, cs: 0.2, line }); return w; };
  const tags = (s, list, x, y) => { let tx = x; for (const [t, f, c, l] of list) tx += tag(s, t, tx, y, f, c ?? C.BLACK, l ?? null) + 5; return tx; };

  // ── Mini illustrations ───────────────────────────────────────────
  const win = (s, x, y, w, h, lines = [[0.6, C.MID], [0.85, C.LINE], [0.5, C.YEL], [0.75, C.LINE]]) => {
    d.box(s, x, y, w, h, { fill: C.WHITE, line: C.BLACK, lw: 1.25, r: 0.08 });
    d.box(s, x, y, w, 12, { fill: C.BLACK, line: null, r: 0.3 });
    [C.RED, C.YEL, C.WHITE].forEach((c, i) => d.circle(s, x + 9 + i * 9, y + 6, 2.6, { fill: c, line: null }));
    lines.forEach(([f, c], i) => { if (20 + i * 8 < h - 6) d.box(s, x + 10, y + 20 + i * 8, (w - 20) * f, 4, { fill: c, line: null, r: 0.5 }); });
  };
  const approvalWin = (s, x, y, w = 112, h = 66) => {
    win(s, x, y, w, h, [[0.8, C.LINE], [0.6, C.LINE]]);
    d.chip(s, x + 8, y + h - 24, 52, 18, 'Approve', { fill: C.YEL, color: C.BLACK, size: 9.5 });
    d.chip(s, x + 64, y + h - 24, 42, 18, 'Reject', { fill: C.RED, size: 9.5 });
  };
  const dashboard = (s, x, y, w = 92, h = 66) => {
    win(s, x, y, w, h, []);
    [18, 30, 22, 38, 28].forEach((v, i) => d.box(s, x + 10 + i * 11, y + h - 8 - v, 7, v, { fill: i === 3 ? C.YEL : i === 4 ? C.RED : C.BLACK, line: null, r: 0.02 }));
    d.circle(s, x + w - 18, y + 30, 11, { fill: C.YEL, line: C.BLACK, lw: 1 });
    d.line(s, x + w - 18, y + 30, x + w - 18, y + 19, { w: 1.25 });
    d.line(s, x + w - 18, y + 30, x + w - 8, y + 33, { w: 1.25 });
  };
  const lockKey = async (s, x, y) => {
    d.box(s, x, y, 84, 60, { fill: C.WHITE, line: C.BLACK, r: 0.12 });
    await d.ico(s, 'lock', x + 28, y + 30, 22, { disc: false });
    await d.ico(s, 'key-round', x + 58, y + 34, 13, { fill: C.YEL });
  };
  // Folder stack with up to 3 labelled icons on the front folder.
  const folders = async (s, x, y, items) => {
    d.box(s, x + 20, y, 140, 54, { fill: C.WHITE, line: C.BLACK, r: 0.08 });
    d.box(s, x + 10, y + 6, 140, 56, { fill: C.LINE, line: C.BLACK, r: 0.08 });
    d.box(s, x, y + 8, 46, 10, { fill: C.YEL, line: C.BLACK, r: 0.3 });
    d.box(s, x, y + 14, 140, 58, { fill: C.YEL, line: C.BLACK, r: 0.08 });
    for (let i = 0; i < items.length; i++) {
      await d.ico(s, items[i][0], x + 24 + i * 46, y + 36, 11, { lw: 1 });
      d.txt(s, items[i][1], x + 2 + i * 46, y + 51, 44, 14, { size: 10.5, bold: true, align: 'center' });
    }
  };
  // Thread timeline with a branch; last dot red.
  const timeline = (s, x, y, w, labels) => {
    d.arrow(s, x, y, x + w, y, { w: 1.5 });
    const step = (w - 20) / labels.length;
    labels.forEach((l, i) => {
      const px = x + 12 + i * step;
      d.circle(s, px, y, 5.5, { fill: i === labels.length - 1 ? C.RED : i % 2 ? C.YEL : C.WHITE, line: C.BLACK, lw: 1.25 });
      d.txt(s, l, px - 30, y - 24, 60, 14, { size: 10.5, color: C.GRAY, align: 'center' });
    });
    const bx = x + 12 + step * 0.5;
    d.line(s, bx, y, bx + 14, y + 22, { w: 1.25 });
    d.arrow(s, bx + 14, y + 22, bx + step * 1.4, y + 22, { w: 1.25 });
    d.circle(s, bx + step * 0.8, y + 22, 4.5, { fill: C.YEL, line: C.BLACK, lw: 1.25 });
  };
  // Small hub: yellow centre icon with up to 6 small spoke icons. spokes = [[icon, dx, dy]]
  const toolHub = async (s, cx, cy, center, spokes) => {
    for (const [, dx, dy] of spokes) d.line(s, cx, cy, cx + dx, cy + dy, { w: 1.25, color: C.MID });
    for (const [ic, dx, dy] of spokes) await d.ico(s, ic, cx + dx, cy + dy, 10, { lw: 1 });
    await d.ico(s, center, cx, cy, 18, { fill: C.YEL, lw: 1.75 });
  };
  // Fan-in: satellites with labels point into a black centre. sats = [[icon, title, sub, dx, dy, fill]]
  const fanIn = async (s, cx, cy, center, sats) => {
    for (const [, , , dx, dy] of sats) {
      const len = Math.hypot(dx, dy), ux = dx / len, uy = dy / len;
      d.arrow(s, cx + dx - ux * 18, cy + dy - uy * 18, cx + ux * 26, cy + uy * 26, { w: 1.5 });
    }
    for (const [ic, t, b, dx, dy, f] of sats) {
      await d.ico(s, ic, cx + dx, cy + dy, 16, { fill: f ?? C.WHITE, lw: 1.5 });
      const left = dx < 0, tx = left ? cx + dx - 172 : cx + dx + 22, al = left ? 'right' : 'left';
      d.txt(s, t, tx, cy + dy - 17, 150, 16, { size: 13, bold: true, align: al });
      d.txt(s, b, tx, cy + dy - 1, 150, 14, { size: 10.5, color: C.GRAY, align: al });
    }
    d.circle(s, cx, cy, 26, { fill: C.BLACK, line: C.BLACK });
    await d.ico(s, center, cx, cy, 26, { disc: false, color: C.YEL });
  };
  // Dashed note callout with a yellow icon (examples, tips).
  const note = async (s, x, y, w, ic, t, h = 62) => {
    d.box(s, x, y, w, h, { fill: C.WHITE, line: C.BLACK, dash: true, r: 0.12 });
    await d.ico(s, ic, x + 18, y + 18, 11, { fill: C.YEL });
    d.txt(s, t, x + 34, y + 6, w - 42, h - 10, { size: 10.5, italic: true, ls: 1.05 });
  };
  // Speech bubble with a red caption and an italic quote.
  const bubble = (s, x, y, w, h, caption, quote) => {
    shp(s, T.wedgeRoundRectCallout, x, y, w, h, { fill: C.WHITE, lw: 1.5 });
    d.txt(s, caption, x + 10, y + 5, w - 18, 14, { size: 10.5, bold: true, color: C.RED });
    d.txt(s, quote, x + 10, y + 21, w - 16, h - 28, { size: 11.5, italic: true, ls: 1.08 });
  };

  // ── Flow helpers (whiteboard map, spine, pipeline, panel and bus) ─
  // Quadratic curve as native custom geometry from (x1,y1) to (x2,y2) bending toward (cx,cy).
  // o: { color, w, dash, head:false } — head:false for swooshes/underlines.
  const curve = (s, x1, y1, cx, cy, x2, y2, o = {}) => {
    const xs = [x1, cx, x2], ys = [y1, cy, y2];
    const mx = Math.min(...xs), my = Math.min(...ys);
    const w = Math.max(Math.max(...xs) - mx, 1), h = Math.max(Math.max(...ys) - my, 1);
    s.addShape(T.custGeom, {
      x: d.I(mx), y: d.I(my), w: d.I(w), h: d.I(h),
      points: [{ x: d.I(x1 - mx), y: d.I(y1 - my), moveTo: true },
        { x: d.I(x2 - mx), y: d.I(y2 - my), curve: { type: 'quadratic', x1: d.I(cx - mx), y1: d.I(cy - my) } }],
      fill: { color: 'FFFFFF', transparency: 100 },
      line: { color: o.color ?? C.BLACK, width: o.w ?? 1.75, dashType: o.dash ? 'dash' : 'solid', endArrowType: o.head === false ? undefined : 'triangle' },
    });
  };
  // Underlined caps cluster heading (15 px bold, letter-spaced). Width estimate t.length*11 avoids wrapping.
  const head = (s, t, x, y, color = C.RED, w) => {
    const tw = w ?? t.length * 11 + 6;
    d.txt(s, t, x, y, tw + 20, 20, { size: 15, bold: true, color, cs: 1.2 });
    d.line(s, x, y + 24, x + tw, y + 24, { color, w: 1.75 });
  };
  // Simple bullet list, one 12.5 px line per item.
  const bullets = (s, items, x, y, w, color = C.BLACK, step = 20) =>
    items.forEach((t, i) => d.txt(s, '•  ' + t, x, y + i * step, w, 18, { size: 12.5, color }));
  // Whiteboard: white board with a thick black frame, marker tray, eraser and red/yellow markers.
  const board = (s, x = 48, y = 140, w = 1184, h = 452) => {
    d.box(s, x, y, w, h, { fill: C.WHITE, line: C.BLACK, lw: 3, r: 0.03 });
    d.box(s, x + 72, y + h, w - 144, 8, { fill: C.MID, line: null, r: 0.5 });
    d.box(s, x + 102, y + h - 14, 74, 18, { fill: C.BLACK, line: null, r: 0.2 });
    d.box(s, x + w - 272, y + h - 9, 96, 11, { fill: C.RED, line: C.BLACK, lw: 0.75, r: 0.5 });
    d.box(s, x + w - 166, y + h - 9, 96, 11, { fill: C.YEL, line: C.BLACK, lw: 0.75, r: 0.5 });
  };
  // Thick bus: stubs [[x1, y]] run right to the trunk at trunkX; branches [[y, x2]] leave the trunk.
  const bus = (s, stubs, trunkX, branches, o = {}) => {
    const bw = o.w ?? 9, col = o.color ?? C.BLACK;
    const ys = [...stubs.map(v => v[1]), ...branches.map(v => v[0])];
    for (const [x1, y] of stubs) d.line(s, x1, y, trunkX, y, { w: bw, color: col });
    d.line(s, trunkX, Math.min(...ys), trunkX, Math.max(...ys), { w: bw, color: col });
    for (const [y, x2] of branches) d.line(s, trunkX, y, x2, y, { w: bw, color: col });
  };

  // ── Composition 1: layered architecture ──────────────────────────
  // Five bands, y = 140 + i*95, h = 89; last band black. Content area x 226 to 1220.
  const BANDS = [140, 235, 330, 425, 520], BH = 89;
  const layer = (s, i, lbl, sub, fill) => {
    const y = BANDS[i], dark = fill === C.BLACK;
    d.box(s, 48, y, 1184, BH, { fill, line: dark ? null : C.LINE, r: 0.12 });
    d.txt(s, lbl, 62, y + 12, 150, 30, { size: 11, bold: true, color: dark ? C.YEL : C.RED, cs: 1.0, ls: 1.0 });
    d.txt(s, sub, 62, y + 44, 146, 40, { size: 10.5, italic: true, color: dark ? LIGHT : C.GRAY, ls: 1.0 });
    d.line(s, 214, y + 14, 214, y + BH - 14, { color: dark ? C.GRAY : C.LINE, w: 1 });
    return y;
  };
  // Title + body beside a graphic inside a band.
  const item = (s, x, y, w, t, b, dark = false, align = 'left') => {
    d.txt(s, t, x, y, w, 18, { size: 13.5, bold: true, color: dark ? C.WHITE : C.BLACK, align });
    d.txt(s, b, x, y + 19, w, 48, { size: 10.5, color: dark ? LIGHT : C.GRAY, align, ls: 1.05 });
  };
  const darkItem = async (s, x, y, ic, t, b, fill = C.WHITE, w = 190) => {
    await d.ico(s, ic, x + 18, y + 40, 16, { fill });
    item(s, x + 42, y + 12, w, t, b, true);
  };

  // ── Composition 2: anatomy (exploded view) ───────────────────────
  // A black core with 5 callouts on each side wired by leader lines. Region x 48 to 720, y 164 to 484.
  // left/right = [[icon, title, body, fill]]; core = { icon, title, sub }.
  const anatomy = async (s, { left, right, core, x = 48, y = 164 }) => {
    const card = async (cx, cy, [ic, t, b, f]) => {
      d.box(s, cx, cy, 204, 56, { fill: f ?? C.WHITE, line: C.BLACK, r: 0.08 });
      await d.ico(s, ic, cx + 20, cy + 28, 13, { fill: C.WHITE });
      d.txt(s, t, cx + 40, cy + 6, 158, 16, { size: 12.5, bold: true });
      d.txt(s, b, cx + 40, cy + 23, 160, 30, { size: 10.5, color: C.GRAY, ls: 1.02 });
    };
    const lx = x, rx = x + 468, kx = x + 256, kw = 160;
    for (let i = 0; i < 5; i++) {
      const cy = y + i * 64 + 28, ky = y + 110 + i * 20;
      for (const [a, b] of [[lx + 204, kx], [rx, kx + kw]]) {
        d.line(s, a, cy, b, ky, { w: 1.5 });
        d.circle(s, a, cy, 3.5, { fill: C.BLACK, line: C.BLACK });
        d.circle(s, b, ky, 3.5, { fill: C.BLACK, line: C.BLACK });
      }
    }
    for (let i = 0; i < left.length; i++) await card(lx, y + i * 64, left[i]);
    for (let i = 0; i < right.length; i++) await card(rx, y + i * 64, right[i]);
    d.box(s, kx, y + 98, kw, 106, { fill: C.BLACK, line: C.BLACK, r: 0.1 });
    await d.ico(s, core.icon, kx + kw / 2, y + 128, 30, { disc: false, color: C.YEL });
    d.txt(s, core.title, kx, y + 152, kw, 16, { size: 12.5, bold: true, color: C.WHITE, align: 'center', cs: 1 });
    d.txt(s, core.sub, kx, y + 170, kw, 16, { size: 10.5, color: LIGHT, align: 'center' });
    return { coreX: kx, coreW: kw, top: y, below: y + 212 }; // bubble above core at y-4; captions/chips below
  };

  // ── Composition 3: persona pyramid ───────────────────────────────
  // rows top→bottom (narrow→wide): { icon, name, inIcon, in, outIcon, out, fill, ring }
  // Region x 748 to 1232 by default. Each row: side icon, trapezoid layer, dotted lead, IN → OUT.
  const pyramid = async (s, rows, { x = 748, y = 164, w = 484, rowH = 51, top = 112, grow = 26 } = {}) => {
    const pcx = x + 136, inX = x + 270, outX = x + 372;
    d.txt(s, 'IN', inX - 6, y - 6, 60, 12, { size: 9.5, bold: true, color: C.MID });
    d.txt(s, 'OUT', outX - 8, y - 6, 60, 12, { size: 9.5, bold: true, color: C.MID });
    for (let i = 0; i < rows.length; i++) {
      const r = rows[i], ry = y + i * rowH, ww = top + i * grow, f = r.fill ?? C.WHITE, dark = f === C.BLACK;
      shp(s, T.trapezoid, pcx - ww / 2, ry, ww, rowH - 3, { fill: f, line: r.ring ?? C.BLACK, lw: 1.25 });
      d.txt(s, r.name, pcx - ww / 2 + 8, ry, ww - 16, rowH - 3, { size: 11.5, bold: true, color: dark ? C.WHITE : C.BLACK, align: 'center', valign: 'middle' });
      await d.ico(s, r.icon, x + 18, ry + 24, 13, { fill: f, color: dark ? C.WHITE : C.BLACK, lw: 1.25 });
      d.line(s, pcx + ww / 2 - 6, ry + 24, inX - 14, ry + 24, { color: C.MID, w: 1, dash: true });
      await d.ico(s, r.inIcon, inX, ry + 24, 9, { lw: 1 });
      d.txt(s, r.in, inX + 14, ry + 8, outX - inX - 42, 32, { size: 10.5, color: C.GRAY, valign: 'middle', ls: 1.0 });
      d.arrow(s, outX - 26, ry + 24, outX - 14, ry + 24, { w: 1.25 });
      await d.ico(s, r.outIcon, outX, ry + 24, 9, { fill: C.YEL, lw: 1 });
      d.txt(s, r.out, outX + 14, ry + 8, x + w - outX - 14, 32, { size: 10.5, bold: true, valign: 'middle', ls: 1.0 });
    }
    return y + rows.length * rowH;
  };

  // ── Strips and timelines ─────────────────────────────────────────
  // Black pill strip: yellow label chip then icon+text items.
  const strip = async (s, x, y, w, lab, items) => {
    d.box(s, x, y, w, 26, { fill: C.BLACK, line: null, r: 0.4 });
    const lw = lab.length * 7.4 + 22;
    d.chip(s, x + 6, y + 4, lw, 18, lab, { fill: C.YEL, color: C.BLACK, size: 9.5 });
    const step = (w - lw - 20) / items.length;
    for (let i = 0; i < items.length; i++) {
      const ix = x + lw + 14 + i * step;
      await d.ico(s, items[i][0], ix + 9, y + 13, 9);
      d.txt(s, items[i][1], ix + 22, y, step - 24, 26, { size: 10.5, bold: true, color: C.WHITE, valign: 'middle' });
    }
  };
  // Row of small icon + bold label benefits, packed left to right.
  const benefits = async (s, x, y, items) => {
    let bx = x;
    for (let i = 0; i < items.length; i++) {
      const w = items[i][1].length * 6.0 + 28;
      await d.ico(s, items[i][0], bx + 10, y + 10, 10, { fill: i === 0 ? C.YEL : C.WHITE, lw: 1 });
      d.txt(s, items[i][1], bx + 24, y, w - 20, 20, { size: 10.5, bold: true, valign: 'middle' });
      bx += w + 6;
    }
  };
  // Day-in-the-life timeline: events = [[time, title, body, tagList]] across x 48 to 1232.
  const dayline = (s, y, events, title) => {
    if (title) label(s, title, 48, y - 28, 700);
    d.line(s, 48, y, 1232, y, { w: 2 });
    const cwid = (1184 - (events.length - 1) * 8) / events.length;
    events.forEach(([tm, t, b, tg], i) => {
      const x = 48 + i * (cwid + 8);
      d.chip(s, x + 10, y - 9, 54, 18, tm, { fill: C.BLACK, color: C.YEL, size: 10.5 });
      d.box(s, x, y + 14, cwid, 82, { fill: C.WHITE, line: C.BLACK, r: 0.08 });
      d.txt(s, t, x + 12, y + 18, cwid - 24, 16, { size: 12.5, bold: true });
      d.txt(s, b, x + 12, y + 35, cwid - 24, 38, { size: 10.5, color: C.GRAY, ls: 1.05 });
      tags(s, tg, x + 12, y + 74);
    });
  };

  return { T, LIGHT, shp, label, tag, tags, win, approvalWin, dashboard, lockKey, folders, timeline, toolHub, fanIn, note, bubble,
    curve, head, bullets, board, bus,
    BANDS, BH, layer, item, darkItem, anatomy, pyramid, strip, benefits, dayline };
};
```

Example: a split board (anatomy + persona pyramid + day timeline) and a layered architecture slide.

```javascript
const { createDeck, C } = require('./deck_kit');
(async () => {
  const d = createDeck({ title: 'Graphics example' });
  const g = require('./deck_graphics')(d);

  // Split board
  const s = d.frame('Platform · Low code', 'Low code: anyone builds; the catalog sets the limits',
    'Plain language becomes an agent; every action runs through MCP tools, skills and admin policy.');
  g.label(s, 'ANATOMY OF AN AGENT: IT CAN ONLY DO WHAT IS PLUGGED IN', 48, 140, 680, C.RED);
  const a = await g.anatomy(s, {
    left: [['plug', 'MCP tools', 'remote MCP + built-in apps', C.YEL], ['book-open', 'Skills', 'workspace-wide or private', C.YEL],
      ['git-fork', 'Subagents', 'own prompt, tools, model'], ['container', 'Computer', 'sandbox per thread'], ['database', 'Memory', 'thread + job memory']],
    right: [['cpu', 'Model', 'any provider'], ['calendar', 'Triggers', 'schedules and events'], ['messages-square', 'Channels', 'own Slack bot'],
      ['hand', 'Approvals', 'Ask tools pause'], ['key-round', 'Identity', 'shared or per user']],
    core: { icon: 'bot', title: 'AGENT', sub: 'instructions + model' } });
  g.bubble(s, a.coreX - 4, 160, 168, 80, 'Plain-language request', '“Every day at 7, summarise P1 tickets.”');
  d.chip(s, a.coreX + 10, a.below + 10, 140, 22, 'NO TOOL = NO ACCESS', { fill: C.RED, size: 10 });
  g.label(s, 'FIVE PERSONAS: FROM USING AGENTS TO BUILDING THEM', 748, 140, 484, C.RED);
  await g.pyramid(s, [
    { icon: 'terminal', name: 'Pro-code devs', inIcon: 'lightbulb', in: 'an idea to test', outIcon: 'rocket', out: 'prototype, then high code', fill: C.BLACK },
    { icon: 'user-cog', name: 'Citizen devs', inIcon: 'workflow', in: 'a workflow in words', outIcon: 'bot', out: 'team agents, insight flows', fill: C.YEL },
    { icon: 'users', name: 'Knowledge', inIcon: 'files', in: 'research, drafts', outIcon: 'file-text', out: 'briefs, reports, own agents', fill: C.WARM },
    { icon: 'landmark', name: 'Executives', inIcon: 'chart-line', in: 'KPIs + a question', outIcon: 'scale', out: 'decision brief, scenarios', ring: C.RED },
    { icon: 'headset', name: 'Frontline', inIcon: 'smartphone', in: 'an on-the-job ask', outIcon: 'wrench', out: 'guided fix, next action' },
  ]);
  await g.strip(s, 748, 424, 484, 'SHARE ONCE', [['files', 'Clone: own copy'], ['play', 'Run: use as is'], ['notebook-pen', 'Edit: co-own']]);
  await g.benefits(s, 748, 456, [['zap', 'built in minutes'], ['shield-check', 'governed by default'], ['refresh-cw', 'reusable'], ['trending-up', 'path to high code']]);
  g.dayline(s, 516, [
    ['07:00', 'NOC morning brief', 'Schedule fires; reads P1s via MCP, posts to Slack.', [['shared', C.BLACK, C.WHITE], ['MCP', C.YEL]]],
    ['10:30', 'Account prep', 'Reads CRM as the account manager; drafts a one-pager.', [['per user', C.WHITE, C.BLACK, C.BLACK], ['chat']]],
    ['14:00', 'Cell-site KPIs', 'Sandbox charts trends and flags outlier sites.', [['computer'], ['subagent']]],
    ['16:45', '@StoreHelp', 'Drafts a reply in the thread, waits for Approve.', [['Slack bot'], ['approve', C.RED, C.WHITE]]],
  ], 'A DAY IN A TELECOM ORG (ILLUSTRATIVE)');
  d.closing(s, 'Five personas, one governed platform.', 'TAKEAWAY');

  // Layered architecture
  const s2 = d.frame('Platform · Low code', 'Architecture: from trigger to action', 'Read top to bottom: what starts it, what it is, what it can touch, what it remembers, who governs it.');
  let y = g.layer(s2, 0, 'TRIGGERS', 'how work reaches the agent', C.WHITE);
  await g.note(s2, 226, y + 14, 196, 'messages-square', 'Each agent is its own Slack bot.');
  await g.fanIn(s2, 720, y + 46, 'bot', [['messages-square', 'Chat', 'UI, Slack, Teams', -90, -22, C.YEL], ['mail', 'Email', 'Gmail, Outlook', -130, 22], ['send', 'Webhook', 'a POST starts a run', 90, -22], ['calendar', 'Schedule', 'cron', 130, 22]]);
  y = g.layer(s2, 1, 'AGENT CORE', 'logic and identity', C.WARM);
  g.win(s2, 228, y + 12, 118, 64); g.item(s2, 358, y + 12, 200, 'Instructions', 'role, rules, output format');
  await g.lockKey(s2, 868, y + 14); g.item(s2, 964, y + 12, 256, 'Agent identity', 'shared or per user, set once');
  y = g.layer(s2, 2, 'ACTION LAYER', 'no tool, no access', C.WHITE);
  await g.toolHub(s2, 296, y + 44, 'plug', [['mail', -58, -24], ['calendar', -58, 24], ['code', 0, -34], ['database', 0, 34], ['globe', 58, -24], ['messages-square', 58, 24]]);
  g.item(s2, 372, y + 12, 176, 'MCP tools', 'admin-approved, Auto or Ask');
  g.approvalWin(s2, 984, y + 12); g.item(s2, 1106, y + 12, 116, 'Approvals', 'Ask tools wait for a yes');
  y = g.layer(s2, 3, 'PERSISTENCE', 'what it remembers', C.WARM);
  await g.folders(s2, 228, y + 10, [['file-text', 'facts'], ['user-cog', 'prefs'], ['notebook-pen', 'updates']]);
  g.timeline(s2, 624, y + 50, 196, ['Mon', 'Tue', 'Wed', 'Thu']);
  y = g.layer(s2, 4, 'GOVERNANCE', 'who controls it', C.BLACK);
  await g.darkItem(s2, 220, y, 'shield-check', 'Governed', 'ABAC, RBAC, sharing', C.YEL);
  g.dashboard(s2, 944, y + 12); g.item(s2, 1046, y + 12, 176, 'Every run traced', 'who acted, for whom', true);
  d.closing(s2, 'Triggers in, governed actions out.', 'TAKEAWAY');

  await d.save('Example.pptx');
  if (d.missingIcons().length) process.exitCode = 1;
})();
```

In a real slide, fill every band: two to four illustrated items per band, plus a domain-example `g.note` where a band has room.

Example: the four flow compositions (one flow, four slides). Coordinates are the ones that rendered cleanly.

```javascript
// A. Whiteboard map
const sA = d.frame('Flow · Map', 'The whole flow on one board', 'Start at the centre and follow the arrows out.');
g.board(sA);
await d.ico(sA, 'bot', 640, 238, 36, { fill: C.YEL, lw: 2 });
d.txt(sA, 'Per-user', 480, 276, 320, 50, { size: 44, bold: true, align: 'center' });
d.txt(sA, 'token flow', 480, 326, 320, 50, { size: 44, bold: true, align: 'center' });
g.curve(sA, 500, 392, 640, 410, 780, 388, { color: C.RED, w: 3, head: false });   // swoosh under the hero
g.head(sA, 'REQUEST', 80, 156);                                                    // left clusters: red headings
g.bullets(sA, ['one run per user', 'same graph, identity per run'], 80, 242, 300);
g.head(sA, 'TOKEN VAULT', 860, 156, C.BLACK);                                      // right clusters: black headings
g.curve(sA, 560, 250, 520, 240, 470, 238, { dash: true });                         // hero -> cluster connectors
g.curve(sA, 720, 250, 780, 220, 850, 230);
g.curve(sA, 560, 410, 520, 470, 600, 500, { color: C.RED, dash: true });          // red only for the failure path

// B. Spine: rows at y = 140 + i*92 (h 86); spine x 340; illustration card x 58..308
const sB = d.frame('Flow · Spine', 'Five checkpoints from request to result', 'Each checkpoint passes the run down or stops it.');
// for each row: d.box(48, y, 1184, 86, alternating WHITE/WARM); d.box(58, y+8, 250, 70, white, black line);
// d.line(308, y+43, 328, y+43); label at x 372 (11 px caps, MID or RED); claim at x 372 y+26 (20 px bold); body y+54 (13 px gray)
// spine: d.line(340, 160, 340, lastDotY, { w: 2 }); arrowheads d.arrow(340, dotY+40, 340, dotY+52); dots d.circle(340, dotY, 11, ...)

// C. Pipeline: 4 cards w 262 from y 148 (h 240), red arrows between, deciding card WARM with yellow icon disc;
// d.arrow down from the deciding card to a red bar d.box(200, 422, 880, 52, { fill: C.RED, line: null, r: 0.25 }) with white text;
// three WARM notes d.box(x, 504, 380, 64) with red bold text and red-ringed icons.

// D. Panel and bus: left panels x 48..748 (y 160..374 and 408..612, WARM), right column x 868..1232 (WARM) with three outcome boxes;
g.bus(sD, [[748, 267], [748, 510]], 808, [[240, 884], [384, 884], [528, 884]]);
```

## Fit rules

- Give text boxes 10 to 15% slack; at 11 to 13 px, assume about 6.5 px per character.
- Minimum body text 10.5 px. If text overflows, shorten it before shrinking it.
- Keep arrows clear of labels and icon discs; route around text or move the label.
- Arrows are native lines, not attached connectors.
- Leave at least 8 px between an icon disc and adjacent text.
- Layered bands: one title of at most about 22 characters and a body of at most about 90 characters per `g.item`; the label column (x 62 to 210) takes at most two words of caps label and a short italic subline.
- Anatomy callouts: title one or two words, body at most about 45 characters. Pyramid and badge IN/OUT text: at most about 28 characters, two short lines.
- Tag pills: one to two words each; at most four per row.
- Bold letter-spaced caps headings need about 11 px per character (not 6.5); `g.head` uses that estimate so headings like WORKSPACE MCP stay on one line.
- Whiteboard map: keep clusters outside the hero box (x 480 to 800, y 220 to 410) and keep every curve's arrowhead clear of cluster text; at most six clusters.
- Spine rows: claim at most about 45 characters, body one line of at most about 110 characters.

## Layout check

First confirm the build printed no `Missing icons` warning. Then count icons per slide:

```bash
python3 -c "
from pptx import Presentation
for i,s in enumerate(Presentation('Deck.pptx').slides,1):
    n=sum(1 for sh in s.shapes if sh.shape_type==13)
    print(f'slide {i}: {n} icons', '' if n>=3 else '<- check: content slides need 3+')
"
```

A content slide with 0 icons fails the format; add icons and rebuild. Then render and inspect every slide:

```bash
soffice --headless --convert-to pdf --outdir r Deck.pptx
pdftoppm -r 96 -png r/Deck.pdf r/f
```

Look at each slide at full size for overflow, overlaps, missing or letter-glyph icons, opening lines wrapping into the body, headings wrapping onto a second line, and labels crossed by arrows or curves. Also check the creative-direction rules: no empty region in the body (a band of empty cream between tiers counts), no visual device used twice on one slide, and no region that has become a table of text. Fix and re-render the slides you changed.