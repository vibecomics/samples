# VibeComics samples

Sample comics made with VibeComics, published at <https://vibecomics.github.io/samples/>.

## Add a comic

1. Create a [GitHub release](https://github.com/vibecomics/samples/releases/new) with its
   `.cbz`, and usually a `.pdf` and `.epub` of the same book, as release assets. Only the
   `.cbz` is required. The release's title and description become the comic's title and
   description on the site, so write those as you want them shown.
2. Add its release URL to `comics.json`:

   ```json
   { "release": "https://github.com/vibecomics/samples/releases/tag/my-comic" }
   ```

   or, to curate which pages fan out when someone hovers the cover (the cover is page 0;
   otherwise four pages are picked automatically):

   ```json
   { "release": "https://github.com/vibecomics/samples/releases/tag/my-comic", "previewPages": [1, 3, 7, 14] }
   ```
3. Commit and push `comics.json` to `main`.

The `Deploy to GitHub Pages` action does the rest: it runs `scripts/build.py`, which downloads
each release's assets, makes the thumbnail, preview pages, web-size pages and reader page for
every comic, and publishes the result. Nothing generated, and none of the comic files
themselves, are committed to this repo — they live only in their releases. A release without
exactly one `.cbz` asset fails the build, and the site stays as it was.

Everything published is public, including any author name stored inside the files, and
everything in a release (title, description, assets) is public too, release assets included.

## Preview locally

```sh
pip install pillow
python3 scripts/build.py
python3 -m http.server --directory _site
```

The first run downloads every release's assets into `.cache/` (not committed); later runs
reuse them. The header links and icon point at the main site, so they only resolve once
published.

GitHub limits: 2 GB per release asset, and about 1 GB for a published Pages site.
