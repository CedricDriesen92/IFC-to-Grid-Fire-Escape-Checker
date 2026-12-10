// The results panel: summary, table of spaces, details of the selected one, compartments.
import { state, emit, routeStatus } from './state.js';
import { api } from './api.js';
import { errorToast, toast } from './ui.js';

const KIND = { outside: 'outside', stairwell: 'stairwell', 'stairwell door': 'stair door', 'evacuation route': 'evac. route' };
let sortKey = 'status', sortDir = -1;

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function floorName(i) {
    const f = state.project.meta.floors[i];
    return (f && f.name) || `Floor ${i + 1}`;
}

function rows() {
    const res = state.results;
    const filter = $('results-filter').value;
    const thisFloor = $('results-this-floor').checked;
    const q = $('results-search').value.trim().toLowerCase();
    const order = { day: 0, night: 1, none: 2, ok: 3 };
    const list = res.routes.map(r => ({ r, status: routeStatus(r) })).filter(({ r, status }) => {
        if (thisFloor && r.floor !== state.currentFloor) return false;
        if (q && !r.space_name.toLowerCase().includes(q)) return false;
        if (filter === 'problems') return status !== 'ok';
        if (filter === 'noroute') return r.distance == null;
        if (filter === 'ok') return status === 'ok';
        return true;
    });
    const key = {
        status: x => order[x.status], name: x => x.r.space_name.toLowerCase(), floor: x => x.r.floor,
        use: x => x.r.use || '', distance: x => x.r.distance ?? 1e9, kind: x => x.r.exit_kind || '',
        second: x => x.r.second_exit_distance ?? (x.r.second_exit_beyond ? 1e8 : -1),
    }[sortKey];
    list.sort((a, b) => {
        const ka = key(a), kb = key(b);
        return (ka < kb ? -1 : ka > kb ? 1 : 0) * (sortKey === 'status' ? 1 : sortDir);
    });
    return list;
}

export function renderResults() {
    const res = state.results;
    const panel = $('results');
    if (!res) { panel.classList.add('hidden'); renderHeightInfo(); return; }
    panel.classList.remove('hidden');
    $('results-stale').classList.toggle('hidden', !res.stale);

    const counts = { ok: 0, problems: 0, noroute: 0 };
    for (const r of res.routes) {
        if (r.distance == null) counts.noroute++;
        else if (routeStatus(r) === 'ok') counts.ok++;
        else counts.problems++;
    }
    $('results-summary').innerHTML = `
        <div class="card"><b>${res.routes.length}</b>spaces</div>
        <div class="card"><b class="text-green-400">${counts.ok}</b>OK</div>
        <div class="card"><b class="text-red-400">${counts.problems}</b>problems</div>
        <div class="card"><b class="text-gray-300">${counts.noroute}</b>no route</div>`;

    const tbody = $('results-table').querySelector('tbody');
    tbody.innerHTML = rows().map(({ r, status }) => {
        const second = r.second_exit_distance != null ? r.second_exit_distance.toFixed(1) : (r.second_exit_beyond ? `>${r.second_exit_beyond}` : '');
        const useTitle = r.use_source === 'name' ? 'guessed from the name' : r.use_source === 'ifc' ? 'from the IFC' : r.use_source === 'set' ? 'set here' : 'unknown, so both limits apply';
        return `<tr class="row ${r.space_id === state.selected ? 'selected' : ''}" data-id="${esc(r.space_id)}">
            <td><span class="dot ${status}"></span></td>
            <td class="name">${esc(r.space_name)}</td>
            <td>${esc(floorName(r.floor))}</td>
            <td><select data-use="${esc(r.space_id)}" title="${useTitle}">
                <option value="" ${!r.use ? 'selected' : ''}>day/night</option>
                <option value="day" ${r.use === 'day' ? 'selected' : ''}>day</option>
                <option value="night" ${r.use === 'night' ? 'selected' : ''}>night</option></select></td>
            <td class="text-right">${r.distance != null ? r.distance.toFixed(1) : '–'}</td>
            <td>${esc(KIND[r.exit_kind] || '')}</td>
            <td class="text-right">${second}</td></tr>`;
    }).join('');

    renderDetail();
    renderCompartments();
    renderBuilding();
    renderFindings();
    renderHeightInfo();
    $('not-checked').innerHTML = res.not_checked.map(t => `<li>${esc(t)}</li>`).join('');
}

export function renderDetail() {
    const box = $('results-detail');
    const r = state.results && state.results.routes.find(x => x.space_id === state.selected);
    if (!r) { box.classList.add('hidden'); return; }
    box.classList.remove('hidden');
    const comp = state.results.compartments.find(c => c.id === r.compartment);
    const v = r.violations;
    const list = (title, items) => items.length ? `<div class="font-semibold mt-1">${title}</div><ul class="list-disc pl-4">${items.map(i => `<li>${esc(i)}</li>`).join('')}</ul>` : '';
    const bottleneck = r.diagnosis && r.diagnosis.cell ? `<button class="btn mt-1" id="goto-bottleneck">Show bottleneck</button>` : '';
    box.innerHTML = `
        <div class="font-semibold text-base">${esc(r.space_name)}</div>
        <div class="text-xs text-gray-400">${esc(floorName(r.floor))} · ${r.area ? r.area.toFixed(1) + ' m²' : ''} · ${esc(comp ? comp.name : '')}, ${comp ? comp.needed : 1} exit${comp && comp.needed > 1 ? 's' : ''} required</div>
        ${r.distance != null ? `<div>To the ${esc(r.exit_kind || 'exit')}: <b>${r.distance.toFixed(1)} m</b>${r.second_exit_distance != null ? `, second exit <b>${r.second_exit_distance.toFixed(1)} m</b>` : ''} · ${r.exit_identity_uncertain ? 'at least ' : ''}${r.exits_reachable} exit${r.exits_reachable === 1 ? '' : 's'} reachable</div>` : ''}
        ${list('General', v.general)}${list('Day occupancy', v.daytime)}${list('Night occupancy', v.nighttime)}
        ${!v.general.length && !v.daytime.length && !v.nighttime.length ? '<div class="text-green-400">OK</div>' : ''}
        ${bottleneck}`;
    const b = $('goto-bottleneck');
    if (b) b.onclick = () => emit('goto', { row: r.diagnosis.cell[0], col: r.diagnosis.cell[1], floor: r.diagnosis.cell[2] });
}

function renderCompartments() {
    const tbody = $('compartments-table').querySelector('tbody');
    tbody.innerHTML = `<tr class="text-gray-400"><td>Compartment</td><td class="text-right">Area</td><td>Occupancy</td><td class="text-right">Exits</td></tr>` +
        state.results.compartments.map(c => `<tr>
            <td class="pr-1">${esc(c.name)}</td>
            <td class="text-right pr-1">${c.area ? Math.round(c.area) + ' m²' : ''}</td>
            <td><input type="number" min="0" class="inp w-20" data-occ="${esc(c.id)}" value="${c.occupancy ?? ''}" placeholder="persons"
                 title="${c.occupancy_source ? 'from ' + c.occupancy_source : 'not given, so one exit'}">
                ${c.estimate_s10 ? `<button class="btn" data-est="${esc(c.id)}" data-val="${c.estimate_s10}" title="One person per 10 m² (annex 1, 1.6.2)">S/10</button>` : ''}</td>
            <td class="text-right">${c.needed}</td></tr>`).join('');
}

export function initResults() {
    ['results-filter', 'findings-filter', 'results-this-floor', 'results-search'].forEach(id => $(id).addEventListener('input', renderResults));
    document.querySelectorAll('#results-tabs [data-tab]').forEach(b => b.onclick = () => setTab(b.dataset.tab));
    $('findings-view').addEventListener('click', e => {
        const el = e.target.closest('.finding.go');
        if (!el) return;
        document.querySelectorAll('.finding.picked').forEach(x => x.classList.remove('picked'));
        el.classList.add('picked');
        const f = state.results.findings[Number(el.dataset.i)];
        const route = state.results.routes.find(r => r.space_id === f.space_id);
        if (route && state.selected !== route.space_id) emit('select', route.space_id);
        if (f.cell) emit('goto', { row: f.cell[0], col: f.cell[1], floor: f.cell[2] ?? f.floor, mark: true });
    });
    $('results-close').onclick = () => $('results').classList.add('hidden');
    $('results-table').querySelector('thead').addEventListener('click', e => {
        const key = e.target.closest('th')?.dataset.sort;
        if (!key) return;
        sortDir = key === sortKey ? -sortDir : 1;
        sortKey = key;
        renderResults();
    });
    $('results-table').querySelector('tbody').addEventListener('click', e => {
        if (e.target.tagName === 'SELECT' || e.target.tagName === 'OPTION') return;
        const row = e.target.closest('tr.row');
        if (row) emit('select', row.dataset.id);
    });
    $('results-table').querySelector('tbody').addEventListener('change', async e => {
        const id = e.target.dataset.use;
        if (!id) return;
        const value = e.target.value || null;
        try {
            await api.overrides(state.project.id, { use: { [id]: value } });
            const r = state.results.routes.find(x => x.space_id === id);
            if (r) { r.use = value; r.use_source = value ? 'set' : null; }
            emit('rerun');
        } catch (err) { errorToast(err); }
    });
    const compTable = $('compartments-table');
    compTable.addEventListener('change', async e => {
        const id = e.target.dataset.occ;
        if (!id) return;
        await setOccupancy(id, e.target.value === '' ? null : Number(e.target.value));
    });
    compTable.addEventListener('click', async e => {
        const id = e.target.dataset.est;
        if (!id) return;
        await setOccupancy(id, Number(e.target.dataset.val));
    });
}

async function setOccupancy(id, value) {
    try {
        await api.overrides(state.project.id, { occupancy: { [id]: value } });
        emit('rerun');
    } catch (err) { errorToast(err); }
}

// ------------------------------------------------------------------ height class, building checks, readiness

const CLASS_NAME = { LG: 'low', MG: 'medium-height', HG: 'high' };
const ANNEX = { LG: '2/1', MG: '3/1', HG: '4/1' };
const STATUS_ORDER = ['fail', 'check', 'no_data', 'pass'];
const STATUS_LABEL = { fail: 'Fail', check: 'Check', no_data: 'No data', pass: 'Pass' };
let tab = 'spaces';

export function renderHeightInfo() {
    const box = $('height-info');
    const chosen = $('height-class').value;
    const b = state.results && state.results.building;
    let text = '';
    if (b && b.h != null) {
        const auto = `h ≈ ${b.h.toFixed(1)} m (${esc(floorName(b.top))} above ${esc(floorName(b.base))})`;
        text = !chosen ? `${auto}: ${b.class}.` : chosen === b.class ? `${auto}: ${b.class}, as set.`
            : `Set to ${chosen}. From the storeys: ${auto}, which is ${b.class}.`;
        if (b.near_limit) text += ' <span class="text-amber-300">Close to a class limit: check h against the road level.</span>';
    } else if (b) {
        text = chosen ? `Set to ${chosen}.` : 'One occupied floor: LG unless set otherwise.';
    } else {
        text = chosen ? `Set to ${chosen}.` : 'Worked out from the storeys when the checks run.';
    }
    box.innerHTML = text;
    const cls = chosen || (b && b.class_used);
    $('scope-line').textContent = cls ? `KB 7 July 1994, annex ${ANNEX[cls]}, ${CLASS_NAME[cls]} buildings (${cls}).`
        : 'KB 7 July 1994, annex 2/1, 3/1 or 4/1 by height class.';
}

export function renderReadiness() {
    const box = $('readiness');
    const r = state.project && state.project.readiness;
    if (!r || !r.checks.length) { box.classList.add('hidden'); return; }
    box.classList.remove('hidden');
    const icon = { ok: '<span class="text-green-400">✓</span>', warn: '<span class="text-amber-300">!</span>', missing: '<span class="text-red-400">✗</span>' };
    const warn = r.checks.filter(c => c.status !== 'ok').length;
    $('readiness-badge').innerHTML = warn ? `<span class="badge-warn">${warn} to improve</span>` : '<span class="text-green-400">complete</span>';
    $('readiness-files').innerHTML = r.files.map(f => esc([f.name, f.schema, f.application, f.discipline].filter(Boolean).join(' · '))).join('<br>');
    $('readiness-list').innerHTML = r.checks.map(c => `<li class="flex gap-1"><span class="w-3 shrink-0">${icon[c.status] || ''}</span><span>${esc(c.text)}</span></li>`).join('');
    if (warn && box.dataset.seen !== state.project.id) { box.open = true; box.dataset.seen = state.project.id; }
}

function findingRows() {
    const res = state.results;
    const filter = $('findings-filter').value;
    const thisFloor = $('results-this-floor').checked;
    const q = $('results-search').value.trim().toLowerCase();
    return (res.findings || []).filter(f => {
        if (filter === 'open' && f.status === 'pass') return false;
        if (!['open', 'all'].includes(filter) && f.status !== filter) return false;
        if (thisFloor && f.floor != null && f.floor !== state.currentFloor) return false;
        if (q && !`${f.text} ${f.space || ''} ${f.article || ''}`.toLowerCase().includes(q)) return false;
        return true;
    });
}

function renderFindings() {
    const res = state.results;
    const counts = res.finding_counts || {};
    const open = (counts.fail || 0) + (counts.check || 0);
    const badge = $('findings-badge');
    badge.innerHTML = res.findings ? `<span class="${counts.fail ? 'text-red-300' : open ? 'text-amber-300' : 'text-green-300'}">${counts.fail || 0} / ${counts.check || 0} / ${counts.no_data || 0}</span>` : '';
    badge.title = 'fail / check / no data';
    if (tab !== 'findings') return;
    const view = $('findings-view');
    if (!res.findings) { view.innerHTML = '<p class="p-3 text-xs text-gray-400">Run the checks again for the building checks.</p>'; return; }
    const list = findingRows();
    if (!list.length) { view.innerHTML = '<p class="p-3 text-xs text-gray-400">Nothing here.</p>'; return; }
    let html = '';
    for (const status of STATUS_ORDER) {
        const items = list.filter(f => f.status === status);
        if (!items.length) continue;
        html += `<div class="px-3 pt-2 pb-1 font-semibold text-xs sticky top-0 bg-dark-200"><span class="dot ${status}"></span> ${STATUS_LABEL[status]} (${items.length})</div>`;
        html += items.map(f => {
            const i = res.findings.indexOf(f);
            const where = [f.space, f.floor != null ? floorName(f.floor) : null].filter(Boolean).map(esc).join(' · ');
            const go = f.cell || res.routes.some(r => r.space_id === f.space_id);
            const elements = f.guids && f.guids.length ? ` · ${f.guids.length} element${f.guids.length > 1 ? 's' : ''}` : '';
            return `<div class="finding ${go ? 'go' : ''}" data-i="${i}" title="${go ? 'Show on the plan' : ''}">
                <div>${esc(f.text)}</div>
                <div class="text-gray-500">${esc(f.article || '')}${where ? ' · ' + where : ''}${elements}</div></div>`;
        }).join('');
    }
    view.innerHTML = html;
}

function setTab(name) {
    tab = name;
    document.querySelectorAll('#results-tabs [data-tab]').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
    $('spaces-view').classList.toggle('hidden', name !== 'spaces');
    $('findings-view').classList.toggle('hidden', name !== 'findings');
    $('results-filter').classList.toggle('hidden', name !== 'spaces');
    $('findings-filter').classList.toggle('hidden', name !== 'findings');
    renderResults();
}

function renderBuilding() {
    const b = state.results.building;
    if (!b) { $('results-building').innerHTML = ''; return; }
    const cls = b.class_used;
    const h = b.h != null ? ` · h ≈ ${b.h.toFixed(1)} m` : '';
    $('results-building').innerHTML = `<b>${cls}</b>, ${CLASS_NAME[cls]} building${h}${b.set ? ' (class set by hand)' : ''} · KB annex ${ANNEX[cls]}`;
}
