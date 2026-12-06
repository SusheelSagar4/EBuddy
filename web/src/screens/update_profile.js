import { api } from '../api/client.js';
import { esc, needStudent, errorBox, pageHeader, plural, md } from '../ui.js';

const BRANCHES = [
  ['BTECH_EE', 'Electrical Engineering', 'B.Tech EE'],
  ['BTECH_MM', 'Metallurgical & Materials Engineering', 'B.Tech MME']
];
const DEFAULT_GOAL = { BTECH_EE: 'GOAL_EE_CORE_POWER', BTECH_MM: 'GOAL_MM_PROCESS_ENGINEER' };
const STYLES = [
  ['video', 'Video lectures'],
  ['reading', 'Books and notes'],
  ['practice', 'Hands-on practice'],
  ['', 'No preference']
];
const NOT_SURE = '__not_sure__';
const FIELD_LABELS = {
  name: 'name',
  programme_id: 'branch',
  current_semester: 'semester',
  cgpa: 'CGPA',
  completed_courses: 'earlier courses / backlogs',
  backlogs: 'backlogs',
  goal_id: 'career goal',
  weekly_hours_cap: 'weekly study hours',
  credit_cap: 'credit cap',
  interests: 'interests',
  aims: 'aims',
  learning_style: 'learning style'
};

export function renderUpdateProfile(container, state) {
  if (!state.studentId) return needStudent(container);
  container.innerHTML = `
    <div class="screen-card">
      <div id="up-body" class="loading-state">Loading your profile…</div>
    </div>`;

  load();

  async function load(savedRes = null) {
    const body = document.getElementById('up-body');
    if (!body) return;
    try {
      const [ov, goalRes] = await Promise.all([
        api.getOverview(state.studentId),
        api.listGoals()
      ]);

      const allGoals = goalRes.goals || [];
      const origInterests = (ov.interests || []).map((i) => i.topic).join(', ');
      const orig = {
        name: ov.name || '',
        programme_id: ov.programme_id || 'BTECH_EE',
        semester: Number(ov.current_semester || 1),
        cgpa: ov.cgpa != null ? String(ov.cgpa) : '',
        goal_id: ov.goal_id || '',
        interests: origInterests,
        hours: ov.weekly_hours_cap != null ? Math.round(Number(ov.weekly_hours_cap)) : 12,
        credit_cap: ov.credit_cap != null ? String(Math.round(Number(ov.credit_cap))) : '',
        learning_style: ov.learning_style || '',
        completed_courses: [...(ov.completed_courses || [])],
        backlog_courses: [...(ov.backlog_courses || [])],
        backlogs: Number(ov.backlogs || 0)
      };

      const f = {
        name: orig.name,
        programme_id: orig.programme_id,
        semester: orig.semester,
        cgpa: orig.cgpa,
        notPassed: new Set(),
        goal_id: orig.goal_id,
        interests: orig.interests,
        hours: orig.hours,
        credit_cap: orig.credit_cap,
        learning_style: orig.learning_style
      };

      let earlier = null;
      let recordTouched = false;
      let hoursTouched = false;
      let busy = false;
      let incompatibleGoalNotice = false;

      if ((f.programme_id === 'BTECH_EE' && f.goal_id.startsWith('GOAL_MM_'))
        || (f.programme_id !== 'BTECH_EE' && f.goal_id.startsWith('GOAL_EE_'))) {
        f.goal_id = '';
        incompatibleGoalNotice = true;
      }

      if (f.semester > 1) {
        try {
          const data = await api.earlierCourses(f.programme_id, f.semester);
          earlier = { key: `${f.programme_id}:${f.semester}`, ...data };
          initNotPassed(earlier);
        } catch (e) {
          earlier = { key: `${f.programme_id}:${f.semester}`, semesters: [], error: e };
        }
      }

      function initNotPassed(ear) {
        f.notPassed.clear();
        if (!ear || !ear.semesters) return;
        const earlierIds = ear.semesters.flatMap((s) => s.courses.map((c) => c.course_id));
        if (orig.backlog_courses.length) {
          orig.backlog_courses.forEach((cid) => f.notPassed.add(cid));
        } else if (orig.backlogs > 0 && orig.completed_courses.length) {
          const doneSet = new Set(orig.completed_courses);
          earlierIds.forEach((cid) => { if (!doneSet.has(cid)) f.notPassed.add(cid); });
        }
      }

      body.className = '';
      body.innerHTML = `
        ${pageHeader({
          eyebrow: 'Profile',
          title: 'Update profile',
          subtitle: 'Change anything you entered when you created your profile—such as your weekly study hours, goal, CGPA, or passed courses. Saving updates your plan automatically.',
          actions: '<a class="btn btn-outline" href="#plan">My plan →</a>'
        })}
        <div id="up-flash"></div>
        <form id="up-form" novalidate>
          <div class="grid-2" style="align-items:start;">
            <div class="card" id="up-about-card"></div>
            <div class="card" id="up-time-card"></div>
          </div>
          <div class="card" id="up-goal-card" style="margin-top:16px;"></div>
          <div class="card" id="up-record-card" style="margin-top:16px;"></div>
          <div id="up-error" role="alert" style="margin-top:12px;"></div>
          <div class="signup-actions" style="margin-top:20px;">
            <button type="button" class="btn btn-outline" id="up-reset">Reset changes</button>
            <button type="submit" class="btn btn-primary" id="up-save">Save changes &amp; update plan</button>
          </div>
        </form>`;

      if (savedRes) showFlash(savedRes);
      else if (incompatibleGoalNotice) {
        const box = document.getElementById('up-flash');
        if (box) box.innerHTML = `<div class="alert alert-warning small">Your current goal belongs to another branch. Please pick a goal for your branch below before saving.</div>`;
      }
      drawAbout();
      drawTime();
      drawGoal();
      drawRecord();

      const form = document.getElementById('up-form');
      const errBox = document.getElementById('up-error');
      const saveBtn = document.getElementById('up-save');
      const resetBtn = document.getElementById('up-reset');

      function showError(msg) {
        errBox.innerHTML = msg ? `<div class="alert alert-error small">${esc(msg)}</div>` : '';
      }

      function showFlash(res) {
        const box = document.getElementById('up-flash');
        if (!box) return;
        const fields = res.changed_fields || [];
        if (!fields.length) {
          box.innerHTML = `<div class="alert alert-info"><strong>No changes were made.</strong> Your profile and plan (v${esc(res.plan_version)}) are already up to date.</div>`;
          return;
        }
        const names = fields.map((k) => FIELD_LABELS[k] || k).join(', ');
        const planChanged = fields.some((k) => k !== 'name' && k !== 'learning_style');
        box.innerHTML = `
          <div class="alert alert-success">
            <strong>Profile updated.</strong> Changed: ${esc(names)}.
            ${planChanged && res.plan_version ? ` Your plan is now <strong>v${esc(res.plan_version)}</strong>.` : ''}
            ${planChanged && res.what_changed_and_why ? `<div class="small" style="margin-top:8px;">${md(res.what_changed_and_why)}</div>` : ''}
            <div class="filters" style="margin-top:10px;margin-bottom:0;">
              <a class="btn btn-primary btn-sm" href="#plan">View updated plan →</a>
              <a class="btn btn-outline btn-sm" href="#home">Back to Home</a>
            </div>
          </div>`;
      }

      form.addEventListener('input', () => { if (!busy) showError(''); });
      form.addEventListener('change', () => { if (!busy) showError(''); });

      resetBtn.addEventListener('click', () => {
        if (busy) return;
        load();
      });

      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (busy) return;
        const problem = validate();
        if (problem) { showError(problem); return; }

        busy = true;
        saveBtn.disabled = true;
        resetBtn.disabled = true;
        saveBtn.textContent = 'Saving & updating plan…';
        showError('');

        try {
          const payload = buildPayload();
          const res = await api.updateStudent(state.studentId, payload);
          state.profile = res.overview;
          state.refreshPill();
          document.dispatchEvent(new CustomEvent('ebuddy:profile-updated', { detail: { studentId: state.studentId } }));
          await load(res);
          window.scrollTo({ top: 0, behavior: 'instant' });
        } catch (err) {
          showError(err.message || String(err));
          busy = false;
          saveBtn.disabled = false;
          resetBtn.disabled = false;
          saveBtn.textContent = 'Save changes & update plan';
        }
      });

      function drawAbout() {
        const card = document.getElementById('up-about-card');
        card.innerHTML = `
          <div class="eyebrow">Profile</div>
          <h3 style="margin:4px 0 12px;">About you</h3>
          <label class="su-field">Your name
            <input id="up-name" autocomplete="name" maxlength="120" placeholder="e.g. Riya Sharma" value="${esc(f.name)}" />
          </label>
          <fieldset class="su-field"><legend>Branch</legend><div class="choice-row">
            ${BRANCHES.map(([v, label, short]) => `<button type="button" class="choice${f.programme_id === v ? ' on' : ''}" data-prog="${v}" aria-pressed="${f.programme_id === v}" aria-label="${esc(`${short}, ${label}`)}">
              <strong>${esc(short)}</strong><span>${esc(label)}</span></button>`).join('')}</div></fieldset>
          <fieldset class="su-field" style="margin-bottom:0;"><legend>Semester you are in now</legend><div class="choice-row compact">
            ${[1, 2, 3, 4, 5, 6, 7, 8].map((s) => `<button type="button" class="choice sem${f.semester === s ? ' on' : ''}" data-sem="${s}" aria-pressed="${f.semester === s}">${s}</button>`).join('')}</div></fieldset>`;

        card.querySelector('#up-name').addEventListener('input', (e) => { f.name = e.target.value; });
        card.querySelectorAll('[data-prog]').forEach((b) => b.addEventListener('click', async () => {
          const nextProg = b.dataset.prog;
          if (f.programme_id === nextProg) return;
          f.programme_id = nextProg;
          recordTouched = true;
          f.notPassed.clear();
          if ((nextProg === 'BTECH_EE' && f.goal_id.startsWith('GOAL_MM_')) || (nextProg !== 'BTECH_EE' && f.goal_id.startsWith('GOAL_EE_'))) {
            f.goal_id = '';
          }
          drawAbout();
          drawGoal();
          await refreshEarlier();
        }));
        card.querySelectorAll('[data-sem]').forEach((b) => b.addEventListener('click', async () => {
          const s = parseInt(b.dataset.sem, 10);
          if (f.semester === s) return;
          f.semester = s;
          recordTouched = true;
          drawAbout();
          await refreshEarlier();
        }));
      }

      function drawTime() {
        const card = document.getElementById('up-time-card');
        const minH = Math.min(2, f.hours);
        const maxH = Math.max(60, f.hours);
        const baseCaps = [16, 18, 20, 22, 24, 26];
        const curCapNum = f.credit_cap ? Number(f.credit_cap) : null;
        if (curCapNum && !baseCaps.includes(curCapNum)) baseCaps.push(curCapNum);
        baseCaps.sort((a, b) => a - b);

        card.innerHTML = `
          <div class="eyebrow">Schedule</div>
          <h3 style="margin:4px 0 12px;">Your time &amp; study style</h3>
          <label class="su-field">Hours a week you can study outside class: <strong id="up-hours-v">${f.hours} h</strong>
            <input id="up-hours" type="range" min="${minH}" max="${maxH}" step="1" value="${f.hours}" aria-describedby="up-hours-help" />
          </label>
          <p class="su-help" id="up-hours-help">The plan fits your courses and goal steps into this weekly cap.</p>
          <label class="su-field narrow">Most credits you want this semester <span class="muted">(optional)</span>
            <select id="up-cap">
              <option value="">No personal limit</option>
              ${baseCaps.map((c) => `<option value="${c}" ${String(f.credit_cap) === String(c) ? 'selected' : ''}>${c} credits</option>`).join('')}
            </select>
          </label>
          <fieldset class="su-field" style="margin-bottom:0;"><legend>How do you like to learn?</legend><div class="choice-row">
            ${STYLES.map(([v, label]) => `<button type="button" class="choice${f.learning_style === v ? ' on' : ''}" data-style="${v}" aria-pressed="${f.learning_style === v}">${esc(label)}</button>`).join('')}</div></fieldset>`;

        const range = card.querySelector('#up-hours');
        range.addEventListener('input', () => {
          hoursTouched = true;
          f.hours = parseInt(range.value, 10);
          card.querySelector('#up-hours-v').textContent = `${f.hours} h`;
        });
        card.querySelector('#up-cap').addEventListener('change', (e) => { f.credit_cap = e.target.value; });
        card.querySelectorAll('[data-style]').forEach((b) => b.addEventListener('click', () => {
          f.learning_style = b.dataset.style;
          drawTime();
        }));
      }

      function drawGoal() {
        const card = document.getElementById('up-goal-card');
        const list = allGoals.filter((g) => !(f.programme_id === 'BTECH_EE' && g.goal_id.startsWith('GOAL_MM_'))
          && !(f.programme_id !== 'BTECH_EE' && g.goal_id.startsWith('GOAL_EE_'))
          && (!g.legacy || g.goal_id === f.goal_id));
        const families = [...new Set(list.map((g) => g.family))];
        card.innerHTML = `
          <div class="eyebrow">Direction</div>
          <h3 style="margin:4px 0 6px;">Your goal</h3>
          <p class="su-help">Where do you want to be after your B.Tech? Switching keeps all your completed courses and test evidence.</p>
          <div class="up-families">
          ${families.map((fam) => {
            const famGoals = list.filter((g) => g.family === fam);
            return `<div class="su-family${famGoals.length > 1 ? ' is-multi' : ''}"><div class="su-family-name">${esc(fam)}</div><div class="goal-grid">
            ${famGoals.map((g) => `<button type="button" class="choice goal${f.goal_id === g.goal_id ? ' on' : ''}" data-goal="${esc(g.goal_id)}" aria-pressed="${f.goal_id === g.goal_id}">
              <strong>${esc(g.name)}</strong><span>${esc(shorten(g.description, 110))}</span></button>`).join('')}</div></div>`;
          }).join('')}
          </div>
          <button type="button" class="choice goal not-sure${f.goal_id === NOT_SURE ? ' on' : ''}" data-goal="${NOT_SURE}" aria-pressed="${f.goal_id === NOT_SURE}">
            <strong>I'm not sure yet</strong><span>Start with your branch's core plan. The buddy can help you choose later.</span></button>
          <label class="su-field" style="margin-bottom:0;">Anything you are especially interested in? <span class="muted">(optional)</span>
            <input id="up-interests" maxlength="200" placeholder="e.g. electric vehicles, machine learning" value="${esc(f.interests)}" /></label>`;

        card.querySelectorAll('[data-goal]').forEach((b) => b.addEventListener('click', () => {
          f.goal_id = b.dataset.goal;
          card.querySelectorAll('[data-goal]').forEach((x) => {
            const on = x.dataset.goal === f.goal_id;
            x.classList.toggle('on', on);
            x.setAttribute('aria-pressed', String(on));
          });
          showError('');
        }));
        card.querySelector('#up-interests').addEventListener('input', (e) => { f.interests = e.target.value; });
      }

      async function refreshEarlier() {
        const card = document.getElementById('up-record-card');
        if (f.semester <= 1) {
          earlier = null;
          f.notPassed.clear();
          drawRecord();
          return;
        }
        const key = `${f.programme_id}:${f.semester}`;
        if (!earlier || earlier.key !== key) {
          card.innerHTML = `<div class="eyebrow">Academics</div><h3 style="margin:4px 0 12px;">Your record</h3><div class="loading-state">Loading earlier courses…</div>`;
          try {
            const data = await api.earlierCourses(f.programme_id, f.semester);
            earlier = { key, ...data };
            const validIds = new Set(data.semesters.flatMap((s) => s.courses.map((c) => c.course_id)));
            [...f.notPassed].forEach((cid) => { if (!validIds.has(cid)) f.notPassed.delete(cid); });
          } catch (e) {
            earlier = { key, semesters: [], error: e };
          }
        }
        drawRecord();
      }

      function drawRecord() {
        const card = document.getElementById('up-record-card');
        if (f.semester === 1) {
          card.innerHTML = `
            <div class="eyebrow">Academics</div>
            <h3 style="margin:4px 0 8px;">Your record</h3>
            <label class="su-field narrow">CGPA so far <span class="muted">(optional)</span>
              <input id="up-cgpa" type="number" inputmode="decimal" step="0.01" min="0" max="10" placeholder="e.g. 8.10" value="${esc(f.cgpa)}" /></label>
            <p class="su-help" style="margin-bottom:0;">You are in your first semester, so there are no earlier compulsory courses to mark.</p>`;
          card.querySelector('#up-cgpa').addEventListener('input', (e) => { f.cgpa = e.target.value; });
          return;
        }
        if (earlier && earlier.error) {
          card.innerHTML = `<div class="eyebrow">Academics</div><h3 style="margin:4px 0 8px;">Your record</h3>${errorBox(earlier.error)}`;
          return;
        }
        const all = (earlier && earlier.semesters ? earlier.semesters : []).flatMap((s) => s.courses);
        const countBadge = () => f.notPassed.size
          ? `<span class="badge badge-warning">${plural(f.notPassed.size, 'course')} not passed yet</span>`
          : `<span class="badge badge-success">All ${all.length} passed</span>`;

        card.innerHTML = `
          <div class="eyebrow">Academics</div>
          <h3 style="margin:4px 0 12px;">Your record</h3>
          <label class="su-field narrow">CGPA so far <span class="muted">(optional)</span>
            <input id="up-cgpa" type="number" inputmode="decimal" step="0.01" min="0" max="10" placeholder="e.g. 8.10" value="${esc(f.cgpa)}" /></label>
          <details class="more-dd" ${f.notPassed.size ? 'open' : ''}>
            <summary>Earlier compulsory courses <span id="up-count" style="margin-left:8px;">${countBadge()}</span></summary>
            <div class="more-body">
              <p class="su-help">Untick any course you have not passed yet; it will be planned as a backlog course to clear.</p>
              ${(earlier && earlier.semesters ? earlier.semesters : []).map((s) => `<fieldset class="su-sem"><legend>Semester ${s.semester}${s.common_first_year_assumed ? ' <span class="muted small">(common first year)</span>' : ''}</legend>
                ${s.common_first_year_assumed ? '<p class="su-help small">Our course list for your branch starts at Semester 3, so this is the Institute&rsquo;s common first year. Untick anything you did not take or have not passed.</p>' : ''}
                ${s.courses.map((c) => `<label class="su-course"><input type="checkbox" data-cid="${esc(c.course_id)}" aria-label="${esc(c.display_code)} ${esc(c.title)}: passed" ${f.notPassed.has(c.course_id) ? '' : 'checked'} />
                  <span class="code">${esc(c.display_code)}</span><span class="t">${esc(c.title)}</span>${c.credits ? `<span class="muted small">${c.credits} cr</span>` : ''}</label>`).join('')}
              </fieldset>`).join('')}
            </div>
          </details>`;

        card.querySelector('#up-cgpa').addEventListener('input', (e) => { f.cgpa = e.target.value; });
        card.querySelectorAll('[data-cid]').forEach((cb) => cb.addEventListener('change', () => {
          recordTouched = true;
          if (cb.checked) f.notPassed.delete(cb.dataset.cid);
          else f.notPassed.add(cb.dataset.cid);
          const cnt = document.getElementById('up-count');
          if (cnt) cnt.innerHTML = countBadge();
        }));
      }

      function validate() {
        if (f.name.trim().length < 2) return 'Please enter your name (at least 2 characters).';
        if (f.name.trim().length > 120) return 'Name must be at most 120 characters.';
        if (!f.programme_id) return 'Please choose your branch.';
        if (!f.semester) return 'Please choose your current semester.';
        if (f.cgpa !== '') {
          const c = Number(f.cgpa);
          if (Number.isNaN(c) || c < 0 || c > 10) return 'CGPA must be a number between 0 and 10.';
        }
        if (!f.goal_id) return 'Please pick a goal, or choose "I\'m not sure yet".';
        return '';
      }

      function buildPayload() {
        const interestsList = f.interests.split(',').map((x) => x.trim()).filter(Boolean);
        const origIntList = orig.interests.split(',').map((x) => x.trim()).filter(Boolean);
        const interestsChanged = JSON.stringify(interestsList) !== JSON.stringify(origIntList);
        const goalId = f.goal_id === NOT_SURE ? DEFAULT_GOAL[f.programme_id] : f.goal_id;

        const payload = {
          name: f.name.trim(),
          programme_id: f.programme_id,
          current_semester: f.semester,
          goal_id: goalId,
          learning_style: f.learning_style
        };

        if (ov.weekly_hours_cap != null || hoursTouched) payload.weekly_hours_cap = f.hours;

        if (f.cgpa === '') payload.clear_cgpa = true;
        else payload.cgpa = Number(f.cgpa);

        if (f.credit_cap) payload.credit_cap = Number(f.credit_cap);
        else payload.clear_credit_cap = true;

        if (interestsChanged) {
          payload.interests = interestsList;
          if (interestsList.length) payload.aims = `Interested in ${interestsList.join(', ')}`;
          else payload.clear_aims = true;
        }

        if (recordTouched) {
          if (f.semester <= 1) {
            payload.completed_course_ids = [];
            payload.not_passed_course_ids = [];
            payload.backlogs = 0;
          } else if (earlier && earlier.semesters) {
            const earlierIds = earlier.semesters.flatMap((s) => s.courses.map((c) => c.course_id));
            const earlierSet = new Set(earlierIds);
            const passedEarlier = earlierIds.filter((cid) => !f.notPassed.has(cid));
            const extra = f.programme_id === orig.programme_id
              ? orig.completed_courses.filter((cid) => !earlierSet.has(cid))
              : [];
            payload.completed_course_ids = [...new Set([...passedEarlier, ...extra])];
            payload.not_passed_course_ids = [...f.notPassed];
            payload.backlogs = f.notPassed.size;
          }
        }

        return payload;
      }
    } catch (err) {
      body.className = '';
      body.innerHTML = errorBox(err);
    }
  }
}

function shorten(text, n) {
  const t = String(text || '').trim();
  return t.length > n ? t.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : t;
}
