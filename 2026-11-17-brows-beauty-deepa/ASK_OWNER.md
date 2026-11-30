# Facts still needed from the owner — Brows & Beauty

Nothing below is invented on the site. Each line is an empty slot waiting
for a real answer; supply it and rebuild, and the slot fills itself.

- [ ] Your phone number — the site shows no number and no call button until you give one
- [ ] Price for each service
- [ ] Walk-ins or appointment only?
- [ ] Booking link (Square, Vagaro, Fresha)?
- [ ] 5–8 photos of real work
- [ ] Certifications worth naming
- [ ] Email address for booking requests
- [ ] Street address — or confirm the town is enough to share
- [ ] Opening hours (days and times)
- [ ] A photo of you or the studio (one good one is enough)
- [ ] Confirm the six services listed are current
- [ ] Confirm the studio is still in Wyomissing, PA

---

## Booking agent (phase-1 text prototype) — the same empty slots, in machine form

The text booking assistant reads `config/business.json`. Six fields are `null` there
and it will not invent them: when a caller asks, it says *"Let me have Deepa confirm
that for you."* Fill these and the agent can actually book.

- [ ] **Opening hours** — `hours`: which days, open and close time per day (e.g. Mon–Fri 9:00–18:00, Sat 9:00–15:00, Sun closed)
- [ ] **Prices** — `prices`: a price per service, or "varies" if she prefers not to publish one
- [ ] **Address** — `address`: street address, or confirm the town is enough to share
- [ ] **Booking rules** — `booking_rules`: e.g. appointment only, 24-hour cancellation notice, deposit or none
- [ ] **Walk-ins** — `walk_ins`: yes / no / sometimes
- [ ] **Phone** — `phone`: the number the agent should quote to callers (do not use a personal cell unless she says so)

Already fixed in config (she should confirm): the six services, and durations used to
size appointments — Eyebrow Threading 15 min, Brow Tinting 20, Facial Threading 15,
Facial Waxing 20, Henna Brows 30, Lash Tint 20, plus a 5-minute buffer after each
(10 after henna). These are estimates, not her words.

