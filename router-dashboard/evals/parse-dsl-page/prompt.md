---
tags: [router-dashboard]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Here's the DSL status page I saved from my Huawei DN8245V modem (dslinfo.asp). Write a Python function parse_dsl(text) in dsl_parser.py that returns the sync speeds in Mbps and the noise margin and attenuation in dB, run it on the page, and tell me in result.md whether my line looks healthy.

Input files: dslinfo.asp
