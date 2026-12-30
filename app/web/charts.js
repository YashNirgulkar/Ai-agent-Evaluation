import { icon, pct, ms, date, esc, select, empty } from './ui.js'

export const sum = (rows, field) => rows.reduce((s, r) => s + (r[field] || 0), 0)
export function stats(rows) {
  const timed = rows.filter((r) => r.avg_latency_ms != null)
  const avg = timed.reduce((s, r) => s + r.avg_latency_ms * r.finished, 0) / sum(timed, 'finished')
  const passed = sum(rows, 'passed'),
    scored = sum(rows, 'scored')
  return {
    runs: sum(rows, 'finished'),
    passed,
    failed: scored - passed,
    scored,
    errors: sum(rows, 'finished') - scored,
    rate: scored ? (100 * passed) / scored : null,
    latency: Number.isFinite(avg) ? avg : null,
    experiments: rows.length,
  }
}
const day = 86400000
export const utcToday = () => Date.parse(new Date().toISOString().slice(0, 10))
export function inPeriod(rows, days) {
  return rows.filter((e) => Date.parse(e.created_at) >= utcToday() - (days - 1) * day)
}
function series(rows, days) {
  const step = days > 31 ? 7 : 1
  const points = []
  for (let i = days - 1; i >= 0; i -= step) {
    const t = utcToday() - day * i
    const set = rows.filter(
      (r) => Date.parse(r.created_at) >= t && Date.parse(r.created_at) < t + day * step,
    )
    points.push({ label: date(t), ...stats(set) })
  }
  return points
}

// Horizontal tangents at changes of direction keep the curve within measured values.
function line(coords) {
  if (!coords.length) return ''
  const slope = (a, b) => (b.y - a.y) / (b.x - a.x)
  const gradients = coords.map((p, i) => {
    const left = coords[i - 1],
      right = coords[i + 1]
    if (!left || !right) return 0
    const a = slope(left, p),
      b = slope(p, right)
    return a * b <= 0 ? 0 : (2 * a * b) / (a + b)
  })
  return coords.reduce((s, p, i) => {
    if (i === 0) return 'M' + p.x + ' ' + p.y
    const q = coords[i - 1],
      dx = (p.x - q.x) / 3
    return (
      s +
      ' C' +
      (q.x + dx) +
      ' ' +
      (q.y + dx * gradients[i - 1]) +
      ' ' +
      (p.x - dx) +
      ' ' +
      (p.y - dx * gradients[i]) +
      ' ' +
      p.x +
      ' ' +
      p.y
    )
  }, '')
}

function spark(values, key) {
  const numbers = values.filter((v) => v != null)
  if (numbers.length < 2) return ''
  const high = Math.max(...numbers),
    low = Math.min(...numbers)
  const points = values
    .map((v, i) =>
      v == null
        ? null
        : {
            x: (i * 88) / (values.length - 1),
            y: high === low ? 20 : 30 - (25 * (v - low)) / (high - low),
          },
    )
    .filter(Boolean)
  const path = line(points)
  return `<svg class="spark" viewBox="0 0 90 39" aria-hidden="true"><defs><linearGradient id="fade-${key}" x1="0" x2="0" y1="0" y2="1"><stop stop-color="currentColor" stop-opacity=".2"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient></defs><path d="${path} L${points.at(-1).x} 39 H${points[0].x} Z" fill="url(#fade-${key})"/><path d="${path}" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>`
}
const metrics = [
  ['runs', 'Total runs', 'layers', 'blue'],
  ['rate', 'Pass rate', 'pass', 'green'],
  ['failed', 'Failed runs', 'fail', 'red'],
  ['latency', 'Avg. latency', 'clock', 'violet'],
]
function format(value, key) {
  if (value == null) return '—'
  if (key === 'rate') return Number(value.toFixed(1)) + '%'
  if (key === 'latency') return ms(value)
  return value.toLocaleString('en-US')
}
function cards(points, totals) {
  return `<div class="cards">${metrics
    .map(([key, label, symbol, color]) => {
      const value = format(totals[key], key).split(' ')
      return `<section class="card metric ${color}"><h3>${icon(symbol, 17)}${label}</h3><div class="metric-bottom"><strong>${esc(value[0])}${value[1] ? '<small> ' + value[1] + '</small>' : ''}</strong>${spark(
        points.map((p) => p[key]),
        key,
      )}</div></section>`
    })
    .join('')}</div>`
}
function outcomes(s) {
  const items = [
    ['Passed', s.passed, '#10b981'],
    ['Failed', s.failed, '#f36b65'],
    ['Errors', s.errors, '#f3af3d'],
  ]
  let offset = 0
  const arcs = items
    .map(([, value, stroke]) => {
      if (!value) return ''
      const arc = (value / s.runs) * 100
      const gap = arc === 100 ? 0 : Math.min(0.7, arc / 2)
      const segment = `<circle cx="60" cy="60" r="50" fill="none" stroke="${stroke}" stroke-width="13" pathLength="100" stroke-dasharray="${arc - gap} ${100 - arc + gap}" stroke-dashoffset="${-offset - gap / 2}" transform="rotate(-90 60 60)"/>`
      offset += arc
      return segment
    })
    .join('')
  return `<section class="card outcomes"><div class="panel-title"><h2>Run outcomes</h2><button class="iconbtn" data-action="scoring" aria-label="How runs are scored">${icon('info', 16)}</button></div>
    <div class="donut-body"><div class="ring"><svg viewBox="0 0 120 120" aria-hidden="true">${arcs || '<circle cx="60" cy="60" r="50" fill="none" stroke="#eef1f6" stroke-width="13"/>'}</svg>
      <div><strong>${pct(s.passed, s.scored)}</strong><span>Pass rate</span></div></div>
      <div class="legend">${items.map(([label, n, color]) => `<div><span><i style="background:${color}"></i>${label}</span><b>${n}</b></div>`).join('')}</div>
    </div></section>`
}
export function overviewCharts(rows, days, key) {
  const points = series(rows, days),
    totals = stats(rows)
  return (
    cards(points, totals) +
    `<div class="charts"><section class="card trend"><div class="panel-title"><h2>Performance trend</h2>${select(
      'Chart metric',
      'chart-metric',
      [
        ['rate', 'Pass rate'],
        ['runs', 'Total runs'],
        ['failed', 'Failed runs'],
        ['latency', 'Avg. latency'],
      ],
      key,
    )}</div>
  <div id="plot"></div></section>${outcomes(totals)}</div>`
  )
}

let observer
export function drawChart(rows, days, key) {
  observer?.disconnect()
  const el = document.querySelector('#plot')
  if (!el) return
  const points = series(rows, days)
  const values = points.map((p) => p[key]).filter((v) => v != null)
  if (!values.length || !sum(rows, 'finished')) {
    el.innerHTML = empty(
      'No results in this period',
      'Choose a different date range or run an experiment.',
    )
    return
  }
  const percent = key === 'rate',
    latency = key === 'latency'
  const unit = latency ? ' ms' : percent ? '%' : ''
  const max = Math.max(...values),
    min = Math.min(...values)
  const step = percent
    ? min >= 60
      ? 10
      : min >= 20
        ? 20
        : 25
    : latency
      ? Math.max(0.001, Math.ceil(max * 250) / 1000)
      : Math.max(1, Math.ceil(max / 4))
  const high = percent ? 100 : step * 4
  const low = high - step * 4
  const render = () => {
    const width = el.clientWidth,
      h = el.clientHeight
    if (!width || !h) return
    const left = latency ? 68 : 42,
      right = width - 20,
      top = 12,
      bottom = h - 30
    const x = (i) => left + ((right - left) * i) / (points.length - 1)
    const y = (v) => bottom - ((bottom - top) * (v - low)) / (high - low)
    const grid = Array.from({ length: 5 }, (_, i) => {
      const n = high - step * i
      return `<text x="${left - 11}" y="${y(n) + 4}" text-anchor="end">${Number(n.toFixed(3))}${unit}</text><path d="M${left} ${y(n)} H${right}" stroke="#e0e5ee" stroke-dasharray="${i === 4 ? 'none' : '3 4'}"/>`
    }).join('')
    const groups = [[]]
    const dots = points
      .map((p, i) => {
        if (p[key] == null) {
          groups.push([])
          return ''
        }
        groups.at(-1).push({ x: x(i), y: y(p[key]) })
        return `<circle cx="${x(i)}" cy="${y(p[key])}" r="3.8" fill="#fff" stroke="#3263ed" stroke-width="2"/>`
      })
      .join('')
    const paths = groups
      .filter((g) => g.length > 1)
      .map((g) => {
        const d = line(g)
        return `<path d="${d} L${g.at(-1).x} ${bottom} H${g[0].x}Z" fill="url(#area)"/><path d="${d}" stroke="#3263ed" stroke-width="2.6" stroke-linecap="round" fill="none"/>`
      })
      .join('')
    const skip = Math.ceil((points.length - 1) / Math.max(1, Math.floor((right - left) / 55)))
    const labels = points
      .map((p, i) =>
        i === points.length - 1 || (i % skip === 0 && points.length - 1 - i >= skip * 0.65)
          ? `<text text-anchor="middle" x="${x(i)}" y="${h - 5}">${p.label}</text>`
          : '',
      )
      .join('')
    el.innerHTML = `<svg width="${width}" height="${h}" role="img" aria-label="${esc(points.map((p) => p.label + ' ' + format(p[key], key)).join(', '))}"><defs><linearGradient id="area" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#4c7fff" stop-opacity=".23"/><stop offset="1" stop-color="#4c7fff" stop-opacity=".018"/></linearGradient></defs>${grid}${paths}${dots}${labels}</svg><div class="plot-tip" hidden></div>`
    const tip = el.lastElementChild
    el.onpointermove = (event) => {
      const cur = event.clientX - el.getBoundingClientRect().left
      const i = Math.min(
        points.length - 1,
        Math.max(0, Math.round(((cur - left) / (right - left)) * (points.length - 1))),
      )
      const p = points[i]
      tip.textContent = p.label + ' · ' + format(p[key], key)
      tip.hidden = false
      tip.style.left = Math.max(0, Math.min(width - tip.offsetWidth, x(i) - tip.offsetWidth / 2)) + 'px'
      tip.style.top = Math.max(0, y(p[key] ?? low) - 40) + 'px'
    }
    el.onpointerleave = () => {
      tip.hidden = true
    }
  }
  observer = new ResizeObserver(render)
  observer.observe(el)
  render()
}
