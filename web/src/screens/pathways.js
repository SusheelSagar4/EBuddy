import { api } from '../api/client.js';
import { esc, badge, errorBox, pageHeader } from '../ui.js';

// Every pathway the buddy supports. `families` are the goal families of /api/v2/goals that belong to it.
export const PATHWAYS = [
  { id: 'core', name: 'Core to Core', icon: '◎', families: ['Core'], href: '#core', cta: 'Open Core to Core',
    who: 'Students staying in their own discipline: EE power, VLSI; MME process, advanced, bio and energy materials.',
    does: ['Research route: faculty matching, guided paper reading, taster tasks, a readiness gate before approaching a professor',
           'Industry route: GATE phases, design tools, PSU and core internships', 'CGPA protection in exam weeks'] },
  { id: 'noncore', name: 'Core to Non-core', icon: '⌘', families: ['SDE', 'Data Analyst', 'AI / ML'], href: '#learn', cta: 'Open track in Learn',
    who: 'EE and MME students moving into software, data or AI/ML careers alongside the B.Tech.',
    does: ['Phase-by-phase career track on the roadmap, paced by weekly hours', 'Graded quick checks that count as assessed evidence',
           'Resources, practice problems and hackathons that unlock as phases are demonstrated'] },
  { id: 'mtech', name: 'Higher Studies / M.Tech', icon: '◇', families: ['Higher Studies'], href: '#mtech', cta: 'Open Core to M.Tech',
    who: 'Students aiming for GATE → M.Tech / MS(R) / PhD or PSU recruitment.',
    does: ['Eligibility and paper mapping, adaptive GATE diagnostic', 'Mock-based score band and Reach / Target / Safe tiers',
           'Interview practice with a rubric; placement-window conflict checks'], note: 'All M.Tech seed data is sample data and labelled so.' },
  { id: 'mba', name: 'Core to MBA', icon: '◆', families: ['MBA'], href: '#mba', cta: 'Open Core to MBA',
    who: 'Students considering management careers through CAT and other entrance routes.',
    does: ['Five routes compared side by side (no route is pushed)', 'Aptitude self-check across QA, DILR, VARC and a profile audit',
           'Weekly plan that protects CGPA; mocks, interview practice, re-planning'], note: 'MBA data is team-written and unverified; screens say so.' },
  { id: 'upsc', name: 'UPSC', icon: '§', families: ['UPSC'], href: '#learn', cta: 'Open UPSC roadmap',
    who: 'Students preparing for the Civil Services while finishing the degree.',
    does: ['Semester-wise milestones balanced with degree requirements', 'General Studies preparation outside the course catalogue', 'Career fallback kept visible'] },
  { id: 'startup', name: 'Student Startup', icon: '✦', families: ['Startup'], href: '#learn', cta: 'Open startup roadmap',
    who: 'Students building a venture during the degree, from idea to first pilot.',
    does: ['Stage-wise milestones from customer discovery to pilot', 'Institute incubation and Startup India pointers', 'Academic load kept within the weekly-hours cap'] }
];

export const pathwayOf = (family) => PATHWAYS.find((p) => p.families.includes(family || 'Core')) || PATHWAYS[0];

export function renderPathways(container, state, navigate, focus = null) {
  container.innerHTML = '<div class="screen-card"><div class="loading-state">Loading pathways…</div></div>';
  load();

  async function load() {
    try {
      const prog = state.profile && state.profile.programme_id;
      const goals = (await api.listGoals(prog)).goals.filter((g) => !g.legacy);
      const current = state.profile ? pathwayOf(state.profile.goal_family) : null;
      container.innerHTML = `
        ${pageHeader({
          eyebrow: 'Pathways',
          title: 'Where do you want to go after B.Tech?',
          subtitle: 'Pick a pathway to see what the buddy does for it. Switching keeps all your courses and results; only your goal and plan change.'
        })}
        <div class="pathway-grid">${PATHWAYS.map((p) => {
          const pg = goals.filter((g) => p.families.includes(g.family || 'Core'));
          const isCurrent = current && current.id === p.id;
          return `<article class="pathway${isCurrent ? ' current' : ''}${focus === p.id ? ' focus' : ''}" id="pw-card-${p.id}">
            <div class="flex-between"><div class="pathway-title"><span class="pw-ico" aria-hidden="true">${p.icon}</span><h3>${esc(p.name)}</h3></div>
              ${isCurrent ? badge('your pathway', 'info') : ''}</div>
            <p class="small muted">${esc(p.who)}</p>
            <ul class="pw-does">${p.does.map((d) => `<li>${esc(d)}</li>`).join('')}</ul>
            ${p.note ? `<p class="small" style="color:var(--color-warning);">ⓘ ${esc(p.note)}</p>` : ''}
            <div class="pw-goals">${pg.length ? (() => {
              // every goal shown in full (a dropdown cut the longer names off); the current goal, or the first, starts chosen
              const pick = pg.some((g) => state.profile && state.profile.goal_id === g.goal_id) ? state.profile.goal_id : pg[0].goal_id;
              return `<fieldset class="pw-goal-list" id="pg-${p.id}"><legend class="small muted">Goals in this pathway (${pg.length})</legend>
                ${pg.map((g) => `<label class="pw-goal${g.goal_id === pick ? ' on' : ''}"><input type="radio" name="pg-${p.id}" value="${esc(g.goal_id)}"${g.goal_id === pick ? ' checked' : ''}>
                  <span>${esc(g.name)}</span>${state.profile && state.profile.goal_id === g.goal_id ? '<em>current</em>' : ''}</label>`).join('')}</fieldset>`; })()
              : '<span class="small muted">No goal of this pathway is offered for this branch.</span>'}</div>
            <div class="pw-actions">
              ${state.studentId && pg.length ? `<button class="btn btn-outline btn-sm" data-switch="${p.id}" ${isCurrent && pg.some((g) => g.goal_id === state.profile.goal_id) ? 'title="Already your goal"' : ''}>Make this my goal</button>` : ''}
              <a class="btn btn-primary btn-sm" href="${p.href}">${esc(p.cta)} →</a>
            </div>
            <div class="small" data-msg="${p.id}"></div>
          </article>`;
        }).join('')}</div>
        ${state.studentId ? '' : '<div class="alert alert-info" style="margin-top:16px;">Choose a student profile to switch pathway or see personalised content.</div>'}`;

      if (focus) { const el = document.getElementById(`pw-card-${focus}`); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
      // the chosen goal row is filled solid, so the choice reads at a glance
      container.querySelectorAll('.pw-goal-list').forEach((fs) => fs.addEventListener('change', () =>
        fs.querySelectorAll('.pw-goal').forEach((l) => l.classList.toggle('on', l.querySelector('input').checked))));
      // a goal switch rebuilds the plan, so it is confirmed first, in place, saying what stays
      container.querySelectorAll('[data-switch]').forEach((b) => b.addEventListener('click', () => {
        const id = b.dataset.switch;
        const goalId = (container.querySelector(`input[name="pg-${id}"]:checked`) || {}).value;
        const goalName = ((container.querySelector(`input[name="pg-${id}"]:checked`) || {}).parentElement || {}).textContent || 'this goal';
        const msg = container.querySelector(`[data-msg="${id}"]`);
        if (state.profile && goalId === state.profile.goal_id) { msg.innerHTML = '<span class="muted">This is already your goal.</span>'; return; }
        b.disabled = true;
        msg.innerHTML = `<div class="pw-confirm" role="group" aria-label="Confirm goal change">
          <strong>Change your goal to ${esc(goalName.replace(/current$/, '').trim())}?</strong>
          <ul class="small"><li>All your courses and grades stay.</li><li>Skills you have proven stay proven.</li><li>Your plan is rebuilt as a new version.</li></ul>
          <div class="filters"><button type="button" class="btn btn-primary btn-sm" data-yes>Confirm</button><button type="button" class="btn btn-outline btn-sm" data-no>Cancel</button></div></div>`;
        msg.querySelector('[data-no]').addEventListener('click', () => { msg.innerHTML = ''; b.disabled = false; b.focus(); });
        msg.querySelector('[data-yes]').addEventListener('click', async () => {
          msg.innerHTML = '<span class="muted">Switching goal and re-planning…</span>';
          try {
            state.profile = await api.selectStudent(state.studentId, goalId);
            state.refreshPill();
            if (id === 'mba') navigate('#mba'); else load();  // MBA work lives in its own workspace, not in My plan
          } catch (err) { msg.innerHTML = errorBox(err); b.disabled = false; }
        });
        msg.querySelector('[data-yes]').focus();
      }));
    } catch (err) { container.innerHTML = errorBox(err); }
  }
}
