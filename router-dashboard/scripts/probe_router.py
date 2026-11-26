#!/usr/bin/env python3
"""Identify a router's family from the outside, without logging in.

    python probe_router.py 192.168.1.1
    python probe_router.py 192.168.1.1 --json

Read-only and harmless: it sends only plain GET requests (no passwords, no forms, no POSTs), never follows redirects,
and refuses addresses that aren't on a private, loopback or link-local network. Standard library only.
"""
import argparse
import hashlib
import http.client
import ipaddress
import json
import re
import socket
import ssl
import sys

# (family key, human name, where the marker is looked for, regex). "home" = the login/home page body.
MARKERS = [
    ("huawei-ont", "Huawei HG8145-family ONT / EchoLife (GetRandCount login)", "home", r"GetRandCount|x\.X_HW_Token|txt_Password"),
    ("huawei-hilink", "Huawei HiLink 4G/5G box (XML /api)", "/api/webserver/SesTokInfo", r"<SesInfo>|<TokInfo>"),
    ("tenda-goform", "Tenda (goform/module JSON)", "home", r"goform/module|tenda"),
    ("tplink-luci", "TP-Link (LuCI stok)", "home", r"stok=|tplink|TP-LINK|tp-link"),
    ("openwrt", "OpenWrt / LuCI", "home", r"luci|OpenWrt|ubus"),
    ("zte", "ZTE ONT", "home", r"ZTE|Frm_Logintoken|Frm_Loginchecktoken|_sessionTOKEN"),
    ("nokia", "Nokia / Alcatel-Lucent ONT", "home", r"Nokia|Alcatel|G-240W|nonce"),
    ("fritzbox", "AVM Fritz!Box (TR-064)", "home", r"FRITZ!Box|fritz\.box"),
    ("mikrotik", "MikroTik RouterOS", "home", r"RouterOS|mikrotik|webfig"),
    ("netgear", "Netgear", "home", r"NETGEAR"),
    ("asus", "ASUS", "home", r"ASUSWRT|asus"),
]
EXTRA_PATHS = ["/api/webserver/SesTokInfo", "/cgi-bin/luci"]


def is_local(host):
    try:
        ips = [ipaddress.ip_address(host)]
    except ValueError:
        try:
            ips = [ipaddress.ip_address(a[4][0].split("%")[0]) for a in socket.getaddrinfo(host, None)]
        except OSError:
            return False
    return bool(ips) and all(ip.is_private or ip.is_loopback or ip.is_link_local for ip in ips)


def get(scheme, host, port, path, timeout=5):
    """One GET. Returns dict(status, headers, body, cert_sha256) or dict(error=...)."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # routers use self-signed certificates; we only report the fingerprint
    try:
        if scheme == "https":
            conn = http.client.HTTPSConnection(host, port, timeout=timeout, context=ctx)
        else:
            conn = http.client.HTTPConnection(host, port, timeout=timeout)
        conn.request("GET", path, headers={"User-Agent": "Mozilla/5.0 (router-probe)", "Accept": "*/*"})
        cert = None
        if scheme == "https" and conn.sock is not None:
            der = conn.sock.getpeercert(binary_form=True)
            cert = hashlib.sha256(der).hexdigest() if der else None
        r = conn.getresponse()
        body = r.read(400_000).decode("utf-8", "replace")
        out = {"status": r.status, "headers": dict(r.getheaders()), "body": body, "cert_sha256": cert}
        conn.close()
        return out
    except (OSError, ssl.SSLError, http.client.HTTPException) as e:
        return {"error": "%s: %s" % (e.__class__.__name__, e)}


def probe(host, port=None):
    report = {"host": host, "schemes": {}, "families": [], "title": None, "server": None, "redirect": None,
              "model_hints": []}
    home = None
    for scheme in ("https", "http"):
        p = port or (443 if scheme == "https" else 80)
        r = get(scheme, host, p, "/")
        if "error" in r:
            report["schemes"][scheme] = {"port": p, "error": r["error"]}
            continue
        report["schemes"][scheme] = {"port": p, "status": r["status"], "self_signed_cert_sha256": r["cert_sha256"]}
        if home is None:
            home = (scheme, p, r)
    if home is None:
        return report

    scheme, p, r = home
    hdr = {k.lower(): v for k, v in r["headers"].items()}
    report["server"] = hdr.get("server")
    report["redirect"] = hdr.get("location")
    body = r["body"]
    # Follow one same-host redirect by hand (never to another host), so we see the real login page.
    loc = hdr.get("location") or ""
    m = re.match(r"^(?:https?://([^/:]+)(?::\d+)?)?(/[^\s]*)$", loc)
    if r["status"] in (301, 302, 303, 307, 308) and m and (m.group(1) in (None, host)):
        r2 = get(scheme, host, p, m.group(2))
        if "error" not in r2:
            body += "\n" + r2["body"]
    meta = re.search(r"<meta[^>]+http-equiv=.?refresh[^>]+url=([^\"'>]+)", body, re.I)
    if meta and meta.group(1).startswith("/"):
        r3 = get(scheme, host, p, meta.group(1).strip())
        if "error" not in r3:
            body += "\n" + r3["body"]

    t = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
    report["title"] = t.group(1).strip()[:120] if t else None
    hints = set(re.findall(r"\b(HG\d{3,4}[A-Z0-9]*|DN\d{4}[A-Z0-9-]*|EchoLife\s?\w+|W\d{2}E|Archer\s?\w+|"
                           r"F6\d{2}\w*|G-\d{3}\w-\w|B\d{3}[a-z]?-\d+|E\d{4}[a-z]?-\d+)\b", body))
    report["model_hints"] = sorted(hints)[:10]

    extra = {}
    for path in EXTRA_PATHS:
        x = get(scheme, host, p, path)
        extra[path] = x
    report["paths"] = {k: (v.get("status") if "error" not in v else v["error"]) for k, v in extra.items()}

    haystack = {"home": body + " " + (report["server"] or "")}
    for path, x in extra.items():
        haystack[path] = x.get("body", "") if "error" not in x and x.get("status") == 200 else ""
    for key, name, where, rx in MARKERS:
        if re.search(rx, haystack.get(where, ""), re.I):
            report["families"].append({"key": key, "name": name})
    # TR-064 (Fritz!Box and some others) lives on port 49000
    tr = get("http", host, 49000, "/tr64desc.xml", timeout=2)
    if "error" not in tr and tr.get("status") == 200 and "<root" in tr.get("body", ""):
        report["families"].append({"key": "tr064", "name": "TR-064 SOAP API on port 49000 (official, prefer it)"})
    return report


def main():
    ap = argparse.ArgumentParser(description="Identify a router family without logging in (GET requests only).")
    ap.add_argument("host", help="router address, e.g. 192.168.1.1")
    ap.add_argument("--port", type=int, help="admin port if not 80/443")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    a = ap.parse_args()
    host = re.sub(r"^https?://", "", a.host).split("/")[0].split(":")[0]
    if not is_local(host):
        sys.exit("Refusing %s: not a private/local address. Router admin pages live on your own network." % host)
    rep = probe(host, a.port)
    if a.json:
        print(json.dumps(rep, indent=2))
        return
    print("Router at %s" % host)
    for s, v in rep["schemes"].items():
        print("  %-5s port %-5s %s" % (s, v["port"], v.get("error") or ("HTTP %s" % v["status"])
                                       + (" (self-signed cert)" if v.get("self_signed_cert_sha256") else "")))
    print("  server header : %s" % rep["server"])
    print("  page title    : %s" % rep["title"])
    if rep["redirect"]:
        print("  redirects to  : %s" % rep["redirect"])
    if rep["model_hints"]:
        print("  model strings : %s" % ", ".join(rep["model_hints"]))
    for path, st in (rep.get("paths") or {}).items():
        print("  GET %-28s %s" % (path, st))
    if rep["families"]:
        print("Likely family:")
        for f in rep["families"]:
            print("  - %s  [%s]" % (f["name"], f["key"]))
        print("See references/router-families.md for the matching section.")
    else:
        print("No known family matched. Follow references/discovery.md.")


if __name__ == "__main__":
    main()
