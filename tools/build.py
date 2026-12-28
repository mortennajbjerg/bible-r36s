#!/usr/bin/env python3
"""
Build the Bible app as a static website and EPUB library.

Translation source files are NOT downloaded by this script. Download the JSON
yourself from getbible.net (v2 format) or export/convert from CrossWire SWORD
modules, and save each file as .cache/<source>.json.
Check CREDITS.md for translation sources and license notes.

Output:
  dist/site/      static HTML site (works offline, also without JS)
  dist/epub/      one EPUB per Bible (for KOReader etc.)

Run:  python3 tools/build.py [ID ...]   (reads source JSON from .cache/)
"""

import html
import json
import os
import re
import shutil
import sys
import uuid
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, ".cache")
DIST = os.path.join(ROOT, "dist")
ASSETS = os.path.join(ROOT, "assets")

# ---------------------------------------------------------------- versions
# To add more Bibles, add a line here and run the script again.
# The license field documents the translation's copyright/license terms.
VERSIONS = [
    dict(
        id="kjv", src="kjv", lang="en", label="KJV",
        tag="KJV",
        title="King James Version (1769)",
        short="King James Version · classic English",
        epub="King-James-Version",
        license="Public domain in most jurisdictions (in the UK, Crown copyright / Letters Patent restrictions may apply — check local law)",
        credit="The Authorized (King James) Version, 1769 text, "
               "via CrossWire Bible Society and eBible.org.",
        source="https://ebible.org/eng-kjv2006/",
    ),
    dict(
        id="web", src="web", lang="en", label="WEB",
        tag="WEB",
        title="World English Bible",
        short="World English Bible · modern English, public domain",
        epub="World-English-Bible",
        license="Public domain (\"World English Bible\" is a trademark of eBible.org)",
        credit="The World English Bible, eBible.org / Michael Johnson. "
               "Free to copy, publish and use. Wording is unchanged; whitespace is normalized.",
        source="https://ebible.org/engwebp/",
    ),
]

VAT = "Old Testament"
NT = "New Testament"

# ---------------------------------------------------------------- helpers
def esc(text):
    return html.escape(text, quote=False)


def esc_attr(text):
    return html.escape(text, quote=True)


def clean_text(text):
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def source_path(ver):
    return os.path.join(CACHE, ver["src"] + ".json")


def load_source_json(src):
    """Load a translation source JSON that the user placed in .cache/."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, src + ".json")
    if not os.path.exists(path):
        raise SystemExit(
            "Missing translation source JSON: %s\n"
            "Download the translation yourself from getbible.net (v2 JSON) "
            "or export it from a CrossWire SWORD module, save it at that "
            "path, and run again." % path)
    with open(path, encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError as e:
            raise SystemExit("Invalid JSON in %s: %s" % (path, e))


def normalise(doc):
    """-> list of books: {nr, name, chapters: [[verse text|null, ...], ...]}"""
    books = []
    for b in doc["books"]:
        chapters = []
        for c in b["chapters"]:
            verses = c.get("verses") or []
            if verses:
                top = max(v["verse"] for v in verses)
            else:
                top = 0
            arr = [None] * top
            for v in verses:
                n = v["verse"]
                if 1 <= n <= top:
                    arr[n - 1] = clean_text(v["text"])
            chapters.append(arr)
        books.append(dict(nr=b["nr"], name=clean_text(b["name"]), chapters=chapters))
    return books


def chapter_seq(books):
    """Flat sequence of (book number, chapter) for previous/next links."""
    seq = []
    for b in books:
        for i in range(len(b["chapters"])):
            seq.append((b["nr"], i + 1))
    return seq


def page_name(nr, ch):
    return "b%02d-c%03d.html" % (nr, ch)


def book_page_name(nr):
    return "b%02d.html" % nr


# ---------------------------------------------------------------- site
def navbar(ver, books, cur_book=None, cur_ch=None, pos=None, root="", versions=None):
    """Top navigation. All links are relative to the version directory."""
    if versions is None:
        versions = VERSIONS
    out = ['<div class="navbar">']

    if cur_book is None:
        # book list / versions page
        out.append('<a class="nav" href="%sindex.html">All versions</a>' % root)
        idx = [v["id"] for v in versions].index(ver["id"])
        nxt = versions[(idx + 1) % len(versions)]
        out.append(
            '<a class="nav ver" href="%s%s/index.html">%s &#8644;</a>'
            % (root, nxt["id"], esc(nxt["tag"]))
        )
    else:
        out.append(
            '<a class="nav" id="booklist" href="%s">Books</a>'
            % book_page_name(cur_book)
        )
        if pos is not None:
            prev_p, next_p = pos
            if prev_p:
                out.append('<a class="nav" href="%s">&#9664;</a>' % prev_p)
            else:
                out.append('<span class="nav where">&#9664;</span>')
            out.append(
                '<span class="nav where">%s&nbsp;%d</span>'
                % (esc(books[cur_book]["name"]), cur_ch)
            )
            if next_p:
                out.append('<a class="nav" href="%s">&#9654;</a>' % next_p)
            else:
                out.append('<span class="nav where">&#9654;</span>')

        # switch version: same chapter in the next version (if it exists)
        idx = [v["id"] for v in versions].index(ver["id"])
        nxt = versions[(idx + 1) % len(versions)]
        out.append(
            '<a class="nav ver" id="verlist" href="%s%s/%s">%s &#8644;</a>'
            % (root, nxt["id"], page_name(cur_book, cur_ch), esc(nxt["tag"]))
        )

    out.append("</div>")
    return "".join(out)


def page_shell(title, body_html, css_path="../bibel.css", js_path="../enhance.js",
               head_extra="", body_attr="", lang="en"):
    return (
        "<!DOCTYPE html>\n"
        '<html lang="%s">\n<head>\n'
        '<meta charset="utf-8" />\n'
        "<title>%s</title>\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        '<link rel="stylesheet" href="%s" />\n'
        "%s"
        "</head>\n"
        "<body%s>\n"
        "%s\n"
        '<script src="%s"></script>\n'
        "</body>\n</html>\n"
    ) % (lang, esc(title), css_path, head_extra, body_attr, body_html, js_path)


def build_version_site(ver, books, root, versions):
    vdir = os.path.join(DIST, "site", ver["id"])
    os.makedirs(vdir, exist_ok=True)

    by_nr = {b["nr"]: b for b in books}
    seq = chapter_seq(books)
    seq_idx = {s: i for i, s in enumerate(seq)}

    # ---- versions page: book list
    ot = [b for b in books if b["nr"] <= 39]
    nt = [b for b in books if b["nr"] > 39]

    parts = [navbar(ver, by_nr, root=root, versions=versions),
             "<h1>%s</h1>" % esc(ver["title"]),
             '<p class="sub">%s &middot; %s</p>' % (esc(ver["short"]), esc(ver["license"]))]

    for heading, group in ((VAT, ot), (NT, nt)):
        if not group:
            continue
        parts.append("<h2>%s</h2>" % heading)
        parts.append('<ul class="books">')
        for b in group:
            n = len(b["chapters"])
            parts.append(
                '<li><a href="%s">%s</a><span class="count">%d %s</span></li>'
                % (book_page_name(b["nr"]), esc(b["name"]), n,
                   "chapter" if n == 1 else "chapters")
            )
        parts.append("</ul>")

    parts.append('<p class="foot"><a href="%scredits.html">Licenses and sources</a></p>' % root)
    parts.append('<p class="foot">The Bible &middot; read online or offline</p>')

    write(os.path.join(vdir, "index.html"),
          page_shell(ver["title"], "\n".join(parts), css_path="../bibel.css",
                     js_path="../enhance.js", lang=ver["lang"]))

    # ---- chapter pages
    for b in books:
        # book page with chapter picker
        prev_book = None
        next_book = None
        for i, ob in enumerate(books):
            if ob["nr"] == b["nr"]:
                if i > 0:
                    prev_book = books[i - 1]
                if i + 1 < len(books):
                    next_book = books[i + 1]
                break

        idx = [v["id"] for v in versions].index(ver["id"])
        nxt_ver = versions[(idx + 1) % len(versions)]

        nav = ['<div class="navbar">']
        nav.append('<a class="nav" href="%sindex.html">All versions</a>' % root)
        nav.append('<a class="nav" id="booklist" href="index.html">Books</a>')
        if prev_book:
            nav.append('<a class="nav" href="%s">&#9664; %s</a>'
                       % (book_page_name(prev_book["nr"]), esc(prev_book["name"])))
        if next_book:
            nav.append('<a class="nav" href="%s">%s &#9654;</a>'
                       % (book_page_name(next_book["nr"]), esc(next_book["name"])))
        nav.append('<a class="nav ver" id="verlist" href="%s%s/%s">%s &#8644;</a>'
                   % (root, nxt_ver["id"], book_page_name(b["nr"]), esc(nxt_ver["tag"])))
        nav.append("</div>")
        nav = "".join(nav)

        body = [nav,
                "<h1>%s</h1>" % esc(b["name"]),
                '<p class="sub">%s &middot; %d %s</p>'
                % (esc(ver["title"]), len(b["chapters"]),
                   "chapter" if len(b["chapters"]) == 1 else "chapters"),
                '<ul class="chgrid">']
        for i in range(len(b["chapters"])):
            body.append('<li><a href="%s">%d</a></li>' % (page_name(b["nr"], i + 1), i + 1))
        body.append("</ul>")
        body.append('<p class="foot"><a href="index.html">All books in %s</a></p>'
                    % esc(ver["label"]))
        write(os.path.join(vdir, book_page_name(b["nr"])),
              page_shell("%s – %s" % (b["name"], ver["label"]), "\n".join(body),
                         lang=ver["lang"]))

        for ci, verses in enumerate(b["chapters"]):
            ch = ci + 1
            key = (b["nr"], ch)
            i = seq_idx[key]
            prev_p = page_name(*seq[i - 1]) if i > 0 else None
            next_p = page_name(*seq[i + 1]) if i + 1 < len(seq) else None

            head = ""
            if prev_p:
                head += '<link rel="prev" href="%s" />\n' % prev_p
            if next_p:
                head += '<link rel="next" href="%s" />\n' % next_p

            nav = navbar(ver, by_nr, b["nr"], ch, pos=(prev_p, next_p),
                         root=root, versions=versions)

            chunk = [nav, '<h1>%s %d</h1>' % (esc(b["name"]), ch),
                     '<p class="sub">%s</p>' % esc(ver["short"]),
                     '<div class="text">']
            for vi, text in enumerate(verses):
                if not text:
                    continue
                vn = vi + 1
                chunk.append('<p class="v" id="v%d"><span class="vn">%d</span>%s</p>'
                             % (vn, vn, esc(text)))
            chunk.append("</div>")

            # chapter strip at the bottom
            chunk.append('<div class="navbar bottom">')
            chunk.append('<a class="nav" href="%s">Books</a>'
                         % book_page_name(b["nr"]))
            if prev_p:
                chunk.append('<a class="nav" href="%s">&#9664;</a>' % prev_p)
            else:
                chunk.append('<span class="nav where">&#9664;</span>')
            chunk.append('<span class="nav where">%s&nbsp;%d</span>'
                         % (esc(b["name"]), ch))
            if next_p:
                chunk.append('<a class="nav" href="%s">&#9654;</a>' % next_p)
            else:
                chunk.append('<span class="nav where">&#9654;</span>')
            chunk.append("</div>")

            chunk.append("<h2>%s</h2><ul class='chgrid'>" % esc(b["name"]))
            for k in range(len(b["chapters"])):
                cur = ""
                if k + 1 == ch:
                    cur = " style='font-weight:bold'"
                chunk.append("<li><a href='%s'%s>%d</a></li>" % (page_name(b["nr"], k + 1), cur, k + 1))
            chunk.append("</ul>")

            body_attr = ' data-ver="%s" data-book="%02d" data-ch="%03d" data-bookname="%s"' % (
                esc_attr(ver["id"]), b["nr"], ch, esc_attr(b["name"]))

            write(os.path.join(vdir, page_name(b["nr"], ch)),
                  page_shell("%s %d – %s" % (b["name"], ch, ver["label"]),
                             "\n".join(chunk), head_extra=head, body_attr=body_attr,
                             lang=ver["lang"]))


def build_root_site(versions):
    parts = [
        "<h1>The Bible</h1>",
        '<p class="sub">%d free translations &middot; works offline</p>'
        % len(versions),
        '<a class="big" id="resume" href="%s/%s">Read Genesis 1</a>'
        % (versions[0]["id"], page_name(1, 1)),
        "<h2>Versions</h2>",
        '<ul class="versions">',
    ]
    for v in versions:
        parts.append(
            '<li><a href="%s/index.html"><strong>%s</strong><em>%s</em></a></li>'
            % (v["id"], esc(v["label"]), esc(v["short"]))
        )
    parts.append("</ul>")
    parts.append('<p class="foot"><a href="credits.html">Licenses and sources</a></p>')
    parts.append('<p id="jsnote" class="foot">Tip: use the arrow keys to change chapter. '
                 "+ and &minus; change the text size, T switches the theme.</p>")
    write(os.path.join(DIST, "site", "index.html"),
          page_shell("The Bible", "\n".join(parts), css_path="bibel.css", js_path="enhance.js"))


def build_credits_site(versions):
    parts = ["<h1>Licenses and sources</h1>",
             '<p class="sub">You downloaded these translations from getbible.net '
             'into .cache/; they are not part of the source repository.</p>',
             '<ul class="books">']
    for v in versions:
        parts.append("<li><strong>%s</strong><br /><span class='count'>%s</span>"
                     "<br />License: %s<br />Source: <a href='%s'>%s</a></li>"
                     % (esc(v["title"]), esc(v["credit"]), esc(v["license"]),
                        esc_attr(v["source"]), esc(v["source"])))
    parts.append("</ul>")
    parts.append("<p class='foot'>See CREDITS.md in the source repository for full "
                 "source and license notes.</p>")
    parts.append('<p class="foot"><a href="index.html">Back</a></p>')
    write(os.path.join(DIST, "site", "credits.html"),
          page_shell("Licenses and sources", "\n".join(parts),
                     css_path="bibel.css", js_path="enhance.js"))


# ---------------------------------------------------------------- epub
EPUB_CSS = """body { font-family: serif; line-height: 1.5; }
h1 { font-size: 1.5em; text-align: center; margin: 1em 0 0.2em 0; }
h2 { font-size: 1.1em; margin: 1.4em 0 0.4em 0; }
p.sub { text-align: center; font-size: 0.8em; color: #555; margin-top: 0; }
p.v { margin: 0 0 0.45em 0; text-indent: 0; }
span.vn { font-size: 0.62em; vertical-align: super; color: #a3722f; margin-right: 0.3em; }
.titlepage { text-align: center; margin-top: 25%; }
.titlepage h1 { font-size: 1.8em; }
.titlepage p { font-size: 0.9em; color: #444; }
"""


def xhtml(title, body, lang="en"):
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<!DOCTYPE html>\n"
        '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="%s" lang="%s">\n'
        "<head><title>%s</title>"
        '<link rel="stylesheet" type="text/css" href="../style.css" /></head>\n'
        "<body>\n%s\n</body>\n</html>\n"
    ) % (lang, lang, esc(title), body)


def build_epub(ver, books):
    os.makedirs(os.path.join(DIST, "epub"), exist_ok=True)
    path = os.path.join(DIST, "epub", ver["epub"] + ".epub")
    uid = "urn:uuid:%s" % uuid.uuid5(uuid.NAMESPACE_URL, "bibel-r36s:" + ver["id"])
    lang = ver["lang"]

    files = {}          # name in zip -> bytes
    manifest = []
    spine = []
    nav_items = []

    title_body = (
        '<div class="titlepage"><h1>%s</h1><p>%s</p><p>%s</p></div>'
        % (esc(ver["title"]), esc(ver["short"]), esc(ver["license"]))
    )
    files["OEBPS/text/title.xhtml"] = xhtml(ver["title"], title_body, lang).encode("utf-8")
    manifest.append('<item id="title" href="text/title.xhtml" media-type="application/xhtml+xml"/>')
    spine.append('<itemref idref="title"/>')

    for b in books:
        sub = []
        for ci, verses in enumerate(b["chapters"]):
            ch = ci + 1
            name = "text/b%02d_c%03d.xhtml" % (b["nr"], ch)
            body = ['<h2>%s %d</h2>' % (esc(b["name"]), ch), '<p class="sub">%s</p>' % esc(ver["label"])]
            for vi, text in enumerate(verses):
                if not text:
                    continue
                body.append('<p class="v"><span class="vn">%d</span>%s</p>' % (vi + 1, esc(text)))
            files["OEBPS/" + name] = xhtml("%s %d" % (b["name"], ch), "\n".join(body), lang).encode("utf-8")
            iid = "b%02d_c%03d" % (b["nr"], ch)
            manifest.append('<item id="%s" href="%s" media-type="application/xhtml+xml"/>' % (iid, name))
            spine.append('<itemref idref="%s"/>' % iid)
            sub.append('<li><a href="%s">%s %d</a></li>' % (name, esc(b["name"]), ch))
        nav_items.append("<li><a href=\"%s\">%s</a><ol>%s</ol></li>"
                         % ("text/b%02d_c001.xhtml" % b["nr"], esc(b["name"]), "".join(sub)))

    toc_nav = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<!DOCTYPE html>\n"
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" '
        'xml:lang="%s" lang="%s">\n<head><title>Contents</title>'
        '<link rel="stylesheet" type="text/css" href="style.css" /></head>\n'
        "<body><nav epub:type=\"toc\" id=\"toc\"><h1>Contents</h1><ol>%s</ol></nav></body>\n</html>\n"
    ) % (lang, lang, "".join(nav_items))
    files["OEBPS/nav.xhtml"] = toc_nav.encode("utf-8")

    nav_points = []
    for n, li in enumerate(nav_items, 1):
        href = re.search(r'href="([^"]+)"', li).group(1)
        label = re.search(r'>([^<]+)</a>', li).group(1)
        nav_points.append(
            '<navPoint id="np%d" playOrder="%d"><navLabel><text>%s</text></navLabel>'
            '<content src="%s"/></navPoint>' % (n, n, label, href)
        )
    ncx = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">'
        '<head><meta name="dtb:uid" content="%s"/></head>'
        "<docTitle><text>%s</text></docTitle><navMap>%s</navMap></ncx>\n"
    ) % (uid, esc(ver["title"]), "".join(nav_points))
    files["OEBPS/toc.ncx"] = ncx.encode("utf-8")
    files["OEBPS/style.css"] = EPUB_CSS.encode("utf-8")
    files["META-INF/container.xml"] = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="OEBPS/content.opf" '
        'media-type="application/oebps-package+xml"/></rootfiles></container>\n'
    ).encode("utf-8")

    opf = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" '
        'xml:lang="%s">\n'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        '<dc:identifier id="uid">%s</dc:identifier>'
        "<dc:title>%s</dc:title>"
        "<dc:language>%s</dc:language>"
        "<dc:creator>%s</dc:creator>"
        "<dc:rights>%s</dc:rights>"
        "<dc:source>%s</dc:source>"
        '<meta property="dcterms:modified">%s</meta>'
        "</metadata>\n<manifest>"
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>'
        '<item id="css" href="style.css" media-type="text/css"/>'
        "%s</manifest>\n<spine toc=\"ncx\">%s</spine>\n</package>\n"
    ) % (lang, uid, esc(ver["title"]), lang, esc(ver["credit"]), esc(ver["license"]),
         esc(ver["source"]), "2026-01-01T00:00:00Z", "".join(manifest), "".join(spine))
    files["OEBPS/content.opf"] = opf.encode("utf-8")

    with zipfile.ZipFile(path, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", zipfile.ZIP_STORED)
        for name in sorted(files):
            z.writestr(name, files[name], zipfile.ZIP_DEFLATED)
    return path


# ---------------------------------------------------------------- main
def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    only = sys.argv[1:] or None
    if only:
        known = {v["id"] for v in VERSIONS}
        unknown = [a for a in only if a not in known]
        if unknown:
            sys.exit("unknown version ID: %s (available: %s)"
                     % (", ".join(unknown), ", ".join(v["id"] for v in VERSIONS)))
        selected = [v for v in VERSIONS if v["id"] in only]
    else:
        selected = [v for v in VERSIONS if os.path.exists(source_path(v))]
        if not selected:
            raise SystemExit(
                "No translation source files found in %s\n"
                "Download one or more getbible JSON files yourself from "
                "getbible.net (or export them from CrossWire SWORD modules) "
                "and save each as .cache/<source>.json, then run again.\n"
                "Expected filenames: %s"
                % (CACHE, ", ".join(os.path.basename(source_path(v))
                                     for v in VERSIONS)))
    for ver in selected:
        if not os.path.exists(source_path(ver)):
            raise SystemExit(
                "Missing translation source JSON: %s\n"
                "Download it yourself from getbible.net and save it there."
                % source_path(ver))

    if os.path.exists(os.path.join(DIST, "site")):
        shutil.rmtree(os.path.join(DIST, "site"))
    if os.path.exists(os.path.join(DIST, "epub")):
        shutil.rmtree(os.path.join(DIST, "epub"))

    site = os.path.join(DIST, "site")
    os.makedirs(site, exist_ok=True)
    shutil.copy2(os.path.join(ASSETS, "bibel.css"), os.path.join(site, "bibel.css"))
    shutil.copy2(os.path.join(ASSETS, "enhance.js"), os.path.join(site, "enhance.js"))

    build_root_site(selected)
    build_credits_site(selected)

    for ver in selected:
        print("[%s] %s" % (ver["id"], ver["title"]))
        doc = load_source_json(ver["src"])
        books = normalise(doc)
        build_version_site(ver, books, "../", selected)
        p = build_epub(ver, books)
        print("      %d books, %d chapters, epub %d KB"
              % (len(books), sum(len(b["chapters"]) for b in books),
                 os.path.getsize(p) // 1024))

    print("\nDone:")
    print("  site:  %s" % site)
    print("  epub:  %s" % os.path.join(DIST, "epub"))


if __name__ == "__main__":
    main()
