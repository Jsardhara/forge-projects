# Brows & Beauty by Deepa — v4 site (Jyot's mom). Owner: forge. Requester: Jarmes for Jyot.
GOAL: New site that looks like the OLD site, with fixes below. Build as a NEW project dir; do NOT delete/overwrite old site, v2 or v3 (Jyot rule: keep everything).

SITES
- OLD (the base to copy, incl. its COLOR PALETTE — mom loves the purple): ~/hermes-projects/forge-projects-repo/2026-11-17-brows-beauty-deepa (Next.js). Also ~/code/jarmes/templates/oneshot-site.
- NEW: ~/code/deepa-site-v2 (static, :8787) and ~/code/deepa-site-v3 (on-site booking, Square sandbox/fake). Reuse v3 booking code and v2 FACTS.md approach.

MOM'S ANNOTATED SCREENSHOTS (in this folder, view them):
- img_0811408c7464 hero: keep the NEW site's logo format; fact-check "2,900+ happy clients".
- img_68408523fa63 "Trusted by Our Community" stats: keep section, but EVERY number must be verified (FB likes 2,933, check-ins 146, 4.9 rating, 500+ repeat). Unverifiable number => remove it, never invent.
- img_6399d7f2339e Before & After: keep, exactly 3 rows of before|after pairs (placeholders until mom supplies photos).
- img_b198fcb51aec Services: REMOVE Henna Brows and Lash Tint. Each service card clickable -> opens calendar to pick date+time and book.
- img_55368c783a9d Meet Your Specialist: keep (fact-check bio claims).

SOURCE OF TRUTH = Square (read-only, pulled 2026-11-26): square_catalog.json, square_location.json; live reads via square_read.py (uses ~/.hermes/mcp-tokens/square.json, read-only tool). Use Square's real service names + prices (old site's $ ranges are wrong), hours Mon-Fri 10-6 Sat 9-5, phone (484) 648-0344, 2002 State Hill Rd Wyomissing PA 19610, IG brows_beauty_bydeepa, FB BrowsandBeautybyDeepa. Body waxing = call to book (per Square note).

BOOKING: calendar per service using Square bookings searchAvailability (read) for real slots; confirming a booking = sandbox/fake mode OR fallback deep link to https://square.site/book/QD4P3RDDE880M/brows-beauty-by-deepa-wyomissing-pa. NO live writes to her Square (write tool disabled; go-live is a T3 gate for Jyot).

SCOPE/GATES: tailnet-only demo (new systemd user unit, next free port, tailscale serve path /deepa-v4). No Funnel, no public deploy, no domain changes. noindex.
DONE = running URL + FACTS.md (every number -> source URL or removed) + mobile/desktop screenshots via Playwright with zero console errors + short report of what changed vs old.

UPDATE (Jyot, 2026-11-26): The site is for BOOKING ONLY. Customers pay in the salon after the appointment. NO online payment, no card fields, no deposits, no checkout, no prepay. Booking flow = pick service -> date/time -> name + phone/email -> confirm. Say "Pay in salon after your appointment" clearly near the booking confirm. Make booking the primary action everywhere (hero, nav, each service card).

UPDATE 2 (Jyot, 2026-11-26): SEO + COMPLIANCE are required deliverables.
SEO (local salon, Wyomissing/Reading PA):
- Unique <title>/meta description per page; one H1; semantic headings; descriptive alt text; canonical URLs.
- JSON-LD schema: BeautySalon (LocalBusiness) with exact NAP from Square (name, 2002 State Hill Rd Wyomissing PA 19610, +1-484-648-0344), geo 40.338892,-75.977768, openingHoursSpecification (Mon-Fri 10-18, Sat 9-17), sameAs (IG, FB); Service/Offer entries with real Square prices. aggregateRating ONLY if sourced from a real verifiable review count — otherwise omit.
- NAP must match Google Business Profile/Square/Facebook exactly. Keyword targets naturally in copy: eyebrow threading Wyomissing, brow threading Reading PA, waxing, brow tinting.
- sitemap.xml, robots.txt, Open Graph/Twitter cards, favicon, fast Core Web Vitals (Lighthouse SEO >= 95, Performance >= 90 mobile, optimized images, no layout shift).
- Demo stays noindex/tailnet-only; build the index-ready config behind ONE flag flipped at go-live (T3 gate, Jyot confirms).
COMPLIANCE:
- Accessibility WCAG 2.2 AA (ADA): contrast on the purple palette, keyboard-usable booking calendar, labels, focus states, aria. Run axe: zero serious/critical.
- Privacy policy page (what booking collects: name, phone, email; used only to schedule; not sold); data minimization. No third-party tracking/analytics cookies -> no cookie banner needed; if any are added, add consent.
- No SMS/marketing messages without explicit opt-in checkbox (TCPA); booking confirmation only.
- FTC: no fake/unverifiable reviews, ratings, client counts, or testimonials (2024 FTC fake-review rule) — consistent with fact-check rule.
- Footer: business name, address, phone, cancellation/late policy only if mom supplies it (placeholder flagged, not invented).
Report must include Lighthouse + axe scores and the schema validation (validator.schema.org or Rich Results test offline equivalent).

UPDATE 3 (Jyot, 2026-11-26): Bookings MUST land in mom's Square Appointments calendar (she sees every appointment there, Square sends confirmations). Design the booking backend on Square Bookings API: searchAvailability -> CreateBooking (customer upserted via Customers API), idempotency keys, no double-booking, location QD4P3RDDE880M. Server-side token only (never in browser). Build + test end-to-end against Square SANDBOX; production write access and go-live are a T3 gate for Jyot (do NOT reuse the MCP OAuth token for the site). Report: confirm whether her Square plan permits API-created bookings (seller vs buyer-level permissions / Appointments Plus requirement) — cite Square docs.

UPDATE 4 (Jyot, 2026-11-26): Her plan = Square Appointments FREE. This site REPLACES her square.site page. Customers must NEVER see any Square screen/redirect — fully on-site booking. REMOVE the square.site deep-link fallback.
Use BUYER-LEVEL Bookings API (works on Free, confirmed by Square docs + Square staff forum reply 2026-11-23): scopes APPOINTMENTS_READ, APPOINTMENTS_WRITE, APPOINTMENTS_BUSINESS_SETTINGS_READ, CUSTOMERS_WRITE/READ; NOT APPOINTMENTS_ALL_WRITE. Customer needs phone_number. Buyer-level can't book outside her hours or double-book — good. Bookings appear in her Square Appointments calendar. Refs: developer.squareup.com/docs/bookings-api/what-it-is ; forum t/28719.
NO cancellation policy exists and none should be shown (she doesn't charge ahead). Before/after photos come later -> placeholders. Domain TBD (separate research card) — keep canonical/base URL a single config value.
