# Router families seen so far

Each entry was worked out against a real device and used in a dashboard that ran for days. Firmware varies, so treat
field positions as a strong starting point, not gospel: capture the page and check.

Contents: [Huawei HG8145 ONT](#1-huawei-hg8145-family-fiber-ont-gpon) ·
[Huawei EchoLife DSL](#2-huawei-echolife-dsl-modems-dn8245v-and-similar) ·
[Tenda W30E](#3-tenda-w30e-and-tenda-goformmodule-routers) ·
[Huawei HiLink 4G/5G](#4-huawei-hilink-4g5g-boxes-flybox-b-series-e-series-cpe) ·
[Not seen yet](#5-families-not-seen-yet-what-to-expect)

---

## 1. Huawei HG8145-family fiber ONT (GPON)

Seen: EchoLife HG8145V5, firmware V5R022C10S445, ISP-supplied. Fully supported by `home-wifi-dashboard`.

**Recognise it:** HTTPS with a self-signed certificate. The login page loads `/asp/GetRandCount.asp`, and `/index.asp`
contains `txt_Password` when logged out.

**Login:**
1. Start with the cookie `Cookie=body:Language:english:id=-1`. The cookie is literally *named* `Cookie`.
2. `POST /asp/GetRandCount.asp` with an empty body. The response is a short token; strip whitespace and a UTF-8 BOM.
3. `POST /login.cgi` with `UserName=<user>&PassWord=<base64(password)>&Language=english&x.X_HW_Token=<token>`.
4. Success means the router sets `Cookie=sid=...`. Confirm by checking that `/index.asp` no longer contains `txt_Password`.

**Logged out / session lost:** a page contains `txt_Password`, or the status is 302/401/403. Re-login, no more than
once every 30 seconds.

**Page format:** status pages are HTML with the data in JavaScript constructors, for example
`new USERDevice("InternetGatewayDevice.LANDevice.1.X_HW_UserDev.1","192\x2e168\x2e1\x2e20",...)`. Pull out the quoted
arguments of every `new <Ctor>(...)` and unescape `\xNN` (see `parsers.js_objects`). Some values are in
`var name = '...'` lines.

| Page | Constructor / variable | Fields used (0-based) |
|---|---|---|
| `/html/bbsp/common/GetLanUserDevInfo.asp` | `USERDevice` | 1 ip, 2 mac, 3 port, 5 os, 6 status, 8 online time, 9 host name. **Every device is listed twice**: dedupe by MAC. |
| `/html/amp/wlaninfo/getassociateddeviceinfo.asp` | `stAssociatedDevice` | 1 mac, 3 RxRate (device's upload, Mbps), 4 TxRate (device's download), 5 RSSI dBm |
| `/html/bbsp/waninfo/waninfo.asp` | `WANStats` | 2 txBytes, 6 rxBytes. Several WAN entries exist (TR-069, VoIP, internet): take the one with the most traffic. |
| `/html/ssmp/deviceinfo/deviceinfo.asp` | `var cpuUsed`, `var memUsed`, `var NatSessionInfo='354/16000'`, `stDeviceInfo` | stDeviceInfo: 3 firmware, 4 model. Field 1 is the serial number: never show or store it. |
| `/html/amp/opticinfo/opticinfo.asp` | `stOpticInfo`, `var opticTxRxRef` | 2 TX dBm, 3 RX dBm, 4 voltage mV, 5 temperature °C, 6 bias mA. The ref string gives the router's own acceptable range, e.g. RX `-27.0 to -8.0 dBm`. |
| `/html/bbsp/common/wan_list_cache_wan.asp` | `WanPPP` | 5/12 status, 6 error, 8 name, 14 public IP, 15 gateway, 18 DNS (comma list), 38 provider equipment, 40 uptime s |
| `/html/bbsp/common/wan_list_cache_wanipv6.asp` | `IPv6WanInfo` | 2 status |
| `/html/amp/wlaninfo/wlaninfo.asp` | `stWlan`, `stPacketInfo` | stWlan: 3 SSID, 13 channel, 15 standard (`11a…` = 5 GHz), 23 auto-channel. stPacketInfo: 1 bytes sent, 3 bytes received, per band |
| `/html/amp/wlaninfo/getneighbourAPinfo.asp` | `stNeighbourAP` | 1 SSID, 2 BSSID, 4 channel, 5 RSSI |
| `/html/ssmp/usbftp/usbhost.asp` | `stUsbInfo`, `stFtpSrvCfg`, `stSFTPSrvCfg` | drive name like `Vendor_16GB_VFAT` (name, size, filesystem). No free-space figure exists. |
| `/html/ssmp/dlna/dlna.asp` | `stDlnaService` | 1 enabled |

**Can't do:**
- **Per-device download totals.** The device list has `TrafficSendRate`/`TrafficRecvRate` fields, but they stay at 0.
  The QoS "Intelligent Channel" statistics rules were tested with real traffic: a rule matching traffic *from* a PC counted
  5.55 MB for a 5 MB upload, while a rule matching traffic *to* it counted 0 bytes for a 30 MB download. Downstream is never
  classified. Per-device upload totals are possible this way, but only by switching on a QoS feature, so ask first.
- **Plan speed.** `X_HW_SpeedLimit_UP/DOWN` on the WAN connection are 0; the ISP shapes the line upstream.
- **USB free space.**

**Quirks:** the router clock may sit in 1981 until NTP is switched on. ICMP ping-sweep protection doesn't stop the
dashboard from reading the device list. One admin session at a time.

---

## 2. Huawei EchoLife DSL modems (DN8245V and similar)

Seen: EchoLife DN8245V-56, used as a VDSL modem. Same login family as the HG8145.

**Login:** identical to the HG8145 (token from `/asp/GetRandCount.asp`, base64 password to `/login.cgi`, cookie named
`Cookie`). Success is when the `Set-Cookie` value contains `sid=`. If it doesn't, look in the response for
`LoginFailed`, `UserNamePwd` or `locked` to give a useful message.

**DSL line page:** `/html/ssmp/deviceinfo/dslinfo.asp` declares `function DSLInfo(domain,Status,UpstreamCurrRate,...)`
and then `new DSLInfo("...","Up","5120",...)`. **Read the field names from the function's parameter list** and zip them
with the values; that survives firmware that reorders fields.

| Field | Unit | Meaning |
|---|---|---|
| `Status` | | `Up` when the line is synced |
| `DownstreamCurrRate` / `UpstreamCurrRate` | kbit/s | current sync speed (÷1000 for Mbps). This is the real line speed the ISP gave you. |
| `DownstreamMaxRate` / `UpstreamMaxRate` | kbit/s | what the line could reach |
| `DownstreamNoiseMargin` / `UpstreamNoiseMargin` | tenths of dB | SNR margin; below 6 dB is unstable |
| `DownstreamAttenuation` / `UpstreamAttenuation` | tenths of dB | line loss, roughly distance to the cabinet |
| `StandardUsed`, `ModulationType` | | e.g. VDSL2 profile |
| `ShowtimeStart` | seconds | time since the last sync; a drop means the line resynced |

**Polling pattern that worked:** log in, read, `POST /logout.cgi` with `RequestFile=html/logout.html`, once a minute.
That leaves the modem's single admin session free for people most of the time.

---

## 3. Tenda W30E (and Tenda `goform/module` routers)

Seen: Tenda W30E multi-WAN office router, plain HTTP.

**Recognise it:** the web UI posts JSON to `/goform/module`.

**Login:** `POST /goform/module?<epoch milliseconds>` with header `Content-Type: application/json` and
`X-Requested-With: XMLHttpRequest`, body:

```json
{"auth": {"password": "<base64(password)>", "time": "2026-1-5 9:7:3", "bLanguage": "en"}}
```

The time has no zero padding. The reply `{"auth": 0}` means success and `{"auth": 1}` means a wrong password. The
session is held in an ordinary cookie, so use a cookie jar.

**Reading:** `POST /goform/module?getSystemStatus&getNetwork&getQosUserList&` with a JSON body naming the same calls,
e.g. `{"getSystemStatus": "", "getNetwork": "", "getWanFlow": "", "getQosUserList": {"type": 1}}`. The reply is one JSON
object keyed by call name. **Only ever send names that start with `get`**: the same endpoint takes `set*` calls that
change the router. Enforce it in code.

| Call | Useful fields |
|---|---|
| `getNetwork` | one entry per WAN line: `ID`, `wanDownFlux` / `wanUpFlux` (strings like `"688.80KB/s"`, live rate), `wanError` (`"networked"` = online), `wanStatus` |
| `getQosUserList` `{"type":1}` | one entry per client: `hostMAC`, `hostIP`, `hostName`, `hostRemark` (name set on the router), `hostOnlineStatus` (1 = online), `hostConnectType` (wired / 2.4 / 5 GHz), `hostDownloadSpeed` / `hostUploadSpeed` (KB/s), `hostDownloadSum` (KB total), `hostConnectCount` (sessions), `onlineTime` (minutes) |
| `getMeshList` | `model`, `version`, `meshPlace` |
| `getSystemStatus`, `getWanFlow` | uptime and totals |

Unlike the Huawei ONT, **Tenda gives true per-device live speed and download totals.**

**Logged out:** the reply isn't JSON (it's the login page). The W30E allows one admin session, so a non-JSON reply
usually means a person just logged in. **Don't log straight back in**, or you'll throw them out mid-change. Pause and
show a Resume button.

---

## 4. Huawei HiLink 4G/5G boxes (Flybox, B-series, E-series CPE)

Seen: a Huawei-made 4G "Flybox" sold by a mobile operator. Plain HTTP, XML API.

**Session without a password:** `GET /api/webserver/SesTokInfo` returns
`<SesInfo>SessionID=...</SesInfo><TokInfo>...</TokInfo>`. Send `SesInfo` as the `Cookie` header and `TokInfo` as
`__RequestVerificationToken`. On the device seen, the status reads below worked with this anonymous session. Other
firmware may require a login (SHA-256-based, see `discovery.md`), so if you get `<error><code>125002</code>` or
`100003`, you need one.

| Endpoint | Fields |
|---|---|
| `/api/monitoring/status` | `ConnectionStatus` (901 = connected), `SignalIcon` (0–5), `maxsignal`, `CurrentNetworkTypeEx`, `CurrentWifiUser` |
| `/api/monitoring/traffic-statistics` | `CurrentDownloadRate` / `CurrentUploadRate` (bytes/s), `CurrentDownload` / `CurrentUpload` (bytes this session), `CurrentConnectTime` (s) |
| `/api/device/signal` | `rsrp`, `rsrq`, `sinr`, `rssi`, as strings like `-75dBm`, `>=-51dBm`, `7dB`. Pull out the number with a regex. |
| `/api/monitoring/month_statistics` | `CurrentMonthDownload` / `CurrentMonthUpload` (bytes), `MonthLastClearTime` |

A 4G signal swings, so only flag "poor" after it has stayed poor for about 60 seconds (see `metrics.md`).

---

## 5. Families not seen yet: what to expect

These aren't verified. Use them to recognise the family quickly, then confirm everything with `discovery.md`.

- **ZTE ONTs (F660, F670L, F6600…):** HTML pages with data in JavaScript or `Transfer_meaning` blocks. Login
  usually hashes the password with SHA-256 plus a random token from the login page.
- **TP-Link (newer Archer, Deco):** LuCI-based `/cgi-bin/luci/;stok=<token>/...` JSON. The login encrypts the password
  with RSA (and sometimes AES) using a key the router sends first. Copy the router's own JavaScript; don't guess.
- **OpenWrt:** the `ubus` JSON-RPC at `/ubus` (`session.login`, then `call` with the session id). This is the cleanest
  case. Byte counters are in `network.device status`, and clients come from `luci-rpc getHostHints` and `iwinfo assoclist`.
- **Nokia / Alcatel ONTs (G-240W…):** HTML pages behind a login that hashes the password with a nonce from the page.
- **Fritz!Box:** an official TR-064 SOAP API. Prefer it over scraping.
- **Mikrotik:** an official REST API (RouterOS 7) or the API port. Prefer it over scraping.

When the router has an **official API** (TR-064, ubus, Mikrotik REST, UPnP IGD byte counters), use it. It's stable
across firmware updates, and scraped pages aren't. Even a router with no usable admin API often answers UPnP IGD
`GetTotalBytesReceived`, which is enough for a live speed chart if UPnP is on. Mention the trade-off, because UPnP is
often switched off for security.
