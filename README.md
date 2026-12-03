# corpus.o

CORE, the writing desk plugin for Obsidian, built to run on both desktop and Android.

Version 0.3.0. Ported from CORE 0.2.0 (desktop only).

## What changed from 0.2.0

All features work the same on the laptop. On a phone or tablet:

| Feature | Phone |
|---|---|
| Desks, Cadre, Massline, calendar, projects, project desks, Tomorrow, Help, What next / Write / Read, timer, capture, inbox, piece panel | Works |
| Ask Claude, Tweak, the prompt buttons | Opens `https://claude.ai/new?q=…` instead of `claude://…`, and the prompt is still copied to the clipboard. Whether Android hands this to the Claude app or the browser is untested |
| Backup to Google Drive | Hidden. Renames made on the phone are still journaled, so the laptop's next backup replays them, provided `data.json` syncs |
| Desk scripts (Scripts menu, Scripts box, review, new sources) | Hidden |
| Export to Word (Pandoc) | Hidden |
| Global capture key (Ctrl+Alt+N) | Off |
| Layout | Phone styles at the end of `styles.css`: one column, smaller top bar |

The code is the same single `main.js`, with a `DESKTOP` flag (from Obsidian's `Platform.isDesktopApp`) guarding the features listed above. Node and Electron modules are loaded only inside those functions, so the plugin loads on mobile.

## Install

The plugin id stays `core`, so it replaces the existing plugin in place and keeps its settings, hotkeys and state.

1. Copy `main.js`, `manifest.json` and `styles.css` into `CORE/.obsidian/plugins/core/`, overwriting the old ones. Leave `data.json` where it is.
2. Reload Obsidian on the laptop.
3. Sync the vault to the phone, including the `.obsidian` folder. Then turn on community plugins in Obsidian on Android and enable CORE.

Never commit `data.json`, `log.txt` or the backup manifest. `.gitignore` excludes them.

## Sync caution

`data.json` holds CORE's settings and its running state: activity for the calendar tints, the timer and the backup journal. Both devices write to it. If both write it between syncs, the sync tool keeps one copy (Syncthing writes a `.sync-conflict` file), and the other device's recent state is lost. Settings and notes are unaffected. Let a sync finish before switching devices.
