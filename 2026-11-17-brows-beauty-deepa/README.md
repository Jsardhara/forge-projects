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
| `src/site.config.ts` | The only file you edit. Brand, copy, colours, contact, sections. |
| `src/lib/site-types.ts` | The shape of that config (TypeScript will tell you if you mistype a key). |
| `src/lib/validate.ts` | Load-time checks. Runs on every build; a bad config fails the build. |
| `src/components/*` | Layout. They read from the config and contain no business copy. |
| `public/images/` | Gallery images. Drop real photos here and point `gallery.items` at them. |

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
