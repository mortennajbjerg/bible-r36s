# Credits and licenses

## Code and design

Copyright (c) 2026 Morten Najbjerg. Released under the [MIT License](LICENSE).

Bundled third-party code:

- [stb_truetype.h](native/stb_truetype.h) by Sean Barrett — public domain / MIT.
- `native/sdl_min.h` and `native/sdl_stub.c` — minimal SDL2 declarations and a
  link-time stub written for this project (MIT, same as the rest of the code).
- DejaVu fonts — bundled in `native/fonts/`, see
  [native/DejaVu-LICENSE.txt](native/DejaVu-LICENSE.txt). The license file is
  included in the built app package.

## Bible translations

**This repository does not contain any Bible translation data files, and no
script downloads translations for you.** You find and download the translations
yourself, save the JSON files in `.cache/` on your own machine, and the build
scripts read only those local files. `.cache/` and `dist/` are ignored by Git.
See the README for the download and placement steps.

| Translation | ID | Expected cache file | License notes | Where to locate |
|---|---|---|---|---|
| King James Version (1769) | KJV | `.cache/kjv.json` | Public domain in most jurisdictions; in the UK, Crown copyright / Letters Patent restrictions may apply — check local law | getbible.net v2 JSON, source `kjv` |
| World English Bible | WEB | `.cache/web.json` | Public domain ("World English Bible" is a trademark of eBible.org) | getbible.net v2 JSON, source `web` |

Notes:

- **King James Version**: public domain in most jurisdictions. In the United
  Kingdom, Crown copyright / Letters Patent restrictions may apply to the
  Authorized Version — check the law where you are. This project does not
  provide legal advice.
- **World English Bible** is public domain. "World English Bible" is a
  trademark of eBible.org; modified texts may not use that name. The wording
  of the text is unchanged here; only whitespace is normalized when the data
  file is built.
The README banner and screenshots show short excerpts from the public-domain
World English Bible inside the app.
