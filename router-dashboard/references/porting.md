# Porting home-wifi-dashboard to another router

The repo is `home-wifi-dashboard`: Python 3.8+, standard library only, served on `127.0.0.1:5173`. The dashboard page
(`web/dashboard.html`) only talks to the local server (`/api/live`, `/api/config`), so if the server produces the same
data, the page doesn't change.

## The data the server needs from a router

The poll loop in `server.py` (`Runtime.poll_loop`) runs every `poll_seconds` (2) and needs:

| Need | Current source | Shape | Required? |
|---|---|---|---|
| Internet byte counters | `parsers.parse_wan_bytes(page("wan"))` | `(rx_bytes, tx_bytes)` cumulative integers | **Yes.** Live speed and usage totals come from these. |
| Device list | `parsers.parse_devices(page("devices"))` | list of `{"ip", "mac" (lowercase), "name", "status", "port", "os", "online_for"}` | **Yes** |
| Wi-Fi link per device | `parsers.parse_stations(page("stations"))` | `{mac: {"link_down", "link_up" (Mbps), "rssi" (dBm)}}` | Optional: columns show "—" if missing |
| Model and firmware, CPU, memory, NAT | `parsers.parse_info` | `{"model", "firmware", "cpu", "mem", "nat", "nat_max"}` | Health feature |
| Fiber optics | `parsers.parse_optic` | `{"rx_dbm", "tx_dbm", "temp", "voltage", "bias", "rx_ref", "tx_ref"}` | Health feature (GPON only) |
| Connection details | `parsers.parse_conn` | `{"status", "ip", "gateway", "dns": [...], "uptime", "exchange", "name", "ipv6"}` | Connection feature |
| Own Wi-Fi and per-band bytes | `parsers.parse_wlan` | `{"2.4": {"ssid", "channel", "auto", "sent", "recv"}, "5": {...}}` | Wi-Fi feature |
| Neighbour networks | `parsers.parse_neighbors` | list of `{"ssid", "bssid", "channel", "rssi", "band"}` | Wi-Fi feature (channel advice) |
| USB | `parsers.parse_usb` | `{"drives": [...], "services": {"ftp", "sftp", "dlna"}}` | USB feature |

Device names the person types are kept in `data/devices.json` by MAC and override router names, so the router's naming
doesn't matter much.

## Where the code goes

Keep the Huawei path working: add the new router beside it, never in place of it.

1. **`routerclient.py`:** add a client class with the same surface as `Router`: `login(force=False)`, `page(key)` returning
   text, the `host` attribute, and `RouterError(kind, message)` with the same kinds (`unreachable`, `tls`, `cert`,
   `login`, `wait`, `other`, plus a "not this brand" kind). Reuse `req()` for pinning and the local-address check. Give it
   its own `PAGES`, or a method per data item if the router has a JSON API.
2. **`parsers.py`:** add pure functions for the new format that return the shapes above. JSON routers are easy: map the
   fields. Keep the Huawei parsers as they are.
3. **Choosing the client:** store `"router_type"` in `data/config.json`. The setup wizard's **Test connection** can try
   each family's fingerprint (`probe_router.py` logic) and pick one, or offer a dropdown. Default to the Huawei client so
   existing installs keep working.
4. **`features.detect`:** run the capability check through the chosen client. Mark unsupported features `ok: False` with a
   plain reason ("This router doesn't report fiber readings"), so the wizard greys them out.
5. **Data the new router has and the dashboard lacks** (true per-device speed on Tenda, DSL sync and SNR, LTE signal):
   add it as an optional feature in `features.FEATURES`, a parser, a field in the live state, and a card in
   `dashboard.html` that hides itself when the field is missing. Match the existing glowing ring and card style, and the
   colour per metric: blue download, green upload, orange ping, purple devices.
6. **`mock_router.py`:** add a pretend version of the new router serving pages in the same format with invented data,
   so `--demo` and the tests can cover it.
7. **`tests/`:** parser tests against hand-written fixtures in the real format (invented values), plus a server test that
   runs the poll loop against the mock.

## Verification checklist

- `python -m unittest discover -s tests -v` passes.
- `python server.py --demo` renders with no console errors.
- Against the real router: the wizard's Test connection succeeds, live download rises during a download, the device count
  matches the router's own page, and a second dashboard start doesn't fight the first for the session.
- `git grep` for the person's device names, MACs, SSIDs and public IP finds nothing.
- The README's "Requirements" section names the new router as tested, and says on which firmware.
