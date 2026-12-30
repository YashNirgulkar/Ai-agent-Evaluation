import {
  icon,
  esc,
  pct,
  ms,
  price,
  badge,
  active,
  date,
  stamp,
  agentIcon,
  select,
  empty,
  start,
  heading,
  searchBox,
  cap,
} from './ui.js'
import { stats, inPeriod, overviewCharts } from './charts.js'

export const choices = (arr) => arr.map((a) => [a.id, a.name])
export const experimentUrl = (e) => '#experiments/' + e.id
export function resultsTable(labels, rows) {
  return `<div class="tablewrap"><table><thead><tr>${labels.map((name) => '<th>' + name + '</th>').join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`
}
export function score(value, total) {
  const part = total ? (100 * value) / total : 0
  return `<span class="score"><span class="track"><i style="width:${part}%"></i></span>${pct(value, total)}</span>`
}
export const resultLabel = (run) =>
  run.status === 'failed' ? 'error' : run.passed == null ? run.status : run.passed ? 'passed' : 'failed'
function expRows(rows) {
  if (!rows.length)
    return empty('No experiments found', 'Try another filter or start an experiment.', start)
  const mixed = rows.some((e) => e.example) && rows.some((e) => !e.example)
  return resultsTable(
    ['Experiment', 'Dataset', 'Status', 'Runs', 'Pass rate', 'Created', ''],
    rows.map((e) => {
      const url = experimentUrl(e)
      return `<tr data-href="${url}"><td><a href="${url}" class="item-name"><span class="mini">${icon('flask', 16)}</span><span>${esc(e.name)}${mixed && e.example ? '<small class="example-flag">Example</small>' : ''}</span></a></td>
      <td>${esc(e.dataset_name)}</td><td>${badge(e.status)}</td>
      <td>${e.finished === e.total ? e.total : e.finished + '/' + e.total}</td><td>${score(e.passed, e.scored)}</td>
      <td title="${stamp(e.created_at)}">${date(e.created_at)}</td><td>${icon('right', 15)}</td></tr>`
    }),
  )
}
export const sampleNote = (rows) =>
  rows.some((e) => e.example)
    ? `<button class="link sample" data-action="examples" title="Manage example data">${icon('info', 14)}${rows.every((e) => e.example) ? 'Example data' : 'Includes examples'}</button>`
    : ''
export function overview(state) {
  const rows = inPeriod(state.rows, state.days)
  const range = select(
    'Date range',
    'range',
    [
      [7, 'Last 7 days'],
      [14, 'Last 14 days'],
      [30, 'Last 30 days'],
      [90, 'Last 90 days'],
    ],
    state.days,
    'calendar',
  )
  return (
    heading('Overview', 'Track your agents’ performance across experiments.', range + start) +
    overviewCharts(rows, state.days, state.chart) +
    `<section class="card listing"><div class="panel-title"><div class="inline"><h2>Recent experiments</h2>${sampleNote(rows)}</div>
    <a class="link blue-link" href="#experiments">View all ${icon('arrow', 16)}</a></div>${expRows(rows.slice(0, 5))}</section>`
  )
}
export function experiments(state) {
  return (
    heading('Experiments', 'Run the same tasks across agents and review the results.') +
    `<section class="card listing"><div class="toolbar">${searchBox()}${select('Dataset filter', 'dataset-filter', [['', 'All datasets'], ...choices(state.datasets)], '', 'db')}
      ${select('Status filter', 'status-filter', [['', 'All statuses'], ...['queued', 'running', 'completed', 'failed', 'cancelled'].map((s) => [s, cap(s)])], '', 'sliders')}
      ${sampleNote(state.rows)}</div><div id="results">${expRows(state.rows)}</div></section>`
  )
}
export function filteredExperiments(rows, query, category, status) {
  return expRows(
    rows.filter(
      (e) =>
        (!category || e.dataset_id === category) &&
        (!status || e.status === status) &&
        [e.name, e.dataset_name, ...e.agent_names].join(' ').toLowerCase().includes(query.toLowerCase()),
    ),
  )
}
export function datasets({ datasets }) {
  return (
    heading('Datasets', 'Explore versioned scenarios and the requests each agent receives.') +
    `<div class="library">${datasets
      .map(
        (d) => `<section class="card library-item">
      <div class="panel-title"><span class="tile blue">${icon('db', 21)}</span><span class="label">v${esc(d.version)}</span></div>
      <h2>${esc(d.name)}</h2><p>${esc(d.description)}</p><div class="card-foot">
      <a class="link blue-link" href="#datasets/${d.id}">${d.tasks.length} tasks ${icon('arrow', 16)}</a>
      <button data-action="new" data-dataset="${d.id}" class="subtle">${icon('play', 14)}Run</button></div></section>`,
      )
      .join('')}</div>`
  )
}
export function dataset(d) {
  return (
    `<a class="link return" href="#datasets">${icon('back', 15)}All datasets</a>` +
    heading(
      d.name,
      d.description,
      `<button class="primary" data-action="new" data-dataset="${d.id}">${icon('play', 16)}Run dataset</button>`,
    ) +
    `<section class="card listing"><div class="panel-title"><h2>${d.tasks.length} tasks</h2><span class="label">Version ${esc(d.version)}</span></div>` +
    resultsTable(
      ['Task', 'Customer request', 'Category', 'Difficulty'],
      d.tasks.map(
        (t) =>
          `<tr><td class="bold">${esc(t.name)}</td><td class="wrap">${esc(t.prompt)}</td><td>${esc(cap(t.category))}</td><td>${esc(cap(t.difficulty))}</td></tr>`,
      ),
    ) +
    '</section>'
  )
}
export function agents({ agents, rows }) {
  return (
    heading('Agents', 'Compare three local policies or connect a live model.') +
    `<div class="library agents">${agents
      .map((a) => {
        const s = stats(rows.flatMap((e) => e.metrics.filter((m) => m.agent_id === a.id)))
        return `<section class="card library-item"><div class="panel-title">${agentIcon(a.id)}<span class="label">${esc(a.model)}</span></div>
        <h2>${esc(a.name)}</h2><p>${esc(a.description)}</p>
        <div class="card-foot"><div class="muted">${s.runs} runs · ${pct(s.passed, s.scored)} passed</div>
        ${a.available ? `<button class="subtle" data-action="new" data-agent="${a.id}">${icon('play', 14)}Run</button>` : '<button class="subtle" data-action="settings">Set up</button>'}</div></section>`
      })
      .join('')}</div>`
  )
}
export function metricsTable(metrics) {
  return resultsTable(
    ['Agent', 'Runs', 'Passed', 'Pass rate', 'Avg. latency', 'Cost'],
    metrics.map(
      (m) => `<tr>
    <td><span class="item-name">${agentIcon(m.agent_id)}${esc(m.agent_name)}</span></td>
    <td>${m.finished}/${m.total}</td><td>${m.passed}/${m.scored}</td><td>${score(m.passed, m.scored)}</td>
    <td>${ms(m.avg_latency_ms)}</td><td>${price(m.cost_usd)}</td></tr>`,
    ),
  )
}
function agentSelect(agents) {
  return select('Agent filter', 'agent-filter', [['', 'All agents'], ...choices(agents)], '', 'bot')
}
function outcomeSelect() {
  return select(
    'Run result',
    'result-filter',
    [
      ['', 'All outcomes'],
      ['passed', 'Passed'],
      ['failed', 'Failed'],
      ['error', 'Errors'],
    ],
    '',
    'sliders',
  )
}
export function runsTable(runs, expId) {
  if (!runs.length) return empty('No matching runs', 'Try changing the filters.')
  return resultsTable(
    ['Task', 'Agent', expId ? 'Repetition' : 'Experiment', 'Outcome', 'Latency', ''],
    runs.map(
      (r) => `
    <tr data-trace="${expId || r.experiment_id}/${r.id}">
      <td><button class="link bold" data-action="trace" data-ref="${expId || r.experiment_id}/${r.id}">${esc(r.task_name)}</button></td>
      <td>${esc(r.agent_name)}</td><td>${expId ? '#' + r.repetition : esc(r.name) + (r.example ? '<small class="example-flag">Example</small>' : '')}</td><td>${badge(resultLabel(r))}</td>
      <td>${ms(r.latency_ms)}</td><td>${icon('right', 15)}</td></tr>`,
    ),
  )
}
export function traces({ agents, rows }) {
  return (
    heading('Traces', 'Inspect the calls, checks and responses behind each finished run.') +
    `<section class="card listing"><div class="toolbar">${searchBox('Search tasks or experiments…')}${agentSelect(agents)}${outcomeSelect()}${sampleNote(rows)}</div>
    <div id="results" aria-live="polite"></div></section>`
  )
}
export function tracePage(data, offset, agents) {
  const items = data.items.map((r) => ({
    ...r,
    agent_name: agents.find((a) => a.id === r.agent_id)?.name || r.agent_id,
  }))
  return (
    runsTable(items) +
    (data.total > 0
      ? `<div class="pager"><span>${offset + 1}–${offset + items.length} of ${data.total} runs</span><button data-action="prev" ${offset ? '' : 'disabled'}>Previous</button>
    <button data-action="next" ${offset + items.length >= data.total ? 'disabled' : ''}>Next</button></div>`
      : '')
  )
}
export function detail(e, agents) {
  const info = [
    e.dataset_name + ' v' + e.dataset_version,
    stamp(e.created_at),
    e.example ? 'Example experiment' : '',
  ]
    .filter(Boolean)
    .join('  ·  ')
  return (
    `<a href="#experiments" class="link return">${icon('back', 15)}All experiments</a>` +
    heading(
      e.name,
      info,
      `<button data-action="export">${icon('download', 16)}Export JSON</button>` +
        (active(e)
          ? '<button data-action="cancel">Cancel experiment</button>'
          : `<button class="primary" data-action="rerun">${icon('repeat', 16)}Run again</button>`),
    ) +
    `<section class="card listing"><div class="panel-title"><div class="inline"><h2>Agent results</h2>${badge(e.status)}</div>
        <span class="muted">${e.finished} of ${e.total} runs finished</span></div>
      ${active(e) ? `<div class="progress"><i style="width:${e.progress}"></i></div>` : ''}
      ${metricsTable(e.metrics)}</section>
      <section class="card listing"><div class="toolbar"><h2>Task runs</h2><div class="grow"></div>${agentSelect(agents.filter((a) => e.agent_ids.includes(a.id)))}${outcomeSelect()}</div>
      <div id="results">${runsTable(e.runs, e.id)}</div></section>`
  )
}

export function traceContent(e, r) {
  return `<div class="inline">${badge(resultLabel(r))}<b>${esc(r.agent_name)}</b><span class="muted">Run #${r.repetition}</span></div>
    <div class="trace-meta">${esc(e.name)} · ${ms(r.latency_ms)} · ${r.tokens ?? 'Unknown'} tokens · ${price(r.cost_usd)} cost</div>
    <h3>Customer request</h3><p>${esc(r.prompt)}</p><h3>Agent response</h3>
    <p class="response">${esc(r.error || r.response || (active(r) ? 'Waiting for the agent…' : 'No response recorded.'))}</p>
    ${r.checks.length ? '<h3>Evaluation checks</h3>' : ''}
    ${r.checks.map((c) => `<div class="checkline"><span class="${c.passed ? 'success' : 'error'}">${icon(c.passed ? 'pass' : 'fail', 17)}</span><div><strong>${esc(c.name)}</strong><p>${esc(c.detail)}</p></div></div>`).join('')}
    ${r.events.length ? '<h3>Execution trace</h3>' : ''}
    ${r.events
      .map(
        (
          ev,
        ) => `<details><summary>${icon(ev.kind === 'model' ? 'bot' : 'tool', 17)}<span class="${ev.status === 'error' ? 'error' : ''}">${esc(ev.name)}</span>
      <small>${ms(ev.duration_ms)}</small>${icon('down', 14)}</summary><pre>${esc(ev.detail)}</pre></details>`,
      )
      .join('')}`
}

export function compare(state, id) {
  const list = state.rows.filter((e) => e.agent_ids.length > 1 && e.scored)
  const selected = list.find((e) => e.id === id) || list[0]
  return (
    heading('Compare', 'Compare agents on the same tasks within an experiment.') +
    (!selected
      ? `<section class="card">${empty('No comparisons yet', 'Run at least two agents together to compare their scores.', start)}</section>`
      : `<section class="card listing"><div class="toolbar"><h2>Experiment</h2>
        ${select(
          'Comparison experiment',
          'compare-id',
          list.map((e) => [e.id, e.name + ' · ' + date(e.created_at)]),
          selected.id,
          'flask',
        )}${sampleNote([selected])}
        <div class="grow"></div><a class="link blue-link" href="${experimentUrl(selected)}">View runs ${icon('arrow', 16)}</a></div>
      ${metricsTable(selected.metrics)}</section><section id="matrix" class="card listing" data-id="${selected.id}"></section>`)
  )
}
export function matrix(e) {
  const tasks = new Map()
  for (const r of e.runs) {
    if (!tasks.has(r.task_id)) tasks.set(r.task_id, { name: r.task_name, agents: {} })
    const agents = tasks.get(r.task_id).agents
    ;(agents[r.agent_id] ??= []).push(r)
  }
  const lines = [...tasks.values()].map(
    (t) =>
      `<tr><td class="bold">${esc(t.name)}</td>${e.agent_ids
        .map((id) => {
          const runs = t.agents[id],
            scored = runs.filter((r) => r.passed != null),
            n = scored.filter((r) => r.passed).length
          const r = runs.find((r) => r.passed === false) || runs.find((r) => r.error) || runs[0]
          return `<td><button class="link ${!scored.length ? '' : n === scored.length ? 'success' : 'error'}" data-action="trace" data-ref="${e.id}/${r.id}">${scored.length ? icon(n === scored.length ? 'pass' : 'fail', 16) : ''}${scored.length ? n + '/' + scored.length + ' passed' : badge(resultLabel(r))}</button></td>`
        })
        .join('')}</tr>`,
  )
  return (
    `<div class="panel-title"><h2>Task comparison</h2><span class="muted">Select a result to inspect its trace</span></div>` +
    resultsTable(['Task', ...e.agent_names.map(esc)], lines)
  )
}
