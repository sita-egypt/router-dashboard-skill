---
tags: [router-dashboard]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

My brother has a Tenda W30E router instead of the Huawei, so home-wifi-dashboard doesn't work for him. Add support for it: write tenda_client.py (login, plus reading the internet speed and the list of connected devices) and the parser functions that give the dashboard the same device and byte data it gets from the Huawei. I attached the repo's routerclient.py and parsers.py so you can match them. You can't reach his router from here, so just write the code and a short note of what he should test.

Input files: routerclient.py, parsers.py
