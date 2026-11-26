# Router Dashboard skill for Claude

A [Claude skill](https://docs.claude.com/en/docs/claude-code/skills) that teaches Claude how to connect a live dashboard to
**your** router, even if it isn't the Huawei HG8145V5 that
[home-wifi-dashboard](https://github.com/sita-egypt/home-wifi-dashboard) was built for.

It carries what was learned building two working dashboards: how each router family logs in, which admin pages hold
the speed, device and line data, how to turn raw counters into honest numbers, and the safety rules that keep you from
locking yourself out of your router or changing a setting by accident.

## What it helps with

- **Porting home-wifi-dashboard to your router.** Claude identifies the router, works out its admin API with you, and
  adds a client and parsers so the existing dashboard and setup wizard work with it.
- **Building a new dashboard** for setups the repo doesn't fit: several routers, multiple internet lines, an office.
- **Fixing a reader** that broke after a router firmware update.

### Router families it already knows

| Family | Example | What you get |
|---|---|---|
| Huawei HG8145-family fiber ONT | EchoLife HG8145V5 | Live speed, devices, Wi-Fi link and signal, fiber light levels, CPU and memory, channels, USB |
| Huawei EchoLife DSL modems | DN8245V-56 | DSL sync speed, noise margin, attenuation, resyncs |
| Tenda `goform/module` routers | W30E | Per-WAN live speed, **per-device live speed and download totals** |
| Huawei HiLink 4G/5G boxes | operator "Flybox" | 4G signal (RSRP, RSRQ, SINR), live rate, monthly usage |

For anything else (ZTE, TP-Link, Nokia, OpenWrt, Fritz!Box, MikroTik…), it guides Claude through discovering the API
from your browser's developer tools, step by step, without ever asking for your password in the chat.

## Install

**Claude Code (desktop app or terminal):** copy the `router-dashboard` folder into your skills folder.

```powershell
git clone https://github.com/sita-egypt/router-dashboard-skill.git
Copy-Item -Recurse router-dashboard-skill\router-dashboard "$env:USERPROFILE\.claude\skills\"
```

On macOS or Linux: `cp -r router-dashboard-skill/router-dashboard ~/.claude/skills/`

**Claude.ai:** zip the `router-dashboard` folder and upload it under **Settings → Capabilities → Skills**.

## How to ask: the best prompt

Open Claude Code in the folder where you cloned **home-wifi-dashboard**, on a PC connected to your router, and paste
this. Fill in the parts in `<angle brackets>`:

```text
Use the router-dashboard skill to make home-wifi-dashboard work with my router.

My router:
- Brand and model: <e.g. ZTE F670L>   (printed on the sticker under the router)
- Firmware version: <e.g. V9.0.10P1N3> (shown on the router's status or device-info page, if you know it)
- Admin address: <e.g. 192.168.1.1>
- Internet type: <fiber / DSL / 4G / cable>

What I want on the dashboard: <e.g. live speed, connected devices, line signal; or "everything the router can give">

How we'll work:
- I'm connected to this router right now and can open its admin page in Chrome or Edge.
- I will log in myself when you ask. Don't ask me for my password in the chat.
- Read-only: don't change any router setting without asking me first.
- Start by identifying the router with the probe script, then tell me what you found and the plan before writing code.
- Keep the Huawei support working, and add tests with invented data only.
```

**Why this works:**

| Part | Why it helps |
|---|---|
| **Model and firmware** | Claude can match your router to a family it already knows. Firmware matters, because page layouts change between versions. |
| **Address and internet type** | It probes the right address and knows which line readings to look for: fiber light level, DSL noise margin or 4G signal. |
| **What you want** | It switches on only what your router can actually provide, and tells you plainly what it can't. |
| **"I'm connected and will log in myself"** | Claude can probe the router and walk you through capturing its login in DevTools, without your password ever entering the chat. |
| **Read-only, plan first** | Nothing on the router changes by surprise, and you see the plan before any code is written. |

**Don't** paste your router password into the chat. If you already did, change it on the router.

### Shorter prompts for other jobs

**Not at the router right now** (plan only):

```text
Use the router-dashboard skill. My friend has a <brand model> at <address> on <fiber/DSL/4G>.
We're not near it, so write plan.md with exactly what to capture and test when we're there. Don't ask for the password.
```

**Something stopped working after a router update:**

```text
Use the router-dashboard skill. The dashboard stopped showing <devices / speed / signal> after my <brand model>
updated its firmware. I'm connected now. Find what changed on the router's pages and fix the parser, read-only.
```

**A new dashboard, not the home one** (several routers or an office):

```text
Use the router-dashboard skill to build a new live dashboard for <describe the setup, e.g. main router + DSL modem
+ 4G backup box, with addresses>. Show <what you want>. It should run on this PC only, keep passwords encrypted,
and never change router settings.
```

**Just identify my router:**

```text
Use the router-dashboard skill to identify my router at <address> without logging in, and tell me what the dashboard
could read from it.
```

## Try the probe on its own

The skill includes a small script that identifies a router **without logging in**. It sends only plain GET requests,
never follows redirects to other hosts, and refuses any address that isn't on your own network.

```powershell
python router-dashboard\scripts\probe_router.py 192.168.1.1
```

## Safety built into the skill

- **Read-only:** Claude only reads status pages. Any experiment that needs a setting changed is explained first, done
  only with your yes, and undone afterwards.
- **You type your password**, into a config file or the dashboard's setup wizard, never into the chat. It's stored
  encrypted with Windows DPAPI.
- **Login attempts are rate-limited**, so a bug can't lock your router.
- **Router addresses must be local**, so a typo can't send your password to the internet.
- **No personal data** (device names, MACs, Wi-Fi names, public IP, serial numbers) goes into code, tests or commits.

## Contents

```
router-dashboard/
  SKILL.md                        the workflow Claude follows
  references/router-families.md   login recipes, pages and field layouts per router family
  references/discovery.md         how to work out an unknown router's API from the browser
  references/porting.md           what home-wifi-dashboard needs from a router and where the code goes
  references/metrics.md           turning counters into Mbps, ratings and thresholds, channel advice
  references/building.md          architecture and page design for a new dashboard
  scripts/probe_router.py         read-only router fingerprinting (Python 3.8+, standard library only)
```

## Contributing a router

Got it working on a new router? Add a section to `references/router-families.md` with the model and firmware, the
login recipe, the pages and fields, the logged-out marker, and what the router *can't* provide. Use invented values
in every example.
