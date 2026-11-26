# Turning router values into honest numbers

## Live speed from counters

```
mbps = (bytes_now - bytes_before) * 8 / (t_now - t_before) / 1_000_000
```

- Use the time **you** measured between the two reads, not the poll interval. A slow router stretches a 2-second poll to
  3–4 seconds.
- If either counter went backwards, the router rebooted, the line reconnected or the counter wrapped. Drop that sample
  and start again from the new value.
- Pick the internet WAN entry, not the management or VoIP ones. "The one with the most traffic" works on Huawei ONTs.
- Routers that report a ready-made rate (Tenda `wanDownFlux`, HiLink `CurrentDownloadRate`) are already averaged by the
  router. Note the unit (KB/s or bytes/s) and convert: `KB/s × 8 / 1000 = Mbps`.
- Show Mbps by default, because ISPs sell plans in Mbps. If someone wants MB/s, it's Mbps ÷ 8. Label units everywhere.

## Usage totals

Sum the counter deltas yourself and save them to disk per day, so totals survive a restart. When the server starts and
finds a saved last value, add the traffic that happened while it was off (if the counter didn't reset). Test the
fresh-start case: the first real reading must count.

## Capacity (plan speed)

Routers rarely know it, because ISPs shape upstream. Options, from best to worst:
1. DSL sync rate (`DownstreamCurrRate`). It's real and free, but it's the line's speed, not the plan.
2. A scheduled speed test (Cloudflare `speed.cloudflare.com/__down?bytes=50000000` and `__up`). Each test uses about
   65 MB, about 3 GB a day at every 30 minutes, so make it opt-in and say so.
3. Ask the person for their plan speed.

The speed test's own traffic shows up in live speed and averages, so expect a spike after each test.

## Ratings used in the dashboards

| Metric | Good | Fair | Poor | Notes |
|---|---|---|---|---|
| Fiber RX power (GPON) | −24 to −8 dBm | −26 to −24, or above −8 (too strong) | below −26 | The router's own range (`opticTxRxRef`) is usually −27 to −8. |
| Router temperature | under 60 °C | 60–70 | over 70 | |
| Router CPU | under 60 % | 60–80 | over 80 | Spikes are normal. Alert only when it's sustained. |
| Router memory | under 70 % | 70–85 | over 85 | |
| Wi-Fi client RSSI | over −55 excellent, over −67 good | over −75 | −75 or lower (weak) | Shown as 4/3/2/1 signal bars. |
| Internet ping | under 80 ms | | over 80 ms | Pinging the router itself should be under 20 ms. |
| Packet loss | under 2 % | | 2 % or more | Over the last ~150 pings. A loss "spell" starts at 10 % of the last 30 and ends below 3 %. |
| Outage | | | 3 failed pings in a row | Ping more than one target (1.1.1.1 and 8.8.8.8) before calling it an outage. |
| DSL noise margin | 6 dB or more | | under 6 dB | Low margin means resyncs and drops. |
| 4G RSRP | over −90 dBm | −90 to −100 | under −100 | Flag poor only after ~60 s, because the signal swings. |
| 4G SINR | over 10 dB | 0–10 | under 0 | |
| Line busy | | | over 85 % of capacity for 30 s | Offices: one device using over 60 % of a line's upload is a "hog". |

Put the rating in words next to the number (a "Good signal" pill), and add a tooltip that says what the metric is.
People don't know what −21.8 dBm means.

## Wi-Fi channel advice

- 2.4 GHz channels overlap up to 4 apart. An "empty" channel next to a loud neighbour isn't clear. Score each candidate
  (1, 6, 11) by every neighbour's power: `10^(rssi/10)`, weighted by `(5 − |channel distance|) / 5`.
- 5 GHz: same channel counts fully, and the same 80 MHz block counts half.
- Only suggest a change when the best channel's score is under half of the current one. Faint networks (−89 dBm and
  below) barely matter, so don't flag them as a crowded channel.
- Check the real neighbours before advising a change: once, the quietest-looking channel was worse than the current one.

## What not to promise

- **Per-device download totals** on routers that don't classify downstream traffic (Huawei ONT).
- **"Speed" from Wi-Fi link rate.** Call it link speed, and explain that it's capacity, not use.
- **USB free space** when the router doesn't report it. Show "—" and a tooltip saying why.
