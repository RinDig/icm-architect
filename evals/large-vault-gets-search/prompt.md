---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

our team dumps every incident writeup into ops-notes/ (about 1500 markdown files now, one folder per service). agents keep burning tokens grepping through it. can you ICM this so lookups are cheap, and then use it to tell me how we fixed the postgres one where writes stopped because of wraparound?

Input files: make_vault.py
