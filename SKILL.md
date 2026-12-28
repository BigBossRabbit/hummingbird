---
name: hummingbird
description: "Turn your TikTok likes and favourites into reusable Hermes skills."
version: 1.0.0
author: "BigBossRabbit"
platforms: [darwin, linux, windows]
license: MIT
tags: [tiktok, likes, bookmarks, skills, automation, export]
---

# Hummingbird

Turn the videos you liked or favourited on TikTok into reusable Hermes AI
skills — no TikTok developer app, no access token, no browser automation in
the plugin.

**Data-in.** The plugin takes saved-item DATA: an inline `items` array the
agent collected with Hermes's own browser tool, or a file you point it at —
TikTok's "Download your data" JSON export (`user_data_tiktok.json`), a
`saved_items.json` array, or the TXT export lines. The plugin never touches
TikTok, a browser profile or a cookie store.

## When to Use

- You want your liked / favourited TikTok videos turned into runnable Hermes
  skills.
- You need a refreshed skill library from new likes on a schedule.
- You want a local pipeline that never asks you to register a TikTok app.

## What it does

1. **Import** — `hummingbird_import` loads the saved items (file or inline).
2. **Map** — each item becomes a skill identity (name, description, topics).
3. **Categorize** — weighted keyword matching into the fixed domain set
   (15 domains: AI & ML, Bitcoin & Lightning Network, Privacy & Security, Finance & Trading, Development Tools, Social Media, Health & Wellness, Travel & Exploration, Voice & Audio, Video & Streaming, Education & Learning, Gaming & Entertainment, Food & Cooking, Home & DIY, Creative & Design).
4. **Assess** — two tracks: worth integrating into your own makeup, and
   business-opportunity value.
5. **Generate** — Jinja2 renders `SKILL.md` files; registration is opt-in
   (`register_generated_skills`).

Everything is incremental: a persistent seen-ledger means a video you already
processed is never processed again.

## Input shapes

Normalized item schema (`saved_items.json` or inline `items`):

```json
{
  "id": "7400000000000000001",
  "url": "https://www.tiktok.com/@someone/video/7400000000000000001",
  "author": "someone",
  "caption": "caption text #tag",
  "hashtags": ["tag"],
  "saved_at": "2026-11-01 09:00:00",
  "kind": "liked"
}
```

Accepted files when you pass `path`:

- **TikTok data export** — `user_data_tiktok.json` from "Download your data"
  (JSON): `FavoriteVideoList` and `LikeList` entries (`{"Date", "Link"}`)
  in the saved and liked video sections. Unrelated lists in the same export
  (comments, searches, browsing history, ...) are never parsed.
- **saved_items.json** — the normalized array above.
- **TXT export** — the export's date + link lines, or one TikTok URL per line.

## Prerequisites

- Python 3.11+ and `jinja2` (installed by Hermes for the plugin path:
  `pip install -r requirements.txt` for the standalone path).
- No TikTok account connection, no API key, no OAuth client.

## How to Run

Install the plugin and ask the agent to refresh your skill library from your
TikTok likes — it calls `hummingbird_import`. Or, from the repo (standalone
engine, no Hermes):

```bash
cat > ./data/saved_items.json <<'JSON'
[{"id": "7400000000000000001", "caption": "Example #tag"}]
JSON
python3 scripts/map_items_to_repos.py --data-dir ./data
python3 scripts/categorize_repos.py ./data/new_items.json ./data/categorized_items.json
python3 scripts/assess_repos.py ./data/new_items.json ./data/opportunities.json
python3 scripts/generate_skills.py ./data/categorized_items.json ./generated_skills --template plugin_skill.md.j2
```

## Security Notes

- **No network calls of its own** — no HTTP client in the plugin, no
  telemetry. Optional LLM enrichment goes through the Hermes host (`ctx.llm`)
  with host-owned credentials; `enrich: rules` disables it.
- **Reads only a file inside the owner-selected `import_dir`** (a path
  outside it, symlinks followed, is refused; Hermes' file-read protections
  apply; inline `items` need no folder).
- **No stored credentials.**
- **Nothing is uploaded** (except the optional LLM enrichment).
- All runtime data lives under `plugin-data/hummingbird/`; nothing personal is
  committed.

## Troubleshooting

- **"import_not_found"** → the `path` you passed does not exist.
- **"import_invalid"** → the file is not one of the accepted shapes (no
  FavoriteVideoList / LikeList entries, an entry with no usable link, an
  item with no id/url).
- **0 new items** → the seen-ledger already has every item; nothing was
  reprocessed.
- **Skills not loadable** → `register_generated_skills` is off by default;
  read `hummingbird_review` first, then turn it on.

## Pitfalls

- The export carries **only the link and date** — no captions. Feed inline
  items (captions) when you want rich topics.
- The export layout has shifted over the years — the loader walks the JSON
  tree for the `FavoriteVideoList` / `LikeList` section keys only, so a
  moved section still parses and unrelated lists are never read as items.
- The ledger keys on the numeric video id, so re-exporting is safe.

