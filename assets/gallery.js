/** The gallery: reads the folder list, then draws a card from each folder's metadata.json. */

const FORMATS = [
  ['pdf', 'PDF', 'Opens in any browser, and prints well.'],
  ['epub', 'EPUB', 'For e-readers and book apps such as Apple Books.'],
  ['cbz', 'CBZ', 'For comic readers such as YACReader or Panels.'],
];

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter(Boolean));
  return node;
}

async function getJson(url) {
  // Revalidate, so an edited description shows up without a hard reload.
  const response = await fetch(url, { cache: 'no-cache' });
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return response.json();
}

function formatRow(base, title, [ext, label, note], file) {
  const href = base + encodeURIComponent(file.name);
  const view = ext === 'pdf' && el('a', { className: 'btn btn-paper', href, textContent: 'View' });
  const download = el('a', { className: 'btn btn-blue', href, textContent: 'Download' });
  download.setAttribute('download', '');
  download.setAttribute('aria-label', `Download ${label} of ${title}`);
  const size = `${Math.round(file.size / 1e6)} MB`;
  return el(
    'li',
    {},
    el(
      'div',
      {},
      el('strong', { textContent: label }),
      ' ',
      el('span', { className: 'size', textContent: size }),
      el('p', { textContent: note })
    ),
    el('div', { className: 'actions' }, view, download)
  );
}

function card(folder, sample) {
  const base = `comics/${encodeURIComponent(folder)}/`;
  const image = el('img', {
    width: sample.cover.width,
    height: sample.cover.height,
    alt: `Cover of ${sample.title}`,
    src: base + sample.cover.file,
  });
  const rows = FORMATS.filter(([ext]) => sample.files[ext]).map((format) =>
    formatRow(base, sample.title, format, sample.files[format[0]])
  );
  const previews = sample.previews ?? [];
  const peeks = previews.map((preview, index) => {
    const link = el(
      'a',
      { className: 'peek', href: `${base}#page-${preview.page}` },
      el('img', {
        width: preview.width,
        height: preview.height,
        loading: 'lazy',
        alt: `Page ${preview.page} of ${sample.title}`,
        src: base + preview.file,
      })
    );
    link.style.setProperty('--i', index + 1);
    return link;
  });
  const fan = el('div', { className: 'fan' }, el('a', { className: 'cover', href: base }, image), ...peeks);
  fan.style.setProperty('--n', previews.length || 1);
  const permalink = el('a', {
    className: 'permalink',
    href: `#${encodeURIComponent(folder)}`,
    textContent: '#',
  });
  permalink.setAttribute('aria-label', `Link to just "${sample.title}"`);
  return el(
    'article',
    { className: 'card' },
    fan,
    el(
      'div',
      { className: 'info' },
      el('h2', {}, el('a', { href: base, textContent: sample.title }), permalink),
      el('p', { className: 'blurb', textContent: sample.description }),
      el('a', { className: 'btn btn-yellow', href: base, textContent: 'Read online' }),
      el('ul', { className: 'formats' }, ...rows)
    )
  );
}

// The folder named by the URL's hash, if any: bookmarking or sharing it should show only that comic.
function wantedFolder() {
  return location.hash ? decodeURIComponent(location.hash.slice(1)) : '';
}

async function show() {
  const gallery = document.querySelector('[data-gallery]');
  const status = gallery.querySelector('[data-status]');
  try {
    const folders = await getJson('comics/samples.json');
    const wanted = wantedFolder();
    const shown = folders.includes(wanted) ? [wanted] : folders;
    // One broken folder should not hide the others.
    const results = await Promise.allSettled(
      shown.map(async (folder) =>
        [folder, card(folder, await getJson(`comics/${encodeURIComponent(folder)}/metadata.json`))]
      )
    );
    const cards = results.filter((r) => r.status === 'fulfilled').map((r) => r.value);
    for (const r of results) if (r.status === 'rejected') console.error(r.reason);
    if (!cards.length) throw new Error('No samples could be loaded');
    const children = cards.map(([, c]) => c);
    const single = shown !== folders;
    document.querySelector('.hero').hidden = single;
    document.querySelector('.nav-links .btn').classList.toggle('cta-highlight', single);
    if (single) {
      const [, only] = cards[0];
      document.title = `${only.querySelector('h2 a').textContent} — Sample comics made with VibeComics`;
      children.unshift(el('a', { className: 'btn btn-paper back', href: '#', textContent: '← All samples' }));
    } else {
      document.title = 'Sample comics made with VibeComics';
    }
    gallery.replaceChildren(...children);
  } catch (error) {
    console.error(error);
    status.textContent = 'The samples could not be loaded. Please reload the page.';
  }
}

window.addEventListener('hashchange', show);
show();
