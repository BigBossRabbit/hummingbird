---
name: hummingbird-index
description: "Hummingbird index: the skills the plugin generated and how to open them."
---

# Hummingbird — index

This plugin turns your **TikTok liked and favourited videos** into generated
Hermes skills, incrementally, from saved-item DATA only.

## The three tools

| Tool | Use it for |
|---|---|
| `hummingbird_import` | Run the pipeline: `items` (inline array) or `path` inside `import_dir` (TikTok `user_data_tiktok.json` export, `saved_items.json`, or a text file of video links). No args = read `import_dir/saved_items.json`. |
| `hummingbird_status` | Read-only state: last run, ledger counts, generated + registered skills, pending review items. |
| `hummingbird_review` | Read-only, item by item: caption head, category, two-track assessment, the generated skill. Read before registering. |

## How generated skills are named

Each generated skill is registered namespaced as `hummingbird:<name>` and is
listed by `hummingbird_status` / `hummingbird_review`. Load one with:

```
skill_view("hummingbird:<name>")
```

Registration is off by default (`register_generated_skills: false`): the files
are written and reviewable first. A plugin reload re-registers everything
generated before it from the plugin registry.

## Where things live

- Imported item set, ledger, generated skills, assessment output:
  `<hermes home>/plugin-data/hummingbird/`
- Settings (Desktop → Plugins → hummingbird): `import_dir`, `enrich`
  (`llm` | `rules`), `llm_max_items`, `generate_limit`,
  `register_generated_skills`.

## Input schema reminder

```json
[{"id": "7400000000000000001",
  "url": "https://www.tiktok.com/@someone/video/7400000000000000001",
  "author": "someone", "caption": "caption text #tag", "hashtags": ["tag"],
  "saved_at": "2026-11-01 09:00:00", "kind": "liked"}]
```

TikTok's "Download your data" JSON (`user_data_tiktok.json`) works as `path`
directly — `FavoriteVideoList` / `LikeList` entries in the saved and liked
sections parse; unrelated lists in the export are never parsed.
