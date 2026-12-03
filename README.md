# VibeComics samples

Sample comics made with VibeComics, published at <https://vibecomics.github.io/samples/>.

## Add a comic

1. Make a folder in `comics/` named after the book, such as `comics/My-Comic/`, and put its
   `.cbz`, `.pdf` and `.epub` in it. Only the `.cbz` is required.
2. Optionally add a `metadata.json` beside them:

   ```json
   {
     "title": "My Comic",
     "volume": 1,
     "description": "What it is about.",
     "previewPages": [1, 3, 7, 14]
   }
   ```

   Anything you leave out comes from the `.cbz` or the folder name. `previewPages` are the
   pages that fan out when someone hovers the cover; the cover is page 0.
3. Commit and push to `main`.

The `Deploy to GitHub Pages` action does the rest: it runs `scripts/build.py`, which makes
the thumbnail, preview pages, web-size pages and reader page for every comic, and publishes
the result. Nothing generated is committed. A folder without exactly one `.cbz` fails the
build, and the site stays as it was.

Everything published is public, including any author name stored inside the files.

## Preview locally

```sh
pip install pillow
python3 scripts/build.py
python3 -m http.server --directory _site
```

The header links and icon point at the main site, so they only resolve once published.

GitHub limits: 100 MB per file, and about 1 GB for a published Pages site.
