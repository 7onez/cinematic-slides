# ChatGPT / Codex plugin

`cinematic-slides/` is the ChatGPT and Codex plugin for this skill, and `marketplace.json` lists it. It lives in this hidden folder so that Codex, which skips hidden folders when it scans a cloned skill, doesn't find the skill twice.

- `plugin.json`: the plugin manifest (Agent Plugins 1.0, with ChatGPT listing details under `extensions.com.openai`).
- `assets/`: the listing logo and composer icon, made from `.claude-plugin/icon.png`.
- `skills/cinematic-slides/`: a **generated copy** of the skill at the repo root. Don't edit it. Change the root files, then run `python tools/build_chatgpt_plugin.py`.
