#!/usr/bin/env python3
"""Build the published site from comics.json into _site/.

comics.json lists the comics, each either a GitHub release URL (such as
https://github.com/vibecomics/samples/releases/tag/my-comic) or an object
{"release": "<that url>", "previewPages": [...]}. The release's name and
description become the comic's title and description; its assets must include
a .cbz, and usually a .pdf and .epub of the same book.

Each release's assets are downloaded once into .cache/ (not published) and
built into _site/comics/<tag>/ together with what's generated from them:

  metadata.json    title, description etc., plus the page count, cover, previews and sizes
  cover.webp       the gallery thumbnail
  share.jpg        the link preview image
  preview-N.webp   the pages that fan out from the cover in the gallery
  pages/NNN.webp, index.html   the online reader

_site/comics/samples.json lists the tags. The gallery (index.html, written by hand) reads
that list and then each comic's metadata.json. Nothing outside _site/ is changed.

Usage: pip install pillow && python3 scripts/build.py
"""

import io
import json
import os
import re
import shutil
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path
from urllib.parse import quote, urlparse

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
CACHE = ROOT / ".cache"
SITE = "https://vibecomics.github.io/samples/"
FORMATS = [
    ("pdf", "PDF", "Opens in any browser, and prints well."),
    ("epub", "EPUB", "For e-readers and book apps such as Apple Books."),
    ("cbz", "CBZ", "For comic readers such as YACReader or Panels."),
]

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")


def natural(name):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", name)]


def api_headers():
    headers = {"Accept": "application/vnd.github+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers


def fetch_release(release_url):
    """tag, name, description and {filename: (url, size)} for a release's assets."""
    owner, repo, _, _, tag = urlparse(release_url).path.strip("/").split("/")[:5]
    api = f"https://api.github.com/repos/{owner}/{repo}/releases/tags/{tag}"
    with urllib.request.urlopen(urllib.request.Request(api, headers=api_headers())) as r:
        data = json.load(r)
    assets = {a["name"]: (a["browser_download_url"], a["size"]) for a in data["assets"]}
    return tag, data.get("name") or tag, (data.get("body") or "").strip(), assets


def download(url, size, dest):
    if dest.exists() and dest.stat().st_size == size:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(urllib.request.Request(url, headers=api_headers())) as r:
        with open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
    tmp.rename(dest)


def fetch_formats(tag, assets):
    """This comic's pdf/epub/cbz (matched by extension), downloaded into .cache/<tag>/."""
    files = {}
    for ext, _, _ in FORMATS:
        matches = [name for name in assets if name.lower().endswith(f".{ext}")]
        if len(matches) > 1:
            raise SystemExit(f"{tag}: more than one .{ext} release asset")
        if matches:
            url, size = assets[matches[0]]
            dest = CACHE / tag / matches[0]
            download(url, size, dest)
            files[ext] = dest
    if "cbz" not in files:
        raise SystemExit(f"{tag}: release has no .cbz asset")
    return files


def comic_info(cbz):
    """Series and volume, as far as the archive records them (title/description come
    from the release itself, since that's what's shown on GitHub)."""
    info = {}
    if "ComicInfo.xml" in cbz.namelist():
        root = ET.fromstring(cbz.read("ComicInfo.xml"))
        for key, tag in (("series", "Series"), ("volume", "Volume")):
            value = (root.findtext(tag) or "").strip()
            if value:
                info[key] = int(value) if key == "volume" and value.isdigit() else value
    return info


def resized(image, width):
    if image.width <= width:
        return image
    return image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)


def size_label(path):
    return f"{path.stat().st_size / 1_000_000:.0f} MB"


def load_sample(entry, tag, title, description, files, out):
    with zipfile.ZipFile(files["cbz"]) as cbz:
        names = sorted(
            (n for n in cbz.namelist() if n.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))),
            key=natural,
        )
        if not names:
            raise SystemExit(f"{tag}: the .cbz holds no images")

        data = {"title": title, "description": description}
        data.update(comic_info(cbz))

        picks = entry.get("previewPages") or sorted(
            {max(1, len(names) * k // 5) for k in range(1, 5)}
        )
        picks = [n for n in picks if 0 < n < len(names)]
        data["previewPages"] = picks
        previews = {}

        pages_dir = out / "pages"
        pages_dir.mkdir(parents=True)

        sizes = []
        for number, name in enumerate(names):
            image = Image.open(io.BytesIO(cbz.read(name))).convert("RGB")
            page = resized(image, 1100)
            page.save(pages_dir / f"{number:03d}.webp", quality=80, method=6)
            sizes.append(page.size)
            if number in picks:
                small = resized(image, 720)
                file = f"preview-{number}.webp"
                small.save(out / file, quality=80, method=6)
                previews[number] = {
                    "page": number, "file": file, "width": small.width, "height": small.height
                }
            if number == 0:
                resized(image, 640).save(out / "cover.webp", quality=82, method=6)
                # Link previews are landscape, so the cover is cropped around its title.
                wide = resized(image, 1200)
                wide.crop((0, 0, wide.width, min(wide.height, 630))).save(
                    out / "share.jpg", quality=85
                )

    # Everything the gallery shows about this book.
    cover = Image.open(out / "cover.webp")
    data["pageCount"] = len(sizes)
    data["previews"] = [previews[n] for n in picks]
    data["cover"] = {"file": "cover.webp", "width": cover.width, "height": cover.height}
    data["files"] = {
        ext: {"name": path.name, "size": path.stat().st_size} for ext, path in files.items()
    }
    for path in files.values():
        shutil.copy2(path, out / path.name)
    (out / "metadata.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return {**data, "tag": tag, "files": files, "pages": sizes}


def page_shell(title, description, canonical, image, root, body):
    return f"""<!doctype html>
<!-- Generated by scripts/build.py. Do not edit by hand. -->
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{escape(title)}</title>
    <meta name="description" content="{escape(description)}" />
    <meta name="theme-color" content="#10131f" />
    <meta name="color-scheme" content="dark" />
    <link rel="canonical" href="{canonical}" />
    <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
    <meta property="og:type" content="website" />
    <meta property="og:site_name" content="VibeComics" />
    <meta property="og:title" content="{escape(title)}" />
    <meta property="og:description" content="{escape(description)}" />
    <meta property="og:url" content="{canonical}" />
    <meta property="og:image" content="{image}" />
    <meta name="twitter:card" content="summary_large_image" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;700;800;900&family=Bangers&display=swap" rel="stylesheet" />
    <link rel="stylesheet" href="{root}assets/samples.css" />
  </head>
  <body>
    <nav class="nav" aria-label="Main">
      <a class="brand" href="/">VibeComics</a>
      <div class="nav-links">
        <a class="btn btn-yellow" href="/#start">Make your own</a>
      </div>
    </nav>
{body}
  </body>
</html>
"""


def format_list(s, prefix):
    rows = []
    for ext, label, note in FORMATS:
        if ext not in s["files"]:
            continue
        path = s["files"][ext]
        href = prefix + quote(path.name)
        view = f'<a class="btn btn-paper" href="{href}">View</a>' if ext == "pdf" else ""
        rows.append(f"""          <li>
            <div><strong>{label}</strong> <span class="size">{size_label(path)}</span><p>{note}</p></div>
            <div class="actions">{view}<a class="btn btn-blue" href="{href}" download aria-label="Download {label} of {escape(s['title'])}">Download</a></div>
          </li>""")
    return '        <ul class="formats">\n' + "\n".join(rows) + "\n        </ul>"


def reader(s):
    pages = "\n".join(
        f'        <img id="page-{i}" src="pages/{i:03d}.webp" width="{w}" height="{h}" '
        f'alt="{"Cover" if i == 0 else f"Page {i}"}"{"" if i < 2 else " loading=" + chr(34) + "lazy" + chr(34)} />'
        for i, (w, h) in enumerate(s["pages"])
    )
    body = f"""    <main>
      <header class="hero">
        <h1>{escape(s['title'])}</h1>
        <p>{escape(s['description'])}</p>
      </header>
      <section class="downloads" aria-label="Download this comic">
{format_list(s, "")}
      </section>
      <section class="pages" aria-label="Read online">
{pages}
      </section>
      <p class="end"><a class="btn btn-yellow" href="../../">More samples</a></p>
    </main>"""
    url = f"{SITE}comics/{quote(s['tag'])}/"
    return page_shell(f"{s['title']} | VibeComics samples", s["description"], url,
                      url + "share.jpg", "../../", body)


def main():
    entries = json.loads((ROOT / "comics.json").read_text())
    entries = [{"release": e} if isinstance(e, str) else e for e in entries]
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "comics").mkdir(parents=True)
    shutil.copy2(ROOT / "index.html", OUT / "index.html")
    shutil.copytree(ROOT / "assets", OUT / "assets")
    tags = []
    for entry in entries:
        tag, title, description, assets = fetch_release(entry["release"])
        files = fetch_formats(tag, assets)
        out = OUT / "comics" / tag
        s = load_sample(entry, tag, title, description, files, out)
        (out / "index.html").write_text(reader(s))
        tags.append(tag)
        print(f"{tag}: {len(s['pages'])} pages")
    # A static site cannot list its folders, so the gallery needs their names.
    (OUT / "comics" / "samples.json").write_text(
        json.dumps(tags, indent=2, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    main()
