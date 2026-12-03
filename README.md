# VibeComics samples

Sample comics made with VibeComics, published at <https://vibecomics.github.io/samples/>.

## Add a sample

1. Make a folder named after the book, such as `My-Comic/`, and put its `.cbz`, `.pdf`
   and `.epub` in it.
2. Run `pip install pillow && python3 scripts/build.py`.
3. Edit `My-Comic/metadata.json` (title, description), then run the build again.
4. Commit and push to `main`.

Everything about a book lives in its folder. The gallery (`index.html`) holds none of it:
in the browser it reads the folder list from `samples.json`, then each folder's
`metadata.json`. In that file, edit `title`, `volume`, `description` and `previewPages` (the pages
that fan out when someone hovers the cover); the build rewrites `pageCount`, `previews`,
`cover` and `files`.

The build also writes the thumbnail, web-size pages and reader page into each folder. The
reader pages are generated, so change `scripts/build.py` rather than editing them.

GitHub limits: 100 MB per file, and about 1 GB for a published Pages site.
