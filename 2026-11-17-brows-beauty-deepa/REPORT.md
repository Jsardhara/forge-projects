# Brows & Beauty by Deepa — preview build report

- Date: 2026-11-17
- Card: kanban `t_c2485eba` (Money M1)
- Preview (unlisted, `noindex`): https://2026-11-17-brows-beauty-deepa.vercel.app
  (the per-deployment URL `…-6t46yfgsz-jyot-s-projects.vercel.app` is walled by the
  account's Deployment Protection — open the stable alias, which is not)
- Project: `/home/jyot/hermes-projects/forge-projects-repo/2026-11-17-brows-beauty-deepa`
- Brief: `~/code/jarmes/plans/briefs/2026-11-17-brows-beauty-deepa.json`
- Template commit: `6c751df8` in `~/code/jarmes` (local only, not pushed)

## What was verified (artifacts, not claims)

| Check | Where | Result |
|---|---|---|
| Preview returns 200 with the real title | `preview-verify.json` | PASS |
| `verify_site.py` on the preview URL | `preview-verify.json` | 12/12 PASS, 0 required failures |
| `verify_site.py` on the built artifact | `local-verify.json` | 12/12 PASS |
| `grep -E '555-\|Lorem'` in built HTML and in live HTML | this page, below | no matches |
| Photo slot present in the built page | `evidence/*about*` | PASS (`data-testid="photo-slot"`) |
| `tel:` links when no phone is known | live HTML | 0 — no invented number anywhere |
| Two-sentence rule / no deploy to production | this card | production NOT deployed |

Screenshots: `evidence/` (desktop 1440 and phone 390 — hero, about photo slot, gallery, contact).

## What changed in the pipeline

The template used to require a phone number, so every brief fell back to
`(XXX) XXX-XXXX` and the example brief carried `(610) 555-0123`. Both are now gone:

- **Phone is optional** through brief → `site.config.ts` → hero / navbar / contact /
  footer / JSON-LD. No number means no phone row, no call icon, no `tel:` link.
- **Photo slot**: the About section renders a dashed slot ("Your photo here") until a
  real photo is supplied; then it renders the photo. Never a stock face.
- **Booking action**: resolves `bookingUrl` → `tel:` → `#contact`, so the button always
  goes somewhere real. Today it is "Book an Appointment" → the booking section.
- **`ASK_OWNER.md`** is generated into every project and printed by the build — the
  list below is that file, verbatim.
- **Build guard**: `oneshot_site.sh` now fails if a `555-` number or lorem ipsum reaches
  the built HTML.

## Facts still needed (ask Deepa / Jyot)

- [ ] Phone number — the site shows no number and no call button until one is given
- [ ] Price for each service
- [ ] Walk-ins or appointment only?
- [ ] Booking link (Square, Vagaro, Fresha)?
- [ ] 5–8 photos of real work
- [ ] Certifications worth naming
- [ ] Email address for booking requests
- [ ] Street address — or confirm the town is enough to share
- [ ] Opening hours (days and times)
- [ ] A photo of you or the studio (one good one is enough)
- [ ] Confirm the service list is current (six services carried over from the 2026-06 brief)
- [ ] Confirm the studio is still in Wyomissing, PA

## Not done on purpose

- Production promotion (T3 — Jyot's confirm).
- Any contact with Deepa or anyone else; no outreach drafted.
- A real photo: the slot is empty because inventing one would misrepresent her work.

## Rebuild

```
cd ~/code/jarmes
bash scripts/oneshot_site.sh --brief plans/briefs/2026-11-17-brows-beauty-deepa.json --force --skip-install
```

Add `phone`, `email`, `hours`, `booking_url`, `street`, `about_photo` to the brief and
the slots fill themselves.
