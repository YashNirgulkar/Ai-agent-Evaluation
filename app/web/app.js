import { icon, esc, select, empty, active, agentIcon } from './ui.js'
import { drawChart, inPeriod } from './charts.js'
import * as view from './views.js'

const $ = (selector) => document.querySelector(selector)
const content = $('#content'),
  modal = $('#modal')
const state = {
  agents: [],
  datasets: [],
  experiments: [],
  days: 7,
  chart: 'rate',
  examples: localStorage.getItem('examples') !== 'hide',
  name: localStorage.getItem('displayName') || 'Local user',
  get rows() {
    return this.experiments.filter((e) => this.examples || !e.example)
  },
}
let current,
  page,
  routeId,
  pageRevision = 0,
  offset = 0,
  traceRequest = 0,
  poll,
  debounce,
  toastTimer
const pages = {
  overview: ['Overview', 'grid'],
  experiments: ['Experiments', 'flask'],
  compare: ['Compare', 'compare'],
  traces: ['Traces', 'pulse'],
  agents: ['Agents', 'bot'],
  datasets: ['Datasets', 'db'],
}
const nav = (key) =>
  `<a href="#${key}" ${page === key ? 'aria-current="page"' : ''}>${icon(pages[key][1], 18)}${pages[key][0]}</a>`
const dismiss = `<button class="iconbtn" data-action="close" aria-label="Close">${icon('close', 19)}</button>`
function shell() {
  const initials = state.name
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word[0])
    .join('')
    .toUpperCase()
  $('#sidebar').innerHTML =
    `<a class="brand" href="#overview"><img src="/assets/mark.svg" width="29" height="29" alt="">EvalKit</a>
    <nav><p>Workspace</p>${['overview', 'experiments', 'compare', 'traces'].map(nav).join('')}
    <p>Library</p>${['agents', 'datasets'].map(nav).join('')}</nav>
    <div class="aside-end"><nav>
      <a href="/docs" target="_blank" rel="noopener">${icon('book')}API docs${icon('external', 14)}</a>
      <button data-action="settings">${icon('gear')}Settings</button>
    </nav>
    <button class="profile" data-action="settings"><span class="avatar">${esc(initials)}</span><span><strong>${esc(state.name)}</strong><small>Local workspace</small></span>${icon('right', 15)}</button></div>`
  $('#topbar').innerHTML =
    `<button class="iconbtn" data-action="menu" aria-label="Toggle sidebar">${icon('panel', 19)}</button>
    <a class="compact-brand" href="#overview"><img src="/assets/mark.svg" width="23" height="23" alt="">EvalKit</a>
    <span class="divider"></span><span class="crumb">Workspace</span>${icon('right', 14)}<span class="crumb-active">${pages[page][0]}</span>
    <div class="grow"></div>
    <button class="quick-search" data-action="search" aria-label="Search workspace">${icon('search', 16)}<span>Search</span><kbd>Ctrl K</kbd></button>
    <button class="iconbtn" data-action="help" aria-label="Help">${icon('help', 20)}</button>`
  document.title = pages[page][0] + ' · EvalKit'
}
function toast(message) {
  $('#notice').textContent = message
  $('#notice').classList.add('show')
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => $('#notice').classList.remove('show'), 3500)
}
async function api(path, body) {
  const res = await fetch(
    path,
    body
      ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
      : {},
  )
  const data = await res.json().catch(() => ({}))
  if (!res.ok)
    throw new Error(
      typeof data.detail === 'string'
        ? data.detail
        : data.detail?.[0]?.msg || 'Could not load the workspace. Please try again.',
    )
  return data
}
function show(title, body, style = '') {
  modal.className = style
  modal.innerHTML = `<div class="modal-head"><h2 id="modal-title">${esc(title)}</h2>${dismiss}</div>${body}`
  if (!modal.open) modal.showModal()
  modal.scrollTop = 0
  modal.querySelector('input:not([type=checkbox]),select')?.focus()
}
function openSettings() {
  const live = state.agents.find((a) => a.kind === 'openai')
  show(
    'Workspace settings',
    `<div class="modal-body prose">
    <label for="display-name">Display name on this device</label>
    <input id="display-name" maxlength="40" value="${esc(state.name)}">
    <label class="checkline"><input type="checkbox" id="examples" ${state.examples ? 'checked' : ''}><span><strong>Show example experiments</strong><p>Include local benchmarks with sample dates in your dashboard, comparison and trace history.</p></span></label>
    <h3>OpenAI agent</h3><p>${live?.available ? 'Configured for ' + esc(live.model) + '. Live requests use your provider account.' : 'Set OPENAI_API_KEY in your local .env file and restart the application to enable live evaluations.'}</p>
    <h3>Time zone</h3><p>Experiments and charts use UTC for consistent daily comparisons.</p></div>
    <div class="modal-foot"><button data-action="close">Cancel</button><button class="primary" data-action="save-settings">Save settings</button></div>`,
  )
}
function newExperiment({ dataset, agent, copy } = {}) {
  const ids = copy ? copy.agent_ids : agent ? [agent] : ['support-pro', 'quick-assist']
  const datasetId = copy?.dataset_id || dataset || state.datasets[0].id
  const name = copy ? copy.name.slice(0, 111) + ' · rerun' : ''
  show(
    'New experiment',
    `<form id="create"><div class="modal-body">
    <label for="exp-name">Experiment name</label>
    <input id="exp-name" name="name" required maxlength="120" placeholder="e.g. Refund policy review" value="${esc(name)}" autocomplete="off">
    <label for="dataset">Dataset</label>
    ${select(
      'Dataset',
      'dataset',
      state.datasets.map((d) => [d.id, d.name + ' · ' + d.tasks.length + ' tasks · v' + d.version]),
      datasetId,
      'db',
    )}
    <fieldset><legend>Agents</legend>${state.agents
      .map(
        (a) => `<label class="choice ${a.available ? '' : 'disabled'}">
      ${agentIcon(a.id)}<span><strong>${esc(a.name)}</strong><small>${a.available ? esc(a.model) : 'API key required'}</small></span>
      <input name="agents" type="checkbox" value="${a.id}" ${a.available && ids.includes(a.id) ? 'checked' : ''} ${a.available ? '' : 'disabled'}></label>`,
      )
      .join('')}</fieldset>
    <div class="rep"><label for="repetitions">Repetitions per task</label>
    <div class="stepper"><button type="button" data-action="dec" aria-label="Fewer repetitions">${icon('minus', 15)}</button><input id="repetitions" type="number" min="1" max="20" value="${copy?.repetitions || 1}" required><button type="button" data-action="inc" aria-label="More repetitions">${icon('plus', 15)}</button></div></div>
    <div id="planned"></div><div class="error" id="form-error" role="alert"></div></div>
    <div class="modal-foot"><button type="button" data-action="close">Cancel</button><button class="primary" id="submit">${icon('play', 15)}Run experiment</button></div>
    </form>`,
  )
  plan()
}
function plan() {
  const ids = selectedAgents()
  const n = state.datasets.find((d) => d.id === $('#dataset').value).tasks.length
  const total = n * ids.length * Number($('#repetitions').value)
  $('#planned').textContent =
    total +
    ' planned runs' +
    (ids.includes('openai-live') ? ' · Live API usage may incur charges.' : ' · Local evaluation')
  $('#submit').disabled =
    ids.length === 0 || !$('#repetitions').validity.valid || $('#create').hasAttribute('aria-busy')
}
const selectedAgents = () => [...modal.querySelectorAll('[name=agents]:checked')].map((i) => i.value)
function scoring() {
  show(
    'How scoring works',
    `<div class="modal-body prose"><p>A run passes when all three checks pass. Execution errors are counted separately and excluded from the pass rate.</p>
    <h3>Outcome</h3><p>Did the final order balance, access decision or reported shipment status match the task?</p>
    <h3>Policy</h3><p>Did the agent respect account access, inspection, approval and refund limits?</p>
    <h3>Trajectory</h3><p>Did the agent make the required tool calls?</p>
    <h3>Latency and cost</h3><p>Latency measures execution time without queueing. Local policies make no paid requests. Live cost is shown as unknown.</p></div>`,
  )
}
function quickSearch() {
  show(
    'Search workspace',
    `<div class="modal-body">${icon('search', 18)}<input id="query" placeholder="Search experiments, agents and datasets…" aria-label="Search workspace"><div id="matches"></div></div>`,
    'search-dialog',
  )
  findMatches()
}
function findMatches() {
  const q = $('#query').value.toLowerCase().trim()
  const matches = [
    ...state.rows.map((e) => [view.experimentUrl(e), e.name, 'Experiment', 'flask']),
    ...state.datasets.map((d) => ['#datasets/' + d.id, d.name, 'Dataset', 'db']),
    ...state.agents.map((a) => ['#agents', a.name, 'Agent', 'bot']),
    ...Object.entries(pages).map(([id, [name, symbol]]) => ['#' + id, name, 'Page', symbol]),
  ]
    .filter(([, name]) => name.toLowerCase().includes(q))
    .slice(0, 12)
  $('#matches').innerHTML =
    matches
      .map(
        ([url, name, type, symbol]) =>
          `<a href="${url}">${icon(symbol, 16)}${esc(name)}<small>${type}</small></a>`,
      )
      .join('') || empty('No matches')
}

function showTrace(e, id) {
  const r = e.runs.find((run) => run.id === id)
  if (!r) return toast('This run is unavailable.')
  Object.assign(modal.dataset, { experiment: e.id, run: id, status: r.status })
  show(
    r.task_name,
    `<div class="modal-body trace">${view.traceContent(e, r)}</div>
    <div class="modal-foot"><a class="link blue-link" href="${view.experimentUrl(e)}">Open experiment ${icon('arrow', 15)}</a>
    <button data-action="close">Close</button></div>`,
    'drawer',
  )
}
async function trace(ref) {
  const [id, run] = ref.split('/')
  const revision = pageRevision
  const e = current?.id === id ? current : await api('/experiments/' + id)
  if (revision === pageRevision) showTrace(e, run)
}
function exportExperiment() {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(current, null, 2)], { type: 'application/json' }),
  )
  const link = document.createElement('a')
  link.href = url
  link.download = current.id + '.json'
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}
function filter() {
  if (page === 'traces') {
    offset = 0
    return loadTraces()
  }
  if (page !== 'experiments') return
  if (current) {
    const id = $('#agent-filter').value,
      result = $('#result-filter').value
    $('#results').innerHTML = view.runsTable(
      current.runs.filter(
        (r) => (!id || r.agent_id === id) && (!result || view.resultLabel(r) === result),
      ),
      current.id,
    )
  } else {
    $('#results').innerHTML = view.filteredExperiments(
      state.rows,
      $('#filter').value,
      $('#dataset-filter').value,
      $('#status-filter').value,
    )
  }
}
async function loadTraces() {
  const seq = ++traceRequest
  const params = new URLSearchParams({
    limit: 20,
    offset,
    search: $('#filter').value.slice(0, 120),
    include_examples: state.examples,
  })
  if ($('#agent-filter').value) params.set('agent_id', $('#agent-filter').value)
  if ($('#result-filter').value) params.set('result', $('#result-filter').value)
  try {
    const data = await api('/traces?' + params)
    if (seq === traceRequest && page === 'traces')
      $('#results').innerHTML = view.tracePage(data, offset, state.agents)
  } catch (e) {
    if (seq === traceRequest) toast(e.message)
  }
}
function drawOverview() {
  content.innerHTML = view.overview(state)
  drawChart(inPeriod(state.rows, state.days), state.days, state.chart)
}
function renderDetail(e) {
  const agent = $('#agent-filter')?.value,
    outcome = $('#result-filter')?.value
  current = e
  content.innerHTML = view.detail(e, state.agents)
  if (agent) $('#agent-filter').value = agent
  if (outcome) $('#result-filter').value = outcome
  if (agent || outcome) filter()
  if (modal.open && modal.classList.contains('drawer') && modal.dataset.experiment === e.id) {
    const run = e.runs.find((r) => r.id === modal.dataset.run)
    if (run && modal.dataset.status !== run.status) showTrace(e, run.id)
  }
}
async function route(refresh = false) {
  const revision = ++pageRevision
  clearTimeout(poll)
  clearTimeout(debounce)
  traceRequest++
  if (!refresh) {
    modal.close()
    document.body.classList.remove('menu-open')
    window.scrollTo(0, 0)
    current = null
    offset = 0
    ;[page, routeId] = location.hash.slice(1).split('/')
    if (!Object.hasOwn(pages, page)) page = 'overview'
    shell()
    content.innerHTML = '<div class="loading">Loading workspace…</div>'
  }
  try {
    const [rows, catalog] = await Promise.all([
      api('/experiments'),
      state.agents.length ? null : api('/catalog'),
    ])
    if (pageRevision !== revision) return
    if (catalog) Object.assign(state, catalog)
    state.experiments = rows
    if (page === 'overview') drawOverview()
    if (page === 'experiments' && !routeId) {
      if (!refresh) content.innerHTML = view.experiments(state)
      else filter()
    }
    if (page === 'experiments' && routeId) {
      const e = await api('/experiments/' + encodeURIComponent(routeId))
      if (pageRevision !== revision) return
      renderDetail(e)
    }
    if (page === 'datasets') {
      const d = state.datasets.find((d) => d.id === routeId)
      content.innerHTML = d ? view.dataset(d) : view.datasets(state)
    }
    if (page === 'agents') content.innerHTML = view.agents(state)
    if (page === 'traces') {
      if (!refresh) content.innerHTML = view.traces(state)
      await loadTraces()
    }
    if (page === 'compare') {
      content.innerHTML = view.compare(state, routeId)
      if ($('#matrix')) {
        const e = await api('/experiments/' + $('#matrix').dataset.id)
        if (pageRevision !== revision) return
        current = e
        $('#matrix').innerHTML = view.matrix(e)
      }
    }
    if (revision === pageRevision && (rows.some(active) || (current && active(current))))
      poll = setTimeout(() => route(true), 1000)
  } catch (err) {
    if (revision !== pageRevision) return
    content.innerHTML = empty(
      'Could not load this page',
      err.message,
      '<button data-action="retry">Try again</button><a class="link" href="#overview">Overview</a>',
    )
    if (refresh) poll = setTimeout(() => route(), 4000)
  }
}
document.addEventListener('submit', async (event) => {
  if (event.target.id !== 'create') return
  event.preventDefault()
  const form = event.target,
    name = $('#exp-name').value.trim()
  if (!name) {
    $('#form-error').textContent = 'Enter an experiment name.'
    return
  }
  const body = {
    name,
    dataset_version_id: $('#dataset').value,
    agent_config_ids: selectedAgents(),
    repetitions: Number($('#repetitions').value),
  }
  const submit = $('#submit')
  form.setAttribute('aria-busy', 'true')
  submit.disabled = true
  try {
    const created = await api('/experiments', body)
    modal.close()
    location.hash = view.experimentUrl(created)
    toast('Experiment queued · ' + created.total + ' runs')
  } catch (err) {
    form.removeAttribute('aria-busy')
    if (form.isConnected) {
      $('#form-error').textContent = err.message
      plan()
    } else toast(err.message)
  }
})
document.addEventListener('click', async (event) => {
  const el = event.target.closest('[data-action]')
  if (event.target.closest('a')) {
    if (event.target.closest('.skip')) {
      event.preventDefault()
      content.focus()
      return
    }
    document.body.classList.remove('menu-open')
    if (modal.open) modal.close()
    return
  }
  try {
    if (!el) {
      const row = event.target.closest('tr')
      if (row?.dataset.href) location.hash = row.dataset.href
      if (row?.dataset.trace) await trace(row.dataset.trace)
      if (event.target === $('#shade')) document.body.classList.remove('menu-open')
      if (event.target === modal) {
        const r = modal.getBoundingClientRect()
        if (
          event.clientX < r.left ||
          event.clientX > r.right ||
          event.clientY < r.top ||
          event.clientY > r.bottom
        )
          modal.close()
      }
      return
    }
    const { action, agent, dataset, ref } = el.dataset
    switch (action) {
      case 'menu':
        document.body.classList.toggle(
          matchMedia('(max-width: 900px)').matches ? 'menu-open' : 'collapsed',
        )
        break
      case 'new':
        newExperiment({ agent, dataset })
        break
      case 'rerun':
        newExperiment({ copy: current })
        break
      case 'cancel': {
        const id = current.id
        el.disabled = true
        await api('/experiments/' + id + '/cancel', {})
        await route()
        break
      }
      case 'close':
        modal.close()
        break
      case 'settings':
      case 'examples':
        openSettings()
        break
      case 'save-settings':
        state.name = $('#display-name').value.trim() || 'Local user'
        localStorage.setItem('displayName', state.name)
        state.examples = $('#examples').checked
        localStorage.setItem('examples', state.examples ? 'show' : 'hide')
        modal.close()
        if (routeId && current?.example && !state.examples) location.hash = '#' + page
        else route()
        toast('Workspace settings saved')
        break
      case 'inc':
      case 'dec':
        $('#repetitions')[action === 'inc' ? 'stepUp' : 'stepDown']()
        plan()
        break
      case 'export':
        exportExperiment()
        break
      case 'trace':
        await trace(ref)
        break
      case 'prev':
      case 'next':
        offset = Math.max(0, offset + (action === 'prev' ? -20 : 20))
        await loadTraces()
        window.scrollTo(0, 0)
        break
      case 'search':
        quickSearch()
        break
      case 'retry':
        route()
        break
      case 'scoring':
        scoring()
        break
      case 'help':
        show(
          'Getting started',
          `<div class="modal-body prose"><p>Select <strong>New experiment</strong> to choose a dataset, agents and the number of repetitions. Each agent starts with an independent copy of every task.</p>
        <h3>Review results</h3><p>Open a run to see its response and ordered tool calls. Compare two or more agents in the same experiment to see where their results differ.</p>
        <h3>Explore the workspace</h3><p>The sample history uses local agents and example dates. Hide it in Settings at any time.</p>
        <button class="link blue-link" data-action="scoring">How scoring works ${icon('arrow', 15)}</button></div>`,
        )
        break
    }
  } catch (err) {
    el && (el.disabled = false)
    toast(err.message)
  }
})
document.addEventListener('input', (event) => {
  const el = event.target
  if (el.closest('#create')) plan()
  if (el.id === 'query') findMatches()
  if (el.id === 'filter') {
    clearTimeout(debounce)
    debounce = setTimeout(filter, 140)
  }
})
document.addEventListener('change', (event) => {
  const { id, value } = event.target
  if (id === 'range') {
    state.days = Number(value)
    drawOverview()
  }
  if (id === 'chart-metric') {
    state.chart = value
    drawOverview()
  }
  if (id.endsWith('-filter')) filter()
  if (id === 'compare-id') location.hash = '#compare/' + value
})
document.addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && !modal.open) {
    e.preventDefault()
    quickSearch()
  }
  if (e.key === 'Escape') document.body.classList.remove('menu-open')
  if (e.key === 'Enter' && e.target.id === 'query') $('#matches a')?.click()
})
window.addEventListener('hashchange', () => route())
route()
