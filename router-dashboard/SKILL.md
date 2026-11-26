---
name: router-dashboard
description: Build or adapt a live dashboard that reads a home or office router's admin pages (internet speed, connected devices, signal, line health) for routers the Home Wi-Fi Dashboard doesn't support yet. Use this whenever someone wants to connect to their router, monitor their Wi-Fi or internet line, see who is on their network, port home-wifi-dashboard to a different router model or brand (Huawei, Tenda, ZTE, TP-Link, Nokia, a 4G/5G box, a DSL modem...), reverse-engineer a router's admin API, or says "my router isn't the HG8145V5". Also use it when a router-reading script stops working after a firmware update.
---

# Router dashboard

This skill carries what was learned building two working router dashboards: a home one for a Huawei HG8145V5 fiber
router (the public `home-wifi-dashboard` repo) and an office one that read a Tenda W30E, two Huawei DSL modems and a
Huawei-made 4G Flybox. Most of the hard part is never the dashboard. It is getting reliable, read-only numbers out of a
router whose admin pages were never meant for machines, without locking anyone out or changing a setting by accident.

## What you are usually asked to do

1. **Port `home-wifi-dashboard` to another router.** The person has the repo and a router it doesn't support. You add
   a client and parsers for their router that produce the same data, so the existing dashboard, wizard and features keep
   working. This is the common case, and it is far less work than writing a dashboard from scratch.
2. **Build a new dashboard** for a setup the repo doesn't fit (several routers, multiple internet lines, an office).
   Reuse the same patterns, and read `references/building.md` for the server and page design that worked.
3. **Fix a broken reader** after a firmware update: re-capture the page, compare it with the parser, adjust.

## Ground rules (why they matter)

- **Read-only, always.** A router's admin interface can reset the line, reboot, change Wi-Fi passwords. Only send
  requests whose purpose you understand, and only reads. When a router uses named calls (Tenda's `get*` names), refuse any
  name that doesn't start with `get` in code, not just in intent. If an experiment really needs a setting changed (for
  example, a traffic-counting rule), describe it, get the person's explicit yes, make it through the router's own page,
  and undo it afterwards. That's how the QoS test below was done.
- **The person logs in, not you.** Never type their password into a browser for them. Ask them to put it in the config
  file or the setup wizard. Store it encrypted (Windows DPAPI, see `config.py` in the repo) and never print, log or commit it.
- **One admin session at a time.** Almost every consumer router allows one admin login. Your poller and a human in the
  admin page will kick each other out. Plan for it from the start: detect the lost session, and either re-login no more
  than every 30 seconds (home use) or pause and wait for a "Resume" click (offices, where someone might be fixing
  something in the admin page).
- **Don't hammer the login.** Wrong passwords lock many routers for minutes. Allow at most one login attempt per
  30–60 seconds, and stop after 3 failures.
- **Local addresses only.** Refuse a router address that resolves to a public IP, so a typo can't send the password to
  the internet (`routerclient.is_local_host`).
- **Self-signed HTTPS:** turn certificate verification off, but pin the certificate's SHA-256 on first use and stop if it
  changes (`routerclient._check_pin`).
- **No personal data in anything shared.** Device names, MAC addresses, public IPs, Wi-Fi names and serial numbers stay
  in a git-ignored `data/` folder. Test fixtures and the mock router use invented values (MACs starting `02:00:5e`, IPs
  from `192.0.2.0/24` or `203.0.113.0/24`).

## Workflow for a new router

### 1. Identify the router

Run the bundled probe. It only sends unauthenticated GET requests to a local address, and prints the brand clues it
finds:

```
python scripts/probe_router.py 192.168.1.1
```

Then match it against `references/router-families.md`. If the family is listed, most of the work is done: the login
recipe, page names and field layouts are there.

### 2. If the family is unknown, discover its API

Follow `references/discovery.md`: the person logs in in their browser with DevTools open, and you read the Network tab
together (or they save a HAR file with the password removed). You are looking for three things: how the login request is
built, which requests return the status data, and what a logged-out response looks like.

### 3. Save real pages and write parsers against them

Save one response of each page you need to a scratch folder **outside the repo** (it contains their devices). Write
pure parser functions: text in, plain dicts out, no network. Then write the test fixtures by hand with invented values in
the same format, so the tests can live in the repo.

Write the parsers defensively. Firmware updates reorder fields and add new ones, so read field names from the page
when the page declares them (the DSL parser reads the JavaScript constructor's own parameter list), skip malformed rows
instead of failing, and dedupe devices by MAC, because some routers list every device twice.

### 4. Map it onto the dashboard's data

`references/porting.md` lists exactly what `home-wifi-dashboard` expects from a router (the device fields, the internet
byte counters, the optional pages behind each feature) and where each part goes: `routerclient.py`, `parsers.py`,
`features.detect`, `mock_router.py` and the tests. A feature the router can't provide is switched off in `features.detect`
with a plain-language reason. That's better than a dashboard card full of dashes.

### 5. Verify honestly

- Run the unit tests and the demo (`python server.py --demo`).
- Then check against the real router: read a value twice a few seconds apart and confirm it moves. Compare one number
  with what the router's own page shows. Download something and confirm the live speed rises.
- Say what you couldn't verify. If the router doesn't provide something (per-device download totals are the usual
  one), say so plainly and explain what the dashboard shows instead.

## Numbers that trip people up

Read `references/metrics.md` before you show any number. In short:

- **Live speed comes from byte counters,** never from one reading: `(bytes_now - bytes_before) * 8 / seconds / 1e6`
  gives Mbps. Discard a reading when a counter goes backwards (the router rebooted or the line reconnected).
- **Link speed isn't usage.** A Wi-Fi link rate (for example 866 Mbps) is what the device *could* do, not what it is using.
- **Direction is from the router's point of view** on many pages. The router's "Rx" from a Wi-Fi station is that
  device's upload.
- **Units vary:** KB/s, kbit/s, "688.80KB/s" strings, tenths of a dB. Convert once in the parser, and label units in the UI.
- **Speed-test capacity** isn't stored by the router: the line's speed limit fields are usually 0, because the ISP
  enforces the plan upstream. Measure it with a scheduled speed test, and warn the person about the data it uses.

## Reference files

| File | Read it when |
|---|---|
| `references/router-families.md` | You know or suspect the brand. Login recipes, page lists and field layouts for the families seen so far. |
| `references/discovery.md` | The family isn't listed, or a known one behaves differently. |
| `references/porting.md` | You're adding a router to `home-wifi-dashboard`. |
| `references/metrics.md` | You're turning raw values into numbers, ratings or alerts. |
| `references/building.md` | You're building a new dashboard, not porting the existing one. |
| `scripts/probe_router.py` | Step 1, always. |
