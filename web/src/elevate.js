// Layered panels shared by several screens (styles in design/elevate.css):
//   · the fact strip under every page header: the student's real limits at a glance
//   · the evidence ledger: what we know and how sure we are (source and weight of every item)
//   · the gap-to-goal panel: evidence-weighted level against what the goal needs, one bar per goal skill
//   · the difficulty ladder that explains the adaptive level check
import { esc } from './ui.js';
import { buddy } from './buddy.js';

// ------------------------------------------------------------------ fact strip
const NO_STRIP = new Set(['#welcome', '#start', '#onboard', '#admin']);

function factStripHtml(p) {
  const tiers = p.evidence_by_tier || {};
  const facts = [
    ['Semester', `${p.current_semester} of 8`],
    ['CGPA', p.cgpa != null ? Number(p.cgpa).toFixed(1) : '—'],
    ['Hours', p.weekly_hours_cap ? `${p.weekly_hours_cap} h/week` : 'not set'],
    ['Credit cap', p.credit_cap ? `${p.credit_cap} / sem` : 'institute rule'],
    ['Backlogs', String(p.backlogs || 0)],
    ['Evidence', `${tiers.strong || 0} strong · ${tiers.weak || 0} weak`],
    ['Plan', `v${p.plan_version || 1}`],
  ];
  return `<div class="fact-strip" aria-label="What the plan works within">${facts.map(([k, v]) =>
    `<span class="fact"><span class="fact-k">${esc(k)}</span><span class="fact-v">${esc(v)}</span></span>`).join('')}</div>`;
}

/** Puts the fact strip under the first page header of every student screen, whenever a screen draws one. */
export function mountFactStrip(screenEl, getProfile) {
  if (!screenEl) return;
  let queued = false;
  const place = () => {
    queued = false;
    const p = getProfile();
    if (!p || NO_STRIP.has(location.hash.split('?')[0])) return;
    const head = screenEl.querySelector('.page-head, .screen-header');
    // the student's own companion in the top-right corner of the page header: one tap to Ask the buddy.
    // Not on Home (the companion beside "Hi <name>" is that link there) and not on the chat page itself.
    const corner = head;
    if (corner && !location.hash.startsWith('#chat')) {
      corner.classList.add('has-head-buddy');
      const hbMarkup = `<a class="head-buddy" href="#chat" aria-label="Ask buddy">
        ${buddy('idle', 52)}<span class="hb-tip" aria-hidden="true">Ask buddy</span></a>`;
      const existing = corner.querySelector('.head-buddy');
      if (!existing) corner.insertAdjacentHTML('beforeend', hbMarkup);
    }
    if (!head || head.nextElementSibling?.classList.contains('fact-strip')) return;
    head.insertAdjacentHTML('afterend', factStripHtml(p));
  };
  new MutationObserver(() => { if (!queued) { queued = true; requestAnimationFrame(place); } })
    .observe(screenEl, { childList: true, subtree: true });
  window.addEventListener('ebuddy:prefs', () => {
    const hb = screenEl.querySelector('.head-buddy');
    if (hb) hb.innerHTML = `${buddy('idle', 52)}<span class="hb-tip" aria-hidden="true">Ask buddy</span>`;
  });
}

/** Redraws a fact strip already on screen with a newer profile (after a re-plan). */
export function refreshFactStrip(screenEl, p) {
  const strip = screenEl && p ? screenEl.querySelector('.fact-strip') : null;
  if (strip) strip.outerHTML = factStripHtml(p);
}

// ------------------------------------------------------------------ evidence ledger
const SOURCE = {
  course_grade: ['Transcript', 'strong'],
  diagnostic: ['Assessed', 'assessed'], timed_quiz: ['Assessed', 'assessed'], quiz: ['Assessed', 'assessed'],
  topic_test: ['Assessed', 'assessed'], full_mock: ['Assessed', 'assessed'], official_gate: ['Assessed', 'assessed'],
  project_rubric: ['Reviewed', 'assessed'], mock_interview: ['Reviewed', 'assessed'],
  exercise: ['Practice', 'medium'], self_declaration: ['Self-declared', 'weak'],
};

/** What we know and how sure we are: the strongest recent items first, and a self-declared one if there is one. */
export function ledgerHtml(evidence, weights, max = 6, goalSkills = null) {
  const ev = evidence || [];
  if (!ev.length) return '';
  const sw = (weights && weights.source_weights) || {};
  const rank = { strong: 0, medium: 1, weak: 2 };
  // the skills the goal needs come first, so a first-year course outside the goal (e.g. Bio Science) does not fill the list
  const off = (e) => (goalSkills && goalSkills.size && !goalSkills.has(e.skill_id) ? 1 : 0);
  const sorted = [...ev].sort((a, b) => off(a) - off(b) || (rank[a.reliability_tier] ?? 3) - (rank[b.reliability_tier] ?? 3)
    || String(b.recorded_at).localeCompare(String(a.recorded_at)));
  const self = sorted.filter((e) => e.source_type === 'self_declaration').slice(0, 1);
  const rows = [...sorted.filter((e) => e.source_type !== 'self_declaration').slice(0, max - self.length), ...self];
  const kinds = [...new Set(rows.map((e) => (SOURCE[e.source_type] || ['Other', 'medium'])[0]))];
  return `<section class="el-ledger" aria-label="Profile ledger">
    <div class="el-ledger-head"><h3>What we know, and how sure</h3><span class="el-cap">Every item keeps its source</span></div>
    <div class="el-legend">${kinds.map((k) => `<span class="el-src el-src-${esc(k.toLowerCase().replace(/[^a-z]/g, ''))}">${esc(k)}</span>`).join('')}</div>
    <ul class="el-rows">${rows.map((e) => {
      const [label] = SOURCE[e.source_type] || ['Other'];
      const w = sw[e.source_type] ?? (e.reliability_tier === 'weak' ? 0.2 : 0.7);
      const score = e.score != null ? `${Math.round(e.score)} / 100` : '';
      return `<li class="el-row${e.source_type === 'self_declaration' ? ' is-weak' : ''}">
        <div class="el-what"><strong>${esc(e.skill_name || e.skill_id)}</strong><span class="el-meta">${esc(score)}${score && e.recorded_at ? ' · ' : ''}${esc(String(e.recorded_at || '').slice(0, 10))}</span></div>
        <span class="el-src el-src-${esc(label.toLowerCase().replace(/[^a-z]/g, ''))}">${esc(label)}</span>
        <span class="el-weight" title="Counts ${Math.round(w * 100)}% as much as an official result"><span class="el-wbar"><i style="width:${Math.round(w * 100)}%"></i></span><span class="el-wnum">weight ${w.toFixed(1)}</span></span>
      </li>`;
    }).join('')}</ul>
    <p class="el-foot">${ev.length} items in total. A test or a grade counts far more than a self-rating; a self-rating alone never skips a topic.</p>
  </section>`;
}

// ------------------------------------------------------------------ gap to goal
const PROVEN = new Set(['demonstrated', 'demonstrated_proficiency', 'proven', 'mastered']);

/** One bar per goal skill: the evidence-weighted level, a tick at what the goal needs, and the gap in points. */
export function gapPanelHtml(pf, goalName) {
  const skills = (pf && pf.skills) || [];
  if (!skills.length) return '';
  const rows = skills.map((s) => {
    const lvl = Math.max(0, Math.min(100, Number(s.estimated_level) || 0));
    const need = Math.max(0, Math.min(100, Number(s.required_level) || 0));
    const proven = PROVEN.has(s.status);
    const untested = s.status === 'no_evidence' || s.status === 'self_declared_only';
    const gap = Math.round(need - lvl);
    const tag = proven ? '<span class="gp-met">Proven ✓</span>'
      : untested ? `<span class="gp-none">${s.status === 'self_declared_only' ? 'Only self-rated' : 'Not tested yet'}</span>`
      : s.status === 'course_completed_only' ? '<span class="gp-none">Passed, not tested</span>'
      : gap <= 0 ? '<span class="gp-pts">Needs a test</span>' : `<span class="gp-pts">−${gap} pts</span>`;
    return `<li class="gp-row${proven ? ' is-proven' : ''}${untested ? ' is-untested' : ''}">
      <span class="gp-name">${esc(s.skill_name)}</span>
      <span class="gp-track" role="img" aria-label="${esc(s.skill_name)}: level ${Math.round(lvl)}, goal needs ${Math.round(need)}"><i style="width:${lvl}%"></i><b style="left:${need}%"></b></span>
      ${tag}</li>`;
  }).join('');
  const proven = skills.filter((s) => PROVEN.has(s.status)).length;
  return `<section class="gap-panel" aria-label="Gap to your goal">
    <div class="gap-head"><h3>Gap to ${esc(goalName || 'your goal')}</h3>
      <span class="gap-key">Bar = your level from evidence · Tick = what the goal needs</span></div>
    <ul class="gp-list">${rows}</ul>
    <p class="gap-foot">${proven} of ${skills.length} proven. A skill counts as proven only with a timed test at 70% or more and the level the goal needs; passing the course is tracked separately.</p>
  </section>`;
}

// ------------------------------------------------------------------ difficulty ladder (level check)
export function ladderHtml(start = 3) {
  return `<div class="dg-ladder" aria-hidden="true">${[5, 4, 3, 2, 1].map((n) =>
    `<span class="dg-rung${n === start ? ' is-start' : ''}${n < start ? ' is-below' : ''}">${n}${n === start ? '<em>start</em>' : ''}</span>`).join('')}</div>`;
}
