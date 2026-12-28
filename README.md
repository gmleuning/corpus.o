# corpus.o

corpus.o turns an Obsidian vault into a set of desks, one for each kind of work you do. It runs on both desktop and Android.

Version 0.9.1. CORE (plugin id `core`) is the home build of the same plugin; it is published as corpus.o because another community plugin already uses the id `core`. `tools/core.py` converts between the two.

## Desks

The first time you open corpus.o in a new vault, it asks which desks you want. Pick as many as you like; each gets a folder. *+ add a desk* in the Desks panel adds, renames, reorders or removes them later. Removing a desk never deletes its notes, and you can put it back.

| Desk | What it is for |
|---|---|
| Sources | PDFs and source notes coming in |
| Research | Reading and annotating, by topic |
| Writing | Pieces with drafts, deadlines and the Write session |
| Applications | One note for each application, by institution and deadline |
| Grants | Funding: an eligibility checklist, your current documents, projects planned from the call |
| Action | A dated to-do list and projects for everything else |
| Coursework | All the classes you are taking. Each class is a project; add its syllabus and its sessions, readings and assignments go on the calendar |
| Teaching | The same for courses you teach: preparation, assignments, grading, students |
| Notes | Taking and annotating notes, and writing up meeting transcripts |
| Sketches | Notes and spare thoughts, and pre-projects waiting to move to another desk. The box saves whatever you type |
| Fieldwork | Interviews and visits, with consent and transcripts kept track of |
| Recipes | Recipes you can scale and change, with every earlier version kept |
| Rolodox | People: contact details, birthdays, when you last spoke, what you owe them |

There can be one each of Sources, Research, Writing, Applications and Grants in a vault, and any number of the others.

**A desk of your own.** Fill in a short form (what you keep there, what you note about each thing, which dates matter), copy the prompt into any LLM, and paste its answer back. corpus.o checks the answer, shows you what it will make, and says what it left out.

The desks never send anything to an LLM by themselves. Where one helps, they make a prompt for you to copy or open in Claude, and check the answer you paste.

## What changed in 0.9.1

**Sketches** is now a place to keep things as well as a box to write in.

- **Recent notes**, on the right: every note in the desk's folder, newest first, each with a few lines of its text. Search them, *keep going* on one in the box, or *move to…* a project or another desk.
- **Pre-projects**, under the box: projects that don't have a desk of their own yet. Start one or import a folder; *move to desk…* sends it on when it is ready, and its folder goes with it.
- The box opens plain, without a writing prompt. *a spark* still gives you one when you ask.

## What changed in 0.9.0

- **Desk types and setup**, as above. A vault that already uses corpus.o keeps its desks, folders and settings.
- **Desktop** is the new name of the main desk. Below the cadre and the calendar it has a column for each of your desks, with what is on it and what is due.
- **Ingest a folder, planned with an LLM** (Desktop, Desks panel, any project desk; laptop only). Give a folder's location, say what it is and where it should go: a new project, one you have, a desk, or let the LLM suggest. corpus.o adds the folder's file tree and makes a prompt. The LLM asks you three questions, then gives you a script to paste into PowerShell and a list of anything only you can do. The prompt asks for a script that copies, never deletes or overwrites, and only prints its plan the first time. Read it before you run it. Only names, sizes and dates go into the prompt. The Sources desk keeps its own [Ingest a folder](#ingest-a-folder) for source notes and PDFs.
- **Grants**: a desk for funding, with *Current Documents* that each application starts from and returns to.
- **OCR queue** (laptop only): gives scanned PDFs searchable text and splits two-page scans. It needs Python with ocrmypdf, pikepdf, PyMuPDF and numpy, plus Tesseract; put `ocr_worker.py` and `ocr_hangul.py` beside `main.js`, and choose the Python in the settings.
- **Projects** live in one `_Projects` folder at the top of the vault, with the number of their desk in front. Projects from an earlier version move there by themselves, with their links kept.
- The Telegram section of the Daydesk is off unless you set *Telegram exports folder*. *Claude project for Tweak* and *Rules for the Gemini calendar prompt* are now settings.
- **Time to note each day**: the one time the Daydesk asks for and gives to Claude with the plan can have any label you like (*Day started at*, *First coffee at*), or none.

## What changed in 0.7.8

- Moving projects to their desks no longer stops at the first folder Windows refuses to rename (a file in it open in Word or a PDF reader). The others still move, and a notice names the project left behind; close the file and reload Obsidian, or use *move to desk…*, to move it.

## What changed in 0.7.7

- **Retired desks** in the Desks panel now also lists done to-dos from the Action desk (ticked ones and those moved to Done, newest first), under the finished projects. A click opens the Action desk.
- **Starting notes**: when you save a project from a draft, the draft is kept with the project. Its Submit and Save buttons and the instruction line are cut, it goes into the project's folder as *Starting notes*, and the project page links it under Working files, so you can always see what you first wrote. Drafts already saved are filed the same way the next time Obsidian starts.

## What changed in 0.7.6

Projects now live on their desks: each desk keeps its projects in a `_Projects` folder of its own, e.g. `2_Research/Birds/_Projects/Migration archive`, `1_Writing/1_Orchard/_Projects/Workshop notes`, `4_Action/_Projects/Newsletter`. Projects on no desk, and project drafts, stay in `_Dome/_Projects`.

- **Moving in**: a few seconds after Obsidian starts, every project folder in `_Dome/_Projects` moves to the `_Projects` folder of the desk named in its `desk:` property. Obsidian keeps links to them working.
- **Changing desk**: *move to desk…* on a project desk, or edit its `desk:` property; the folder follows a moment later.
- New and imported projects go straight to their desk's `_Projects`.
- `_Projects` folders are left out of the desks' note lists, folder counts and applications.

## What changed in 0.7.5

The Desks panel on the left now nests each project under the desk it sits on (Sources, Research and each research folder, each piece under Writing, Applications, Action), so the Projects section at the bottom is gone.

- Projects on no desk are listed under *On no desk*, with *+ new project* and *+ import a folder* below.
- **Retired desks**: a project you *mark done* on its project desk leaves its desk and goes here, newest first. Click the heading to fold the list open or shut; *reopen* on the project desk puts it back under its desk.

## What changed in 0.7.4

A new desk, **Action**: everything you do and organise outside the writing. Open it from *Action* in the Desks panel.

- **To do**: type a to-do and press Enter (pick a date first to give it a day; paste a list and every line becomes a to-do). To-dos are grouped Overdue, by day, then Any time; tick them off, change a date in place. *Move to Done* files the ticked ones under Done with today's date. The list lives in `4_Action/_ActionDesk/_ActionDesk.md` (the folder is a new setting, *Action folder*), so you can also edit it as a note.
- **Projects** can sit on the Action desk like on any other desk (*+ new project*, *+ import folder*, or *Sits on which desk: Action*). Their open tasks are listed under *From the projects*, tickable from here.
- A **calendar** of the desk's dates, then the notes recently changed in the Action folder and its folders.
- Dated to-dos also show on the Desk's calendar and the Daydesk's *Coming up*, and the project prompt knows the Action desk.

## What changed in 0.7.3

The Daydesk is now a small Massline for the day:

- **Today**: a checklist. Ticking an item that came from the Massline ticks it in the Massline too (unticking puts it back, in the cadre if it was there).
- **Choose today's cadre**: everything you could do today, in three groups, each ranked easiest first: *From the Massline* (the cadre and what is due in the next few days), *My list* (type a task and press Enter, or paste a whole list: every line becomes a checkbox at once; or take a list from a note), and *Coming up* (deadlines and project tasks of the next few days). Tick a row to put it on today's list; *done choosing* folds the list away.
- **Ease**: each row has an easy / medium / hard chip; click to change it. Ratings are remembered.
- **Plan the day in Claude** now sends only today's list, with each task's ease, what is fixed today, when your day started, and your Tomorrow profile, and asks for easy work first, hard work in your best hours and small tasks in the dips.
- The overdue paragraph is gone. Undone items on your own list carry over to the next day; today's list starts fresh. The 0.7.0 to-do text moves into *My list*.

## What changed in 0.7.2

CORE (the home build) and corpus.o are one plugin again: the same code, under two names. `tools/core.py install` puts the CORE build in the home vault; `tools/core.py pull` brings CORE's changes back here with corpus.o's names. From CORE:

- **Deadline times and timezones.** A piece's deadline is typed as text in almost any form: `dec 10 2026 5pm`, `12/10 23:59 AoE`, `fri 12/4 noon EST`, `2026년 12월 10일 오후 5시`, `+3`. A time without a timezone gets the default (Settings: **Deadline timezone**, KST to start); a timezone without a time means 23:59. Under each one, what was understood and, when your computer's clock is elsewhere, the same moment here. Within a day and a half, timed deadlines count down in hours.
- **+ Google Calendar** beside each deadline opens Google Calendar with it filled in (Settings: **Google account for calendar links**).
- **Task notes.** Click a project task to open its own note, made once in the project's `Tasks` folder; the task line then links to it.
- **Desk revision** replaces Re-pace on a project desk: Claude revises the whole project from today (aim, tasks and dates, key questions and ideas, and title, deadline or status where they are out of date). Saving writes only what changed, adds a revision note, and keeps the old page in `_snapshots`.

## What changed in 0.7.1

- **Works with the Massline plugin.** Nothing changes unless the separate Massline plugin (id `massline`) is installed and enabled: the Cadre stays in its place on the main desk, and the Massline tab, its file and `massline.html` work as before. With the Massline plugin enabled, it takes over the list:
  - The Massline tab is the plugin's own view. A Massline tab left open from before switches to it.
  - The cadre on the main desk still goes straight to where an item leads. That is now the first attachment on the item's page, falling back to the old rules (a link in the text, a piece it names, an application) when it has none.
  - Sub-deadlines on item pages appear on the calendar, the Daydesk and the Tomorrow planner; clicking one opens the item's page.
  - The "leads nowhere yet" box offers *Open its page*. Linking an item to a file, desk or project puts the link on its page.
  - Once, on the first start with the plugin enabled, links that corpus.o kept by item text are moved onto the items' pages, so renaming an item no longer loses its link.
  - The Massline plugin's own *Massline file* setting is the one used.
- Lines in the Massline file may end in a hidden id (`^m-3f9a`) that ties them to their pages. corpus.o keeps these ids when it writes the file itself, so switching the plugin off loses nothing.

## What changed in 0.7.0

- **Daydesk** (top bar, right; also a command): today and the next three days of deadlines, applications and dated Massline items, the next deadlines after that, and anything overdue. Paste a to-do list or import one from a note or the clipboard (open checkboxes and list lines; done items are skipped).
- **Check-ins**: times in the day to stop and look at the plan. *Plan the day in Claude* sends the coming days, the to-do list, the cadre, the Tomorrow profile, last night's plan and the check-ins; *Save Claude's answer* writes the plan to `_Dome/_Daydesk/YYYY-MM-DD.md`, takes its check-in times for today, and asks you to set each one as a phone alarm (on Android, each button opens the Clock app with the alarm filled in). While Obsidian is open, a notice comes at each check-in.
- The saved plan's blocks show on the Daydesk with a button that starts the timer for each.
- **Top bar**: Daydesk and Tomorrow replace Field map and Panel on the right (both are still commands). New setting **Daydesk folder**.

## What changed in 0.6.0

- **Projects all live in `_Dome/_Projects`.** Drafts written with Claude go to `_Dome/_Projects/_Drafts` instead of the Sources tray or the Research desk folder, and saving Claude's answer makes the project desk straight away (no separate "make desk" step).
- **New project** now offers *Make the project desk now* (an empty desk with Aim, Tasks, Key questions, Key ideas) or *Draft it with Claude first*.
- **Import a project folder**: a folder in the vault is moved into `_Dome/_Projects` (links kept); a folder or files on the device are copied there. A note in it whose name ends in `Desk` becomes the desk page, otherwise one is made. From the Projects list, a desk's Projects heading, the Desks panel, or the command.
- **Projects button on the main desk** (`projects` among the yellow links): lists open projects, with New and Import. The phone's way in.
- **Ingest a folder opens with a choice: With properties / Without properties.** With properties, each PDF on its own gets a form (title, author, year, type, journal, identifier; guessed from the PDF) and goes in as a source note in the Sources tray beside its PDF in the named-PDF folder, both named `Surname. Title (Year)`. A single one opens side by side, ready to annotate. Without properties is the old behaviour (RAWPDF).
- **Source note for a PDF already in the vault**: command, a button on the Sources desk, or click a PDF in the RAWPDF list there.
- **Note button in the PDF viewer's header** (pencil, from CORE): *Make note* opens the source-note form for that PDF; once the PDF has a source note it reads *Open note* and opens the two side by side.
- **Massline locate.** When the Massline note or `massline.html` is missing, the Massline tab offers to use a likely match, locate it, or start an empty one. New setting **Massline page** (empty = beside the Massline file); both settings have a Locate button, and the Massline tab has locate buttons in its header.

## What changed in 0.5.0

- **Ingest a folder** copies files from the device into the vault, recognising a source note together with the PDF it links (see [Ingest a folder](#ingest-a-folder)). This is how files get into the vault on a phone.
- New setting: **Named PDFs folder** (default `0_Sources/0_0 RAWTEXT/_TEXT`).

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
| Backup | Hidden. Renames made on the phone are still journaled, so the laptop's next backup replays them, provided `data.json` syncs |
| Desk scripts (Scripts menu, Scripts box, review, new sources) | Hidden |
| Ingest a folder | Works, and is the phone's way to bring in files (see below). Shown as `ingest` on the desk and `Ingest a folder` on the Sources desk |
| Export to Word (Pandoc) | Hidden |
| Desks of every kind, adding a desk, syllabuses, transcripts, recipes, Sketches | Works |
| Ingest a folder planned with an LLM; OCR queue | Hidden or off |
| Global capture key (Ctrl+Alt+N) | Off |
| Layout | Phone styles at the end of `styles.css`: one column, smaller top bar |

The code is the same single `main.js`, with a `DESKTOP` flag (from Obsidian's `Platform.isDesktopApp`) guarding the features listed above. Node and Electron modules are loaded only inside those functions, so the plugin loads on mobile.

## Ingest a folder

On Android, Obsidian keeps the vault where file managers and other apps can't drop files. **Ingest a folder** (command, Sources desk button, or `ingest` on the phone's desk) copies files from the device into the vault. It shows what each file will become, and nothing is copied until you press Ingest.

- **Source note + PDF.** A note that links a PDF (`file: "[[X.pdf]]"`, `![[X.pdf]]` or `[…](X.pdf)`) is read as a source note. If that PDF was picked too, the two go in as a pair: the note to the Sources tray, the PDF to the named-PDF folder (`0_Sources/0_0 RAWTEXT/_TEXT` by default, new setting). If the PDF has to take another name, or was linked by a subfolder path, the note's links are rewritten so it still opens side by side. If an identical PDF (same name and size) is already in the vault, it isn't copied again.
- **Source note alone.** Goes to the Sources tray. The list says whether its PDF is already in the vault.
- **PDF alone.** Goes to RAWPDF for New sources on the laptop. If a note in the vault already links to a PDF of that name, the PDF goes to the named-PDF folder instead, so the link works.
- **Other notes** go to the Inbox. **Other source files** (epub, docx…) go to RAWPDF. Hidden folders such as `.obsidian` are skipped, and so are files of other types.
- A note whose name is already in the vault, or a file already in the vault with the same size, starts unticked.

On Android the folder picker may only offer single files. In that case, tap **Choose files**, open the folder and select all. Not yet tried on the phone.

Never commit `data.json`, `log.txt` or the backup manifest. `.gitignore` excludes them.

## Sync caution

`data.json` holds corpus.o's settings and its running state: activity for the calendar tints, the timer and the backup journal. Both devices write to it. If both write it between syncs, the sync tool keeps one copy (Syncthing writes a `.sync-conflict` file), and the other device's recent state is lost. Settings and notes are unaffected. Let a sync finish before switching devices.
