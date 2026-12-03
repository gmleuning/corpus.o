# corpus.o

corpus.o, the writing desk plugin for Obsidian, built to run on both desktop and Android.

Version 0.4.0. Formerly called CORE (plugin id `core`); renamed in 0.4.0 because another community plugin already uses the id `core`.

## What changed in 0.4.0

- Plugin id is now `corpus-o` and the name is `corpus.o`. Obsidian keeps plugins in a folder named after the id, so it now lives in `.obsidian/plugins/corpus-o/`.
- CSS classes and view types use the prefix `corpus-` instead of `core-`.
- New paragraph links are written as `obsidian://corpus-o?…`. Links already in your notes that start `obsidian://core?…` still work.
- The log and the backup manifest are kept in the plugin's own folder, wherever that is.

## Moving from CORE (id `core`) to corpus.o

Obsidian sees corpus.o as a new plugin, so settings, hotkeys and state don't carry over by themselves.

1. Close Obsidian on the laptop.
2. Create `.obsidian/plugins/corpus-o/` and copy `main.js`, `manifest.json` and `styles.css` into it.
3. Move `data.json`, `log.txt` and `backup-manifest.json` from `.obsidian/plugins/core/` into `.obsidian/plugins/corpus-o/`, then delete the old `core` folder.
4. Open Obsidian, enable corpus.o under Community plugins, and set your hotkeys again (they were saved under the old id).
5. Any desk tabs left open from before show as closed views. Close them and open the desk again.
6. Sync the vault to the phone, including the `.obsidian` folder, and enable corpus.o there.

## What works on a phone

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

Never commit `data.json`, `log.txt` or the backup manifest. `.gitignore` excludes them.

## Sync caution

`data.json` holds corpus.o's settings and its running state: activity for the calendar tints, the timer and the backup journal. Both devices write to it. If both write it between syncs, the sync tool keeps one copy (Syncthing writes a `.sync-conflict` file), and the other device's recent state is lost. Settings and notes are unaffected. Let a sync finish before switching devices.
