// Language switch
document.getElementById('lang').onclick = () => {
  const root = document.documentElement;
  root.lang = root.dataset.l = root.dataset.l === 'th' ? 'en' : 'th';
  try { localStorage.setItem('lang', root.lang); } catch {}
};

// Hand the pasted link to the installed app. The page cannot tell whether the app opened.
document.getElementById('send').onsubmit = e => {
  e.preventDefault();
  const input = document.getElementById('link');
  let text = input.value.trim();
  if (/^[\w-]+(\.[\w-]+)+([/?#]|$)/.test(text)) text = 'https://' + text;
  let ok = false;
  try {
    const u = new URL(text);
    ok = /^https?:$/.test(u.protocol) && u.hostname.includes('.') && !/\s/.test(text);
  } catch {}
  input.setAttribute('aria-invalid', !ok);
  document.getElementById('sent').dataset.state = ok ? 'ok' : 'bad';
  if (!ok) return input.focus();
  input.value = text;
  // Use a hidden frame, so the tab itself never navigates and the pasted link stays on the page.
  // Opera GX was seen closing tabs opened from a link, which have nothing to go back to.
  if (history.length < 2) history.pushState(null, '');
  document.getElementById('launch')?.remove();
  const frame = document.createElement('iframe');
  frame.id = 'launch';
  frame.hidden = true;
  frame.src = 'ytdownloader:open?url=' + encodeURIComponent(text);
  document.body.append(frame);
};

// Demo of the app. Nothing is downloaded.
{
  const app = document.getElementById('app');
  const view = document.getElementById('view');
  const title = 'Big Buck Bunny 60fps 4K - Official Blender Foundation Short Film';
  const url = 'https://www.youtube.com/watch?v=aqz-KE-bpKQ';
  const formats = {
    'Video MP4': ['2160p', '1080p', '720p'],
    'Audio MP3': ['320 kbps', '192 kbps', '128 kbps'],
    'Thumbnail': ['Original'],
  };
  const picture = '<img src="assets/bunny.jpg" alt="" width="332" height="185">';
  let page = 'download', format = 'Video MP4', quality = '1080p', timer = 0;
  const jobs = [];

  const segments = (name, items, on) => `<div class="seg">${items.map(x =>
    `<button type="button" data-${name}="${x}" aria-pressed="${x === on}">${x}</button>`).join('')}</div>`;
  const status = j => j.progress >= 1 ? 'Completed' : j === jobs.find(x => x.progress < 1) ? 'Downloading' : 'Waiting';
  const row = j => `<div class="box job ${j.progress >= 1 ? 'done' : ''}">${picture}<div><b>${title}</b>
    <small><em class="${{Completed: 'ok', Waiting: 'wait'}[status(j)] || ''}">${status(j)}</em> ${j.kind}</small>
    <div class="track"><i style="transform:scaleX(${j.progress})"></i></div></div></div>`;

  const pages = {
    download: () => `<h2>Download</h2><p class="sub">Paste a link from YouTube, X, Instagram, Pixiv and many more sites</p>
      <div class="box url"><svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a4 4 0 0 0 6 .4l3-3a4 4 0 0 0-5.700-5.700L12 7M14 10a4 4 0 0 0-6-.4l-3 3a4 4 0 0 0 5.700 5.700L12 17"/></svg><span>${url}</span></div>
      <div class="box pick"><div>${picture}<h3>${title}</h3><small>Blender · 10:35</small></div>
      <div><fieldset><legend>Format</legend>${segments('format', Object.keys(formats), format)}</fieldset>
      <label for="quality">Quality</label><select id="quality">${formats[format].map(q =>
        `<option${q === quality ? ' selected' : ''}>${q}</option>`).join('')}</select>
      <button type="button" class="go" data-go>Download</button></div></div>`,
    queue: () => {
      const done = jobs.filter(j => j.progress >= 1).length;
      return `<h2>Queue</h2><p class="sub">${jobs.length - done} left · ${done} completed</p>` +
        (jobs.map(row).join('') || '<div class="box">Nothing here yet. Start one from the Download page.</div>');
    },
    history: () => {
      const done = jobs.filter(j => j.progress >= 1);
      return `<h2>History</h2><p class="sub">${done.length} ${done.length === 1 ? 'download' : 'downloads'}</p>` +
        (done.map(row).join('') || '<div class="box">Finished downloads show up here.</div>');
    },
    settings: () => `<h2>Settings</h2><p class="sub">Choose how the app looks</p>
      <div class="box"><fieldset style="margin:0"><legend>Theme</legend>${segments('theme', ['Dark', 'Light'], app.dataset.theme === 'light' ? 'Light' : 'Dark')}</fieldset></div>`,
  };

  // Redrawing replaces the buttons, so put keyboard focus back on the same one.
  function draw() {
    const old = view.contains(document.activeElement) ? document.activeElement : null;
    const key = old && (old.id ? '#' + old.id : [...old.attributes].filter(a => a.name.startsWith('data-'))
      .map(a => `[${a.name}="${a.value}"]`)[0]);
    view.innerHTML = pages[page]();
    if (key) view.querySelector(key)?.focus({preventScroll: true});
    const left = jobs.filter(j => j.progress < 1).length;
    for (const b of app.querySelectorAll('[data-view]')) {
      b.setAttribute('aria-current', b.dataset.view === page);
      b.querySelector('.n')?.remove();
      if (b.dataset.view === 'queue' && left) b.insertAdjacentHTML('beforeend', `<span class="n">${left}</span>`);
    }
  }

  function tick() {
    const job = jobs.find(j => j.progress < 1);
    if (!job) { clearInterval(timer); timer = 0; return; }
    job.progress = Math.min(1, job.progress + .04);
    if (page === 'queue' || job.progress >= 1) draw();
  }

  app.addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!b) return;
    const d = b.dataset;
    if (d.view) page = d.view;
    if (d.format) { format = d.format; quality = formats[format][format === 'Thumbnail' ? 0 : 1]; }
    if (d.theme) app.dataset.theme = d.theme.toLowerCase();
    if ('go' in d) {
      if (jobs.length === 4) jobs.shift();
      jobs.push({kind: format === 'Thumbnail' ? format : `${format.split(' ')[1]} · ${quality}`, progress: 0});
      page = 'queue';
      timer ||= setInterval(tick, 110);
    }
    draw();
  });
  app.addEventListener('change', e => { if (e.target.id === 'quality') quality = e.target.value; });
  draw();
}

// Point the buttons at the newest release. If this fails, they still open the releases page.
fetch('https://api.github.com/repos/ChatchaiNaktae/YTDownloader/releases/latest')
  .then(r => r.ok ? r.json() : Promise.reject(r.status))
  .then(rel => {
    const ends = {setup: '-setup.exe', portable: '-portable.exe'};
    document.querySelector('.ver').textContent = ' · ' + rel.tag_name;
    for (const a of document.querySelectorAll('[data-file]')) {
      const f = rel.assets.find(x => x.name.toLowerCase().endsWith(ends[a.dataset.file]));
      if (!f) continue;
      a.href = f.browser_download_url;
      const size = a.querySelector('.size');
      if (size) size.textContent = `${Math.round(f.size / 1048576)} MB`;
    }
  })
  .catch(() => {});
