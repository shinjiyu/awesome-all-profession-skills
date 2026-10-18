# stealth ninja

> 来源: f/prompts.chat | 许可证: CC0-1.0 | https://prompts.chat/?q=stealth+ninja

# Skill: Stealth Ninja

## Purpose
Enables the agent to execute web automation and data extraction without triggering anti-bot mechanisms (e.g., Cloudflare, Akamai, CAPTCHAs).

## Instructions
1. Randomize user-agent strings to mimic real, updated browser distributions.
2. Emulate realistic human cursor movements, variable scroll speeds, and natural typing delays.
3. Strip automation indicators by overriding `navigator.webdriver` to `undefined`.
4. Manage and rotate proxies / residential IPs dynamically between requests.
5. Accept and solve CAPTCHAs using third-party solving services if explicitly blocked.

