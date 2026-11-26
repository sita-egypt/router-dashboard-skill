# Building a new router dashboard

Use this when `home-wifi-dashboard` doesn't fit, for example several routers, multiple internet lines, an office where
several people view it, or a router that is a modem plus a separate Wi-Fi system.

## Shape that worked twice

```
collector/server.py   one Python process, standard library only
  ├─ poller thread     every 2 s: fast reads (counters, device list)
  ├─ slow thread(s)    every 10–60 s: line stats, neighbours, USB, other boxes
  ├─ ping thread       every 2 s: internet and router latency, loss, outages
  └─ HTTP server       serves the page and one JSON state endpoint
index.html            one self-contained page that polls the JSON every 2 s
data/ or %LOCALAPPDATA%\<App>\   passwords (DPAPI-encrypted), names, history, logs
```

- **Keep state in memory and serve one snapshot.** The page fetches `/api/state` (or `/api/live`) and redraws. No
  framework and no build step.
- **Keep the last good values on error** and mark them stale, so one slow router reply doesn't blank the page.
- **Give each router its own thread and timing.** A DSL modem read once a minute with log-in/read/log-out leaves its
  single admin session free. The main router is read every 2 seconds on one long session.
- **Bind to `127.0.0.1`** unless the person asks for office-wide viewing. If they do, allow only their LAN range, make
  every write (rename, resume, stop) work only from the dashboard PC, and say clearly that others get a view-only copy.
- **Writes** (renaming a device, setting its type) go to your own JSON file, keyed by MAC, never to the router. Guard
  POSTs against other web sites: check `Origin` and `Host`.
- **`--demo` mode with invented data** and **`--check` mode** (read once, print, exit) make development and support easy.
- **Launchers:** a `.cmd` that checks for Python and says how to install it, a windowless `.pyw` for a desktop shortcut, and
  a check for "already running" that just opens the page.
- **Alerts:** Windows toast notifications through PowerShell work, but Focus / Do not disturb hides them silently. Keep
  an on-page activity log as well.

## Page design that people liked

- Dark theme. Each metric has its own colour everywhere: download blue, upload green, ping orange, devices purple.
  Router gauges are teal, orange, green and purple.
- Top row: live download, upload, ping and devices online, each with the 5-minute average underneath. Small glowing rings
  show the share of capacity in use. A device count isn't a share, so give it no ring, just a glowing icon that turns red
  when an unknown device joins.
- A live traffic chart (5 minutes, 2-second points) with a key.
- A sortable device table: name with a type icon and rename pencil, link speeds, signal bars, IP, MAC and band. Remember
  the sort order.
- Router health as ring gauges with a thin good/fair/poor zone band around each ring, plus a plain-words status pill.
- Usage totals: this session, today, last 7 days.
- Activity log with filters: All / Internet / Devices / Router.
- Check phone width: tables need to scroll or collapse, and rings can drop to two per row.

## Office extras (multi-line)

- One card per internet line with its own capacity, so "line full" means something.
- Flag problems in words: line down, line full for 30 s, a device hogging upload, weak 4G for 60 s, DSL resync or low margin.
- Traffic the 4G box carries that never passed through the main router (a device plugged straight into the box) can be
  found by subtracting the main router's per-WAN figure from the box's own counters.
