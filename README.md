<p align="center">
  <img src="assets/banner.png" alt="Bible for R36S — an offline Bible reader on a purple R36S handheld" width="100%">
</p>

# Bible for R36S

> [!IMPORTANT]
> **This is a vibe-coded hobby project.** It was built iteratively with AI
> assistance and comes with **no guarantees** — no warranty of correctness,
> fitness for any purpose, or long-term support. Expect rough edges and bugs;
> use it at your own risk.

A fast offline Bible reader for the **R36S** handheld. One native SDL2 binary:
no browser, no Wi-Fi, no accounts. Bible texts are **not** included and **are
not downloaded for you**; you fetch the translations yourself.

**License:** [MIT](LICENSE) — free and open for everyone to use, modify, share
and redistribute, including commercially.

## Screenshots

| Reading | Menu, themes & text size | Books |
|---|---|---|
| ![Reading screen](assets/screenshots/read.png) | ![Menu screen](assets/screenshots/menu.png) | ![Books screen](assets/screenshots/books.png) |
| **Chapters** | **Translations** | **Help & controls** |
| ![Chapters screen](assets/screenshots/chapters.png) | ![Translations screen](assets/screenshots/versions.png) | ![Help screen](assets/screenshots/help.png) |

## 1. Get the repository

```bash
git clone https://github.com/mortennajbjerg/bible-r36s
cd bible-r36s
```

## 2. Download a translation yourself

This project contains no Bible text and has **no script that downloads
translations for you**. Download a getbible v2 JSON file yourself and save it
inside the repository in `.cache/`:

| Translation | Where to locate it | Save as |
|---|---|---|
| **KJV** (King James Version) | <https://api.getbible.net/v2/kjv.json> | `.cache/kjv.json` |
| **WEB** (World English Bible) | <https://api.getbible.net/v2/web.json> | `.cache/web.json` |

Other freely distributable translations in getbible v2 JSON format can also be
placed in `.cache/` if you add them to `VERSIONS` in `tools/build.py`. Only use
translations whose license allows you to copy and use them.

## 3. Build the app

```bash
python3 tools/build_app.py
```

This reads the JSON files you placed in `.cache/` and creates
`dist/bibel-r36s-standalone.zip` and `dist/standalone/bibel/bible.dat`.
To build only one translation (using its build ID), run for example:

```bash
python3 tools/build_app.py <id>
```

An unknown ID prints the available IDs. Running without arguments includes
every translation whose JSON file is present in `.cache/`.

## 4. Put it on the R36S

Unzip `dist/bibel-r36s-standalone.zip` into `/roms/ports/` on the SD card.
If the card is mounted on Linux or macOS you can also run:

```bash
python3 tools/build_app.py --install
# custom card path: BIBEL_SD=/path/to/card python3 tools/build_app.py --install
```

On Windows, copy the zip contents to the card manually (or set `BIBEL_SD`).
Then start **Bible** from the Ports menu.

### Where files go on the R36S

```text
/roms/ports/
├── Bibel.sh                 # launcher
└── bibel/
    ├── bibel.aarch64        # app binary
    ├── bible.dat            # ← generated from your JSON files; app data
    ├── bibel.gptk
    ├── fonts/
    └── ...
```

The app reads **only** `bible.dat`. The raw translation JSON never goes on
the R36S — it stays on your computer in `.cache/`. If you already have a
`bible.dat`, copy it to `/roms/ports/bibel/bible.dat` next to
`bibel.aarch64`.

## Controls

| Input | Action |
|---|---|
| D-pad ◀ / ▶ | Previous / next chapter |
| D-pad ▲ / ▼ | Scroll one line (next chapter at the end) |
| L1 / R1 | Previous / next page |
| Y / X | Next / previous translation |
| A | Choose book, chapter or verse |
| B | Menu / back |
| Select | Cycle theme: Light, Dark, Catppuccin Latte/Frappé/Macchiato/Mocha |
| L2 / R2 | Smaller / larger text (17–40 px) |
| Start | Menu: books, chapters, go to verse, translation, theme, text size, help, quit |

Text lines are capped at 66 characters at every text size. Position,
translation, text size and theme are saved automatically.

## Optional: static site and EPUB

```bash
python3 tools/build.py          # uses the JSON files already in .cache/
python3 tools/build.py <id>     # one translation
python3 tools/serve.py          # preview at http://localhost:8080
```

Output goes to `dist/site/` and `dist/epub/`.

## Requirements

- **Python 3** on Linux, macOS or Windows (x86_64 or arm64)
- Network access on the first build to download Zig (stored in `.cache/zig`)
- No compiler, SDL or font packages needed: the fonts are bundled in
  `native/fonts/`, and the app is cross-compiled by Zig
- On the R36S: the firmware's `libSDL2-2.0.so.0` and PortMaster (`gptokeyb` for
  gamepad controls)

On Windows the local self-test and screenshot step is skipped; the cross-built
app and zip are still produced. Building the app does not require the R36S to
be connected.

## Troubleshooting

- **`Missing translation source JSON`** — download a translation yourself and
  save it at the exact `.cache/<source>.json` path printed in the message.
- **`bible: cannot open …/bible.dat`** — `bible.dat` is missing; place it at
  `/roms/ports/bibel/bible.dat`.
- **`bible: wrong data format`** — `bible.dat` is corrupt; rebuild it.
- **Buttons do nothing** — make sure PortMaster/`gptokeyb` is installed and
  `bibel.gptk` sits next to `bibel.aarch64`.

## License

Code and design are released under the [MIT License](LICENSE): free and open
for everyone to use, copy, modify, merge, publish, distribute, sublicense
and/or sell. The software is provided **"as is", without warranty of any
kind** — see the LICENSE file for the full disclaimer.

Translation sources and license notes: [CREDITS.md](CREDITS.md).
