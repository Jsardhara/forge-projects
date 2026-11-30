# One-shot site template

A Next.js 16 + Tailwind 4 + Base UI local-business landing page where **every
word, colour and contact detail comes from one file**:

```
src/site.config.ts
```

You should never need to open a component to change the site.

## Where things live

| Path | What it is |
|---|---|
| `src/site.config.ts` | The only file you edit. Brand, copy, colours, contact, sections, trade. |
| `src/lib/site-types.ts` | The shape of that config (TypeScript will tell you if you mistype a key). |
| `src/lib/validate.ts` | Load-time checks. Runs on every build; a bad config fails the build. |
| `src/components/*` | Layout. They read from the config and contain no business copy. |
| `src/components/trades/` | One page per business type; `app/page.tsx` dispatches on `site.trade`. |
| `public/images/` | Gallery images. Drop real photos here and point `gallery.items` at them. |
| `briefs/demo-*.json` | Demo briefs, one per trade, with `"demo": true` and placeholder-safe data. |

## Business types (trades)

The brief picks a trade with `"trade"`; each one is a different page, not a
different logo:

| `trade` | Palette / type | Page is built around |
|---|---|---|
| `salon` (default) | rose, Playfair | services, gallery, booking |
| `auto_repair` | graphite + amber, Space Grotesk | price ranges, hours, call/tow, map |
| `landscaping` | grove green, Fraunces | before/after pairs, service areas, seasons |
| `barber` | near-black + brass, Bebas | booking-first hero, cut menu, walk-ins |
| `cleaning` | aqua, Manrope | packages, checklist, trust badges, quote form |
| `plumbing` | navy + signal orange, Manrope | emergency call, service area, licence/insurance |

A trade page renders a labelled **slot** wherever the owner has not supplied a
fact (a price, a licence, a tow number). Nothing is invented: the same gaps are
listed in `ASK_OWNER.md` for the operator to ask about.

## Demo builds

```bash
python3 ../../scripts/build_demo_sites.py \
  --out /tmp/demo-builds --hardlink-modules    # builds + verifies every demo brief
```

Demo briefs set `"demo": true`, which renders a fixed DEMO banner; their phone
number is `(000) 000-0000`, which is not dialable on purpose.

## Everyday edits

```bash
# change copy / colours / sections
$EDITOR src/site.config.ts

# rebuild (validation runs first — a bad config stops the build)
npm run build

# deploy a preview
vercel deploy            # production is a deliberate, separate step
```

## Rules the config enforces

- `slug` must be lowercase kebab-case.
- `contact.phoneHref` must be digits with an optional leading `+`.
- Every colour must be a hex or `oklch()` value.
- Every `gallery.items[].src` must exist under `public/` — a missing image
  fails the build rather than shipping a broken tile.
- `trade` must be one of the six keys above; a trade with no `tradeData` warns.
- `tradeData` may not contain lorem ipsum / TODO / XXX copy.
- Every `tradeData.beforeAfter` image must exist under `public/`.
- Enabling `sections.services` / `about` / `gallery` with empty content fails
  the build.

## Turning sections off

```ts
sections: {
  hero: true,
  services: true,
  about: true,
  gallery: false,   // hidden from the page and from the nav
  reviews: false,
  contact: true,
},
```

## Swapping placeholder images

`scripts/gen_placeholders.py` writes the six placeholder PNGs in
`public/images/`. Replace them with real photos of any format, then update
`gallery.items` to match the new filenames.

## Creating a site from scratch

The template is normally used by `~/code/jarmes/scripts/oneshot_site.sh`, which
takes a JSON brief (`BRIEF.example.json` shows every field) and produces a
built, deployed site in one command. See the `oneshot-site` skill.
