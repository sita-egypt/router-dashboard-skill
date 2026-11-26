# Discovering an unknown router's admin API

The router's own web UI already does everything you need: it logs in and fetches status data. Your job is to watch it
do that and copy only the read side. Do this with the person, in their browser, logged in with their own hands.

## 1. Fingerprint without logging in

`python scripts/probe_router.py <address>` fetches the login page and a few well-known paths with plain GETs and reports:

- which scheme answers (HTTP or HTTPS) and whether the certificate is self-signed
- the `Server` header, the page title, and the model or brand strings it finds
- which known markers exist (`/asp/GetRandCount.asp`, `/goform/`, `/api/webserver/SesTokInfo`, `/cgi-bin/luci`, `/ubus`,
  TR-064 on port 49000…)

Its family guess points you to the right section of `router-families.md`.

## 2. Watch a real login and a status page

Ask the person to:

1. Open the router's admin page in Chrome or Edge and press **F12 → Network**, then tick **Preserve log**.
2. Log in.
3. Open the status pages that matter: device list, WAN or internet status, Wi-Fi status, and the line page (DSL, fiber
   or LTE).
4. Either describe the requests to you, or right-click → **Save all as HAR**. Before sharing a HAR, they should search
   it for their password and delete those lines, or you can read it locally with a script that drops request bodies
   on the login URL.

If you have browser tools, you can read the Network panel yourself **after the person has logged in**. Never type the
password.

What to write down:

| You need | Where to look |
|---|---|
| **Login request** | The POST right after clicking Log in: the URL, the content type, the field names, and how the password is transformed (plain, base64, MD5/SHA-256 of password + token, RSA). Find the transform in the page's JavaScript; search for the password field's id. |
| **Token or nonce** | A GET or POST just before the login that returns a short random string, or a hidden input or `var` in the login page. |
| **Session** | `Set-Cookie` in the login response, or a token returned in JSON and sent back in a header or URL (`stok=`, `sysauth`, `__RequestVerificationToken`). |
| **Status data** | Requests fired while a status page loads. Prefer JSON/XML endpoints over full HTML pages. On HTML pages, look for JavaScript arrays and constructors holding the data. |
| **Logged-out response** | Log out in another tab, reload a status URL, and note what comes back: a redirect, a 401, the login page HTML, or an error code. Your client needs this to notice a lost session. |

## 3. Reproduce it in Python, read-only

- Use only the standard library if you can (`http.client` or `urllib`, `ssl`, `json`, `re`), so the dashboard stays
  "nothing to install".
- Copy the browser's `User-Agent` and `Referer`. Some routers reject requests without a matching Referer.
- Manage cookies by hand when the router does odd things (a cookie literally named `Cookie`, as on Huawei ONTs). Use a
  cookie jar otherwise.
- Implement the password transform by copying the router's JavaScript exactly. If it uses RSA or AES with a
  router-supplied key, port that code faithfully. Don't guess at a hash.
- Log in once and check one read. Then stop and show the person what came back before building on it.
- Put the attempt-rate limit in from the first version (one login per 30–60 s, stop after 3 failures). Testing a wrong
  transform repeatedly is exactly how routers end up locked.

## 4. Things that will bite you

- **Field order changes between firmware versions.** Prefer named fields, or read the names from the page itself.
- **Duplicated rows** (the same device listed twice, or once per interface). Dedupe by MAC.
- **Strings with units inside them** (`"688.80KB/s"`, `">=-51dBm"`). Parse with a regex and handle the unit.
- **Hex escapes** (`\x2e` for `.`) inside JavaScript strings.
- **Counters that wrap or reset** on reboot or reconnect.
- **Pages that only update while the admin UI is open.** Some routers refresh certain statistics only when their own
  page polls a "refresh" call. If a value never changes, look for that call.
- **Fields that exist but are always 0** (Huawei `TrafficSendRate`). Prove a field moves under real traffic before
  promising it.
- **Rate limits and lockouts** on the login, and the single admin session.
- **ISP-locked admin accounts.** Some ISPs give users a restricted account that can't see every page. Say which data
  needs which account, and never suggest getting around the restriction.

## 5. When you get stuck

- No usable API, only rendered HTML: scrape it anyway, but keep the parser narrow and test it against a saved page.
- Encrypted or obfuscated responses: look for the decrypt function in the router's JavaScript bundle. If it's
  impractical, fall back to what's available without login (UPnP IGD counters, SNMP if the router offers it, ping).
- Be honest about what isn't possible on this router rather than showing made-up or misleading numbers.
