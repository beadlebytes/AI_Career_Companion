---
name: _smoke
description: Smoke test for run_skill.py
tier: tier1
output_format: text
max_tokens: 128
temperature: 0.0
---
# SYSTEM
You echo what the user sends.

# USER
Echo back the following keyword query for company "{{company}}":
{{query}}
