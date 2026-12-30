const paths = {
  grid: '<rect x="3" y="3" width="7" height="7" rx="1.4"/><rect x="14" y="3" width="7" height="7" rx="1.4"/><rect x="3" y="14" width="7" height="7" rx="1.4"/><rect x="14" y="14" width="7" height="7" rx="1.4"/>',
  flask: '<path d="M9 3h6m-5 0v6L3.8 19a1.5 1.5 0 0 0 1.3 2h13.8a1.5 1.5 0 0 0 1.3-2L14 9V3M7 14h10"/>',
  compare: '<path d="M3 7h17l-4-4m5 14H4l4 4M20 7l-4 4M4 17l4-4"/>',
  trace: '<path d="M3 5h18M3 12h7m4 0h7M3 19h4m4 0h10" />',
  pulse: '<path d="M2 12h5l3-9 4 18 3-9h5"/>',
  db: '<ellipse cx="12" cy="5.5" rx="8" ry="3.2"/><path d="M4 5.5v13c0 4.2 16 4.2 16 0v-13M4 12c0 4.2 16 4.2 16 0"/>',
  bot: '<rect x="3" y="7" width="18" height="13.5" rx="3.5"/><path d="M12 7V3H9M8.5 12.5V15m7-2.5V15M1 13v2m22-2v2"/>',
  gear: '<path d="m9.4 4 .5-2h4.2l.5 2 2 .9 1.9-1 2.8 3-1 1.8.8 2 1.9.6v3.3l-2 .6-.9 1.9.9 1.8-2.9 2.5-1.8-.9-2 .8-.5 1.7h-4l-.5-1.9-2-.8-1.8.8-2.8-2.8.9-1.7-.8-2L1 14v-3.6l2-.6.8-1.9-.9-1.8 2.9-2.7 1.7 1z" transform="translate(1 0) scale(.91)"/><circle cx="12" cy="11.5" r="3.2"/>',
  book: '<path d="M12 6c-2-2-7-2-10-1v14c3-1 8-1 10 1 2-2 7-2 10-1V5c-3-1-8-1-10 1Zm0 0v14"/>',
  external: '<path d="M14 3h7v7M21 3 10 14M10 4H5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h13a2 2 0 0 0 2-2v-5"/>',
  arrow: '<path d="M4 12h16m-6-6 6 6-6 6"/>',
  back: '<path d="M20 12H4m6-6-6 6 6 6"/>',
  right: '<path d="m9 6 6 6-6 6"/>',
  down: '<path d="m6 9 6 6 6-6"/>',
  panel: '<rect x="3" y="4" width="18" height="16" rx="2.4"/><path d="M9 4v16"/>',
  plus: '<path d="M5 12h14M12 5v14"/>',
  minus: '<path d="M5 12h14"/>',
  search: '<circle cx="10.5" cy="10.5" r="6.8"/><path d="m16 16 5 5"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18"/>',
  check: '<path d="m5 12 4.5 4.5L19 7"/>',
  pass: '<circle cx="12" cy="12" r="9"/><path d="m8 12 2.8 2.8L16 9.6"/>',
  fail: '<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6m0-6-6 6"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 6.5v6l3.5 2"/>',
  timer: '<circle cx="12" cy="14" r="8"/><path d="M10 2h4m-2 4V3m0 11 3-4m3-2 2-2"/>',
  play: '<path d="M6 4.5a1 1 0 0 1 1.5-.8L20 11.2a1 1 0 0 1 0 1.6L7.5 20.3a1 1 0 0 1-1.5-.8z"/>',
  close: '<path d="M6 6l12 12M18 6 6 18"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.2 9a2.9 2.9 0 0 1 5.7.5c0 2.3-2.9 2.4-2.9 4.2m0 3.2h.01"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.2"/>',
  download: '<path d="M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>',
  repeat: '<path d="M3 10a9 9 0 1 1 2 8M3 4v6h6"/>',
  code: '<path d="m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16"/>',
  tool: '<path d="M15 3a5.5 5.5 0 0 0-6 7L2.8 16.5a3 3 0 1 0 4.5 4L14 14a5.5 5.5 0 0 0 7-6l-3.5 3.5-4-1-1-4L16 3z"/>',
  bars: '<path d="M4 20V10m8 10V4m8 16V8" stroke-width="2.4"/>',
  layers: '<path d="m12 3 10 5-10 5L2 8l10-5zM2 12l10 5 10-5M2 16l10 5 10-5"/>',
  target:
    '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
  sliders:
    '<path d="M3 7h4m4 0h10M3 17h10m4 0h4"/><circle cx="9" cy="7" r="2.2"/><circle cx="15" cy="17" r="2.2"/>',
  zap: '<path d="m14 2-11 12h8l-1 8 11-13h-8z"/>',
  shield: '<path d="M12 2c3 2 6 3 9 3v6c0 6-5 9-9 11-4-2-9-5-9-11V5c3 0 6-1 9-3zM8 12l3 3 5-6"/>',
  box: '<path d="M12 2 3 7v10l9 5 9-5V7l-9-5zM3 7l9 5 9-5M12 12v10M8 5l9 5"/>',
}
export const icon = (name, size = 18) =>
  `<svg class="icon" width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">${paths[name]}</svg>`
export const esc = (value) =>
  String(value ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  )
export const pct = (v, total) => (total ? Number(((100 * v) / total).toFixed(1)) + '%' : '—')
export const ms = (v) =>
  v == null
    ? '—'
    : v < 0.001
      ? '<0.001 ms'
      : v < 1
        ? Number(v.toFixed(3)) + ' ms'
        : v < 1000
          ? Number(v.toFixed(1)) + ' ms'
          : (v / 1000).toFixed(2) + ' s'
export const price = (v) => (v == null ? 'Unknown' : '$' + v.toFixed(2))
export const cap = (s) => s[0].toUpperCase() + s.slice(1).replaceAll('_', ' ')
export const badge = (status) => `<span class="badge ${status}"><i></i>${esc(cap(status))}</span>`
export const active = (x) => ['queued', 'running'].includes(x.status)
export const date = (time) =>
  new Date(time).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' })
export const stamp = (time) =>
  new Date(time).toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
    timeZone: 'UTC',
  }) + ' UTC'
export const agentIcon = (id) => {
  const [color, shape] = {
    'support-pro': ['blue', 'bot'],
    'quick-assist': ['orange', 'zap'],
    'policy-guard': ['violet', 'shield'],
  }[id] || ['green', 'layers']
  return `<span class="tile ${color}">${icon(shape)}</span>`
}
export const select = (label, id, options, selected, symbol = '') =>
  `<label class="select">${symbol ? icon(symbol, 16) : ''}<select aria-label="${label}" id="${id}">${options.map(([k, v]) => `<option value="${esc(k)}" ${String(k) === String(selected) ? 'selected' : ''}>${esc(v)}</option>`).join('')}</select>${icon('down', 14)}</label>`
export const empty = (title, body = '', button = '') =>
  `<div class="empty">${icon('layers', 27)}<h3>${esc(title)}</h3><p>${esc(body)}</p>${button}</div>`
export const start = `<button class="primary" data-action="new">${icon('plus', 18)}New experiment</button>`
export const heading = (title, body, actions = start) =>
  `<div class="pagehead"><div><h1>${esc(title)}</h1>${body ? `<p>${esc(body)}</p>` : ''}</div><div class="actions">${actions}</div></div>`
export const searchBox = (placeholder = 'Search experiments…') =>
  `<label class="searchbox">${icon('search', 16)}<input type="search" id="filter" aria-label="${esc(placeholder)}" placeholder="${esc(placeholder)}"></label>`
