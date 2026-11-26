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

Then just ask, for example:

> I have the home-wifi-dashboard repo but my router is a ZTE F670L. Can you make it work?

> Connect to my router at 192.168.1.1 and show me who's on my Wi-Fi and how fast my line is.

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
