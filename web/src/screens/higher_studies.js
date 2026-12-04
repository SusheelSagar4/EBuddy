import { api } from '../api/client.js';

function esc(str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function safeHref(url) {
  if (!url) return '';
  const u = String(url).trim();
  if (/^https?:\/\//i.test(u)) return esc(u);
  return '';
}

export function renderHigherStudies(container, state, navigate) {
  const studentId = state.studentId || 'STU_EE_2026_01';

  container.innerHTML = `
    <div class="screen-card">
      <div class="screen-header flex-between" style="flex-wrap: wrap; gap: 12px;">
        <div>
          <h2>Higher Studies &amp; Faculty Research Explorer</h2>
          <p class="subtitle">Explore verified faculty profiles, sponsored research projects, consultancy engagements, published research papers, and fellowship pathways.</p>
        </div>
        <div id="hs-student-badge" style="display: flex; align-items: center; gap: 8px;"></div>
      </div>

      <div class="hs-notice" role="note">
        <strong>Verified Grounding &amp; Data Ethics:</strong> All professor profiles, funding agencies, grant figures, project scopes, and paper records come strictly from stored institutional seed tables. Non-open-access papers show abstract/metadata only, and EBuddy never contacts faculty on your behalf.
      </div>

      <div id="hs-kpi-grid" class="hs-kpi-grid">
        <div class="hs-kpi-card"><div class="hs-kpi-label">Department Faculty</div><div class="hs-kpi-val">—</div></div>
        <div class="hs-kpi-card"><div class="hs-kpi-label">Research Projects</div><div class="hs-kpi-val">—</div></div>
        <div class="hs-kpi-card"><div class="hs-kpi-label">Research Papers</div><div class="hs-kpi-val">—</div></div>
        <div class="hs-kpi-card"><div class="hs-kpi-label">Open-Access Snippets</div><div class="hs-kpi-val">—</div></div>
      </div>

      <div class="hs-tabs" role="tablist" aria-label="Higher Studies Sections">
        <button class="hs-tab-btn active" role="tab" aria-selected="true" data-hs-tab="professors">👨‍🏫 Professors &amp; Labs</button>
        <button class="hs-tab-btn" role="tab" aria-selected="false" data-hs-tab="projects">🔬 Research Projects</button>
        <button class="hs-tab-btn" role="tab" aria-selected="false" data-hs-tab="papers">📄 Research Papers &amp; Reader</button>
        <button class="hs-tab-btn" role="tab" aria-selected="false" data-hs-tab="pathways">🎓 Pathways, Readiness &amp; Fellowships</button>
      </div>

      <!-- Tab 1: Professors & Labs -->
      <section id="hs-panel-professors" class="hs-tab-panel active">
        <div class="hs-filter-bar">
          <div class="hs-filter-grid">
            <div>
              <label for="prof-search" class="hs-filter-label">Search Professor, Lab, Topic or Keyword</label>
              <input id="prof-search" type="text" class="hs-filter-input" placeholder="e.g., Samantaray, Smart Grid, Hydrogen, Alloy...">
            </div>
            <div>
              <label for="prof-dept" class="hs-filter-label">Department</label>
              <select id="prof-dept" class="hs-filter-input">
                <option value="ALL">All Departments (EE &amp; MM)</option>
                <option value="EE">Electrical Engineering (EE)</option>
                <option value="MM">Metallurgical &amp; Materials (MM)</option>
              </select>
            </div>
            <div>
              <label for="prof-area" class="hs-filter-label">Research Area</label>
              <select id="prof-area" class="hs-filter-input">
                <option value="">All Research Areas</option>
              </select>
            </div>
            <div>
              <label for="prof-ug" class="hs-filter-label">UG Mentorship</label>
              <select id="prof-ug" class="hs-filter-input">
                <option value="">Any Availability</option>
                <option value="yes">Accepts UG Students (Yes)</option>
                <option value="unknown">Status Unknown</option>
                <option value="no">Not Currently Taking UG</option>
              </select>
            </div>
          </div>
          <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 12px; flex-wrap: wrap; gap: 10px;">
            <label style="display: inline-flex; align-items: center; gap: 8px; cursor: pointer; font-size: 0.88rem; font-weight: 600; color: #1e3a8a;">
              <input type="checkbox" id="prof-rank-toggle" checked style="width: 16px; height: 16px;">
              Rank by My Diagnostic Skill Fit &amp; Research Alignment
            </label>
            <span id="prof-count-label" class="hs-count-label">Loading professors...</span>
          </div>
        </div>

        <div id="professor-detail-panel" style="display: none; margin-bottom: 20px;"></div>
        <div id="professors-list" class="hs-grid-2">
          <div class="loading-state">Loading verified faculty directory...</div>
        </div>
      </section>

      <!-- Tab 2: Research Projects Explorer -->
      <section id="hs-panel-projects" class="hs-tab-panel" style="display: none;">
        <div class="hs-filter-bar">
          <div class="hs-filter-grid">
            <div>
              <label for="proj-search" class="hs-filter-label">Search Project Title, Funding Agency or Keyword</label>
              <input id="proj-search" type="text" class="hs-filter-input" placeholder="e.g., Substation, DST, Steel, Biomass, VLSI...">
            </div>
            <div>
              <label for="proj-dept" class="hs-filter-label">Department</label>
              <select id="proj-dept" class="hs-filter-input">
                <option value="ALL">All Departments (EE &amp; MM)</option>
                <option value="EE">Electrical Engineering (EE)</option>
                <option value="MM">Metallurgical &amp; Materials (MM)</option>
              </select>
            </div>
            <div>
              <label for="proj-area" class="hs-filter-label">Project Area</label>
              <select id="proj-area" class="hs-filter-input">
                <option value="">All Project Areas</option>
              </select>
            </div>
            <div>
              <label for="proj-detail-filter" class="hs-filter-label">Record Detail / Funding</label>
              <select id="proj-detail-filter" class="hs-filter-input">
                <option value="all">All Projects</option>
                <option value="funded">Disclosed Grant Only</option>
                <option value="full">Full Scope Available</option>
                <option value="title_only">Title-Only Archive Records</option>
              </select>
            </div>
          </div>
          <div style="margin-top: 10px; display: flex; justify-content: flex-end;">
            <span id="proj-count-label" class="hs-count-label">Loading projects...</span>
          </div>
        </div>
        <div id="projects-list" style="display: flex; flex-direction: column; gap: 14px;">
          <div class="loading-state">Loading sponsored research projects...</div>
        </div>
      </section>

      <!-- Tab 3: Research Papers & Guided Reader -->
      <section id="hs-panel-papers" class="hs-tab-panel" style="display: none;">
        <div class="hs-filter-bar">
          <div class="hs-filter-grid">
            <div>
              <label for="paper-search" class="hs-filter-label">Search Paper Title, Author, Venue or Skill</label>
              <input id="paper-search" type="text" class="hs-filter-input" placeholder="e.g., Microgrid, Corrosion, IEEE, Sintering...">
            </div>
            <div>
              <label for="paper-dept" class="hs-filter-label">Department</label>
              <select id="paper-dept" class="hs-filter-input">
                <option value="ALL">All Departments (EE &amp; MM)</option>
                <option value="EE">Electrical Engineering (EE)</option>
                <option value="MM">Metallurgical &amp; Materials (MM)</option>
              </select>
            </div>
            <div>
              <label for="paper-access" class="hs-filter-label">Access &amp; Source Type</label>
              <select id="paper-access" class="hs-filter-input">
                <option value="all">All Papers &amp; Selected Publications</option>
                <option value="oa">Open Access Indexed Papers Only</option>
                <option value="indexed">Indexed Library Papers Only (120)</option>
              </select>
            </div>
          </div>
          <div style="margin-top: 10px; display: flex; justify-content: flex-end;">
            <span id="paper-count-label" class="hs-count-label">Loading papers...</span>
          </div>
        </div>
        <div id="paper-reader-panel" style="display: none; margin-bottom: 20px;"></div>
        <div id="papers-list" style="display: flex; flex-direction: column; gap: 14px;">
          <div class="loading-state">Loading verified research papers...</div>
        </div>
      </section>

      <!-- Tab 4: Pathways, Readiness Gate & Fellowships -->
      <section id="hs-panel-pathways" class="hs-tab-panel" style="display: none;">
        <div id="pathways-content">
          <div class="loading-state">Loading higher studies pathways and readiness gate...</div>
        </div>
      </section>
    </div>
  `;

  let overviewData = null;

  function switchTab(tabName) {
    container.querySelectorAll('.hs-tab-btn').forEach(btn => {
      const isAct = btn.getAttribute('data-hs-tab') === tabName;
      btn.classList.toggle('active', isAct);
      btn.setAttribute('aria-selected', isAct ? 'true' : 'false');
    });
    container.querySelectorAll('.hs-tab-panel').forEach(panel => {
      const isAct = panel.id === `hs-panel-${tabName}`;
      panel.classList.toggle('active', isAct);
      panel.style.display = isAct ? 'block' : 'none';
    });
  }

  container.querySelectorAll('.hs-tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      switchTab(btn.getAttribute('data-hs-tab'));
    });
  });

  function renderProjectCard(p, showPiLinks = true) {
    const grantBadge = p.grant_lakhs !== null && p.grant_lakhs !== undefined
      ? `<span class="badge badge-success">₹${esc(p.grant_lakhs)} Lakhs${p.amount_suspect ? ' (verify amount)' : ''}</span>`
      : `<span class="badge badge-neutral">Grant undisclosed</span>`;
    const period = p.start_year || p.end_year
      ? `${p.start_year || '?'} – ${p.end_year || 'Ongoing'}`
      : 'Duration undisclosed';
    const confLabel = p.source_confidence === 'official_primary' ? 'Official Institute List' : 'Compiled Register';
    const membersHtml = showPiLinks && p.faculty_members && p.faculty_members.length
      ? `<div class="hs-chip-row" style="margin-top: 8px;">
           <span style="font-size: 0.8rem; color: #64748b; font-weight: 600;">Investigators:</span>
           ${p.faculty_members.map(m => `
             <button type="button" class="hs-chip-btn ${m.is_person ? 'hs-prof-jump' : ''}" data-fid="${esc(m.faculty_id)}" ${m.is_person ? '' : 'disabled'}>
               ${esc(m.name)} (${esc(m.role)})
             </button>
           `).join('')}
         </div>`
      : (p.role ? `<span class="badge badge-info">Role: ${esc(p.role)}</span>` : '');
    const kws = (p.keywords || []).slice(0, 8)
      .map(kw => `<span class="badge badge-neutral" style="text-transform:none;">#${esc(kw)}</span>`).join('');

    return `
      <div class="hs-subcard">
        <div class="hs-subcard-top">
          <div style="flex: 1;">
            <div style="font-size: 0.78rem; font-weight: 700; color: #64748b; margin-bottom: 3px;">
              ${esc(p.project_id)} • ${esc(p.area_name)} • ${esc(period)}
            </div>
            <h4 style="margin: 0; font-size: 1rem; color: #0f172a; line-height: 1.35;">${esc(p.title)}</h4>
          </div>
          <div style="display: flex; flex-wrap: wrap; gap: 6px; justify-content: flex-end;">
            ${grantBadge}
            <span class="badge badge-info">${esc(confLabel)}</span>
            ${p.detail_level === 'full' ? '<span class="badge badge-success">Full Scope</span>' : ''}
          </div>
        </div>
        <div style="font-size: 0.85rem; color: #475569; margin-top: 6px;">
          <strong>Funding Agency:</strong> ${esc(p.funding_agency || 'Not disclosed')}
        </div>
        ${p.scope_text
          ? `<p style="font-size: 0.88rem; color: #334155; margin: 8px 0 0; line-height: 1.55;">${esc(p.scope_text)}</p>`
          : `<p style="font-size: 0.82rem; color: #64748b; font-style: italic; margin: 6px 0 0;">Title-only archive record from institutional project register.</p>`}
        ${membersHtml}
        ${kws ? `<div class="hs-chip-row" style="margin-top: 8px;">${kws}</div>` : ''}
      </div>
    `;
  }

  function renderIndexedPaperCard(pa) {
    const oaBadge = pa.open_access
      ? `<span class="badge badge-success">Open Access (${esc(pa.licence || 'Public')})</span>`
      : `<span class="badge badge-neutral">Abstract &amp; Metadata Only</span>`;
    const doiHref = safeHref(pa.doi_url || pa.doi_or_url);
    const skillChips = (pa.skills || [])
      .map(s => `<span class="badge badge-info">${esc(s.skill_name)} (Req: ${esc(s.required_level)}%)</span>`).join('');

    return `
      <div class="hs-subcard">
        <div class="hs-subcard-top">
          <div style="flex: 1;">
            <div style="font-size: 0.78rem; font-weight: 700; color: #64748b; margin-bottom: 3px;">
              ${esc(pa.paper_id)} • ${esc(pa.department)} • ${esc(pa.year)} • ${esc(pa.venue)}
            </div>
            <h4 style="margin: 0; font-size: 1rem; color: #0f172a; line-height: 1.35;">${esc(pa.title)}</h4>
            <div style="font-size: 0.84rem; color: #475569; margin-top: 4px;">
              <strong>Authors:</strong> ${esc(pa.authors)}
            </div>
          </div>
          <div>${oaBadge}</div>
        </div>
        ${pa.abstract ? `<p style="font-size: 0.86rem; color: #334155; margin: 8px 0; line-height: 1.55;">${esc(pa.abstract)}</p>` : ''}
        ${skillChips ? `<div class="hs-chip-row" style="margin-bottom: 8px;">${skillChips}</div>` : ''}
        <div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 6px;">
          <button type="button" class="btn btn-primary btn-sm hs-open-reader" data-pid="${esc(pa.paper_id)}">
            📖 Open Guided Reader &amp; Quiz
          </button>
          ${doiHref ? `<a href="${doiHref}" target="_blank" rel="noopener noreferrer" class="btn btn-outline btn-sm">Publisher DOI ↗</a>` : ''}
        </div>
      </div>
    `;
  }

  function renderSelectedPublicationCard(pb) {
    const doiHref = safeHref(pb.doi ? (pb.doi.startsWith('http') ? pb.doi : `https://doi.org/${pb.doi}`) : '');
    const citeBadge = pb.approx_citations !== null && pb.approx_citations !== undefined
      ? `<span class="badge badge-info">~${esc(pb.approx_citations)} citations${pb.citations_as_of ? ` (as of ${esc(pb.citations_as_of)})` : ''}</span>`
      : '';
    return `
      <div class="hs-subcard">
        <div class="hs-subcard-top">
          <div style="flex: 1;">
            <div style="font-size: 0.78rem; font-weight: 700; color: #64748b;">
              ${esc(pb.publication_id)} • ${esc(pb.faculty_name)} • ${esc(pb.year || 'N/A')}
            </div>
            <h4 style="margin: 3px 0 0; font-size: 0.96rem; color: #0f172a;">${esc(pb.title)}</h4>
            <div style="font-size: 0.84rem; color: #475569; margin-top: 3px;">
              <em>${esc(pb.journal_or_venue)}</em>
            </div>
          </div>
          <div style="display: flex; flex-wrap: wrap; gap: 6px;">
            ${citeBadge}
            ${doiHref ? `<a href="${doiHref}" target="_blank" rel="noopener noreferrer" class="btn btn-outline btn-sm">DOI ↗</a>` : ''}
          </div>
        </div>
      </div>
    `;
  }

  async function openPaperReader(paperId, targetPanelId = 'paper-reader-panel', switchToPapersTab = false) {
    if (switchToPapersTab) switchTab('papers');
    const readerPanel = document.getElementById(targetPanelId);
    if (!readerPanel) return;
    readerPanel.style.display = 'block';
    readerPanel.innerHTML = `<div class="hs-detail-panel"><div class="loading-state">Loading Guided Paper Reader for ${esc(paperId)}...</div></div>`;
    readerPanel.scrollIntoView({ behavior: 'smooth', block: 'start' });

    try {
      const data = await api.getHigherStudiesPaperDetail(paperId);
      const doiHref = safeHref(data.doi_url);

      readerPanel.innerHTML = `
        <div class="hs-detail-panel">
          <div class="hs-subcard-top" style="margin-bottom: 12px;">
            <div>
              <div style="font-size: 0.78rem; font-weight: 700; color: #1e3a8a; text-transform: uppercase;">
                Guided Paper Reader • ${esc(data.paper_id)} (${esc(data.department)})
              </div>
              <h3 style="margin: 4px 0;">${esc(data.title)}</h3>
              <div style="font-size: 0.86rem; color: #475569;">
                <strong>Authors:</strong> ${esc(data.authors)} • <strong>Venue:</strong> ${esc(data.venue)} (${esc(data.year)})
              </div>
            </div>
            <div style="display: flex; gap: 8px; flex-wrap: wrap;">
              ${doiHref ? `<a href="${doiHref}" target="_blank" rel="noopener noreferrer" class="btn btn-outline btn-sm">Open Publisher Link ↗</a>` : ''}
              <button type="button" class="btn btn-outline btn-sm" id="hs-close-reader">✕ Close Reader</button>
            </div>
          </div>

          <div class="hs-chip-row" style="margin-bottom: 14px;">
            ${data.open_access
              ? `<span class="badge badge-success">✓ Open Access Excerpts Available (${esc(data.licence || 'Public')})</span>`
              : `<span class="badge badge-warning">Copyright Compliance: Abstract &amp; Metadata Only (Non-OA)</span>`}
            ${(data.required_skills || []).map(s => `<span class="badge badge-info">${esc(s.skill_name)} (Req ${esc(s.required_level)}%)</span>`).join('')}
          </div>

          <h4 style="margin: 14px 0 8px;">Annotated Reading Excerpts</h4>
          ${(data.annotated_sections || []).map(sec => `
            <div class="hs-subcard" style="margin-bottom: 8px;">
              <div style="font-size: 0.78rem; font-weight: 700; color: #1e3a8a; margin-bottom: 4px;">
                ${esc(sec.citation || `Page ${sec.page || 1}`)}
              </div>
              <p style="margin: 0; font-size: 0.9rem; line-height: 1.6; color: #1e293b;">${esc(sec.text_snippet)}</p>
              ${sec.notice ? `<div style="margin-top: 6px; font-size: 0.8rem; color: #b45309; font-style: italic;">ℹ ${esc(sec.notice)}</div>` : ''}
            </div>
          `).join('')}

          <h4 style="margin: 14px 0 8px;">Technical Glossary</h4>
          <div class="hs-grid-2">
            ${(data.glossary || []).map(g => `
              <div class="hs-subcard">
                <strong style="color: #0f172a;">${esc(g.term)}</strong>
                <p style="margin: 4px 0 0; font-size: 0.84rem; color: #475569;">${esc(g.definition)}</p>
              </div>
            `).join('')}
          </div>

          <h4 style="margin: 16px 0 8px;">Comprehension Check</h4>
          <form id="hs-paper-quiz-form">
            ${(data.comprehension_quiz || []).map((q, idx) => `
              <div class="hs-subcard" style="margin-bottom: 10px;">
                <div style="font-weight: 600; margin-bottom: 8px;">Q${idx + 1}. ${esc(q.question)}</div>
                ${(q.options || []).map(opt => `
                  <label style="display: block; margin-bottom: 5px; font-size: 0.88rem; cursor: pointer;">
                    <input type="radio" name="pq_${esc(q.question_id)}" value="${esc(opt.slice(0, 1))}" style="margin-right: 6px;">
                    ${esc(opt)}
                  </label>
                `).join('')}
              </div>
            `).join('')}
            <button type="submit" class="btn btn-primary btn-sm">Check Comprehension</button>
          </form>
          <div id="hs-paper-quiz-feedback" style="margin-top: 10px;"></div>
        </div>
      `;

      document.getElementById('hs-close-reader').addEventListener('click', () => {
        readerPanel.style.display = 'none';
      });

      document.getElementById('hs-paper-quiz-form').addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const answers = {};
        (data.comprehension_quiz || []).forEach(q => {
          const sel = readerPanel.querySelector(`input[name="pq_${CSS.escape(q.question_id)}"]:checked`);
          if (sel) answers[q.question_id] = sel.value;
        });
        const fb = await api.submitHigherStudiesPaperQuiz(paperId, studentId, answers);
        const fbBox = document.getElementById('hs-paper-quiz-feedback');
        fbBox.innerHTML = `
          <div style="padding: 10px 14px; border-radius: 6px; background: ${fb.passed ? '#dcfce7' : '#fef3c7'}; color: ${fb.passed ? '#166534' : '#92400e'}; font-size: 0.88rem;">
            <strong>Score: ${esc(fb.score)}% (${esc(fb.correct_count)}/${esc(fb.total_questions)})</strong> — ${esc(fb.feedback)}
          </div>
        `;
      });
    } catch (err) {
      readerPanel.innerHTML = `<div class="hs-notice" style="background:#fee2e2;color:#991b1b;">Error opening paper: ${esc(err.message)}</div>`;
    }
  }

  async function openProfessorDetail(facultyId) {
    switchTab('professors');
    const detailEl = document.getElementById('professor-detail-panel');
    if (!detailEl) return;
    detailEl.style.display = 'block';
    detailEl.innerHTML = `<div class="hs-detail-panel"><div class="loading-state">Loading projects, consultancies &amp; papers for ${esc(facultyId)}...</div></div>`;
    detailEl.scrollIntoView({ behavior: 'smooth', block: 'start' });

    try {
      const data = await api.getHigherStudiesProfessorDetail(facultyId);
      const prof = data.professor;
      const projects = data.projects || [];
      const consultancies = data.consultancies || [];
      const indexedPapers = data.indexed_papers || [];
      const selectedPubs = data.selected_publications || [];

      const profileHref = safeHref(prof.profile_url);
      const scholarHref = safeHref(prof.scholar_url);
      const ugLabel = prof.takes_ug_students === 'yes'
        ? '<span class="badge badge-success">Takes UG Students</span>'
        : prof.takes_ug_students === 'no'
          ? '<span class="badge badge-neutral">Not Taking UG</span>'
          : '<span class="badge badge-warning">UG Mentorship Unknown</span>';

      detailEl.innerHTML = `
        <div class="hs-detail-panel">
          <div class="hs-subcard-top" style="margin-bottom: 14px; flex-wrap: wrap;">
            <div>
              <div style="font-size: 0.78rem; font-weight: 700; color: #1e3a8a; text-transform: uppercase;">
                Faculty Profile • ${esc(prof.department)} • ${esc(prof.faculty_id)}
              </div>
              <h3 style="margin: 4px 0 6px; font-size: 1.35rem;">${esc(prof.name)}</h3>
              <div style="font-size: 0.88rem; color: #475569;">
                <strong>Designation:</strong> ${esc(prof.designation)} &nbsp;|&nbsp;
                <strong>Lab:</strong> ${esc(prof.lab_name || 'Department Lab')}
              </div>
              <div class="hs-chip-row" style="margin-top: 8px;">
                ${ugLabel}
                ${prof.google_scholar_citations ? `<span class="badge badge-info">Google Scholar Citations: ${esc(prof.google_scholar_citations)}</span>` : ''}
                ${prof.total_grant_lakhs > 0 ? `<span class="badge badge-success">Total Disclosed Grants: ₹${esc(prof.total_grant_lakhs)} Lakhs</span>` : ''}
                ${(prof.research_areas || []).map(a => `<span class="badge badge-neutral">${esc(a.name)}</span>`).join('')}
              </div>
            </div>
            <div style="display: flex; flex-wrap: wrap; gap: 8px;">
              ${profileHref ? `<a href="${profileHref}" target="_blank" rel="noopener noreferrer" class="btn btn-outline btn-sm">Institute Directory ↗</a>` : ''}
              ${scholarHref && scholarHref !== profileHref ? `<a href="${scholarHref}" target="_blank" rel="noopener noreferrer" class="btn btn-outline btn-sm">Scholar ↗</a>` : ''}
              <button type="button" class="btn btn-primary btn-sm" id="hs-gen-approach-btn">✉️ Prepare Mentor Approach Draft</button>
              <button type="button" class="btn btn-outline btn-sm" id="hs-close-prof-detail">✕ Close</button>
            </div>
          </div>

          ${prof.main_research_areas_summary ? `
            <div style="font-size: 0.88rem; color: #334155; background: #f8fafc; padding: 10px 14px; border-radius: 6px; margin-bottom: 14px; border: 1px solid #e2e8f0;">
              <strong>Primary Focus Areas:</strong> ${esc(prof.main_research_areas_summary)}
            </div>
          ` : ''}

          <div id="hs-prof-approach-box" style="margin-bottom: 14px;"></div>

          <h4 style="margin: 14px 0 8px;">🔬 Research Projects (${projects.length})</h4>
          <div style="display: flex; flex-direction: column; gap: 10px;">
            ${projects.length ? projects.map(p => renderProjectCard(p, true)).join('') : '<div style="font-size: 0.86rem; color: #64748b;">No sponsored or seed research projects recorded in the institutional register for this faculty.</div>'}
          </div>

          ${consultancies.length ? `
            <h4 style="margin: 18px 0 8px;">🏭 Industrial Consultancy Engagements (${consultancies.length})</h4>
            <div style="display: flex; flex-direction: column; gap: 8px;">
              ${consultancies.map(c => `
                <div class="hs-subcard">
                  <div class="hs-subcard-top">
                    <div>
                      <strong>${esc(c.client)}</strong>
                      <div style="font-size: 0.82rem; color: #64748b;">
                        ${esc(c.engagement_id)} • Consultant: ${esc(c.consultant_name || prof.name)} • Years: ${esc(c.duration_years || 'N/A')}
                      </div>
                    </div>
                    <span class="badge badge-info">${c.amount_raw ? esc(c.amount_raw) : (c.amount_lakhs ? `₹${esc(c.amount_lakhs)} Lakhs` : 'Disclosed')}</span>
                  </div>
                </div>
              `).join('')}
            </div>
          ` : ''}

          <h4 style="margin: 18px 0 8px;">📄 Indexed Library Research Papers (${indexedPapers.length})</h4>
          <div id="hs-prof-reader-slot" style="display: none; margin-bottom: 12px;"></div>
          <div style="display: flex; flex-direction: column; gap: 10px;">
            ${indexedPapers.length ? indexedPapers.map(renderIndexedPaperCard).join('') : '<div style="font-size: 0.86rem; color: #64748b;">No directly matched indexed library papers for this faculty (see Selected Publications below or Paper Explorer tab).</div>'}
          </div>

          <h4 style="margin: 18px 0 8px;">📚 Selected Faculty Publications (${selectedPubs.length})</h4>
          <div style="display: flex; flex-direction: column; gap: 10px;">
            ${selectedPubs.length ? selectedPubs.map(renderSelectedPublicationCard).join('') : '<div style="font-size: 0.86rem; color: #64748b;">No additional selected publications catalogued under this faculty ID.</div>'}
          </div>
        </div>
      `;

      document.getElementById('hs-close-prof-detail').addEventListener('click', () => {
        detailEl.style.display = 'none';
      });

      detailEl.querySelectorAll('.hs-open-reader').forEach(btn => {
        btn.addEventListener('click', () => openPaperReader(btn.getAttribute('data-pid'), 'hs-prof-reader-slot', false));
      });

      detailEl.querySelectorAll('.hs-prof-jump').forEach(btn => {
        btn.addEventListener('click', () => {
          const fid = btn.getAttribute('data-fid');
          if (fid && fid !== facultyId) openProfessorDetail(fid);
        });
      });

      document.getElementById('hs-gen-approach-btn').addEventListener('click', async () => {
        const appEl = document.getElementById('hs-prof-approach-box');
        appEl.innerHTML = `<div class="hs-subcard">Generating grounded approach package...</div>`;
        try {
          const draft = await api.createHigherStudiesApproach(studentId, facultyId, 12.0);
          appEl.innerHTML = `
            <div class="hs-subcard" style="background: #f0f9ff; border-color: #bae6fd;">
              <h4 style="margin-top: 0; color: #0369a1;">Editable Mentor Approach Draft (Student Sends Directly)</h4>
              <p style="font-size: 0.82rem; color: #475569; margin: 4px 0 8px;">EBuddy prepares this draft for your review and never sends messages automatically.</p>
              <textarea style="width: 100%; min-height: 170px; font-family: monospace; font-size: 0.84rem; padding: 10px; border: 1px solid #cbd5e1; border-radius: 6px;">${esc(draft.draft_email)}</textarea>
              <div style="margin-top: 10px;">
                <strong style="font-size: 0.86rem;">Suggested CV Highlights:</strong>
                <ul style="margin: 4px 0 8px 18px; font-size: 0.84rem; color: #334155;">
                  ${(draft.cv_bullets || []).map(b => `<li>${esc(b)}</li>`).join('')}
                </ul>
                <strong style="font-size: 0.86rem;">Likely Research Discussion Questions:</strong>
                <ol style="margin: 4px 0 0 18px; font-size: 0.84rem; color: #334155;">
                  ${(draft.interview_questions || []).map(q => `<li>${esc(q)}</li>`).join('')}
                </ol>
              </div>
            </div>
          `;
        } catch (e) {
          appEl.innerHTML = `<div class="hs-notice" style="background:#fee2e2;color:#991b1b;">Error generating draft: ${esc(e.message)}</div>`;
        }
      });
    } catch (err) {
      detailEl.innerHTML = `<div class="hs-notice" style="background:#fee2e2;color:#991b1b;">Error loading professor detail: ${esc(err.message)}</div>`;
    }
  }

  async function loadProfessors() {
    const listEl = document.getElementById('professors-list');
    const countEl = document.getElementById('prof-count-label');
    if (!listEl) return;

    const dept = document.getElementById('prof-dept').value;
    const areaId = document.getElementById('prof-area').value;
    const query = document.getElementById('prof-search').value.trim();
    const ug = document.getElementById('prof-ug').value;
    const rank = document.getElementById('prof-rank-toggle').checked;

    try {
      const data = await api.getHigherStudiesProfessors({
        department: dept,
        area_id: areaId,
        query,
        takes_ug: ug,
        student_id: studentId,
        rank: rank ? 'true' : 'false'
      });
      const profs = data.professors || [];
      if (countEl) countEl.textContent = `Showing ${profs.length} verified professor(s)`;

      if (!profs.length) {
        listEl.innerHTML = `<div class="hs-subcard" style="grid-column: 1 / -1;">No professors matched your filter criteria. Try clearing search or selecting All Departments.</div>`;
        return;
      }

      listEl.innerHTML = profs.map(prof => {
        const matchPct = prof.match_score !== undefined ? Math.round(prof.match_score * 100) : null;
        const ugBadge = prof.takes_ug_students === 'yes'
          ? '<span class="badge badge-success">Takes UG: Yes</span>'
          : prof.takes_ug_students === 'no'
            ? '<span class="badge badge-neutral">Takes UG: No</span>'
            : '<span class="badge badge-warning">UG: Unknown</span>';
        const areaChips = (prof.research_areas || []).slice(0, 3)
          .map(a => `<span class="badge badge-info">${esc(a.name)}</span>`).join('');
        const kwChips = (prof.top_keywords || []).slice(0, 4)
          .map(k => `<span class="badge badge-neutral" style="text-transform:none;">#${esc(k)}</span>`).join('');

        return `
          <div class="hs-prof-card">
            <div class="hs-subcard-top">
              <div>
                <div style="font-size: 0.78rem; font-weight: 700; color: #64748b;">
                  ${esc(prof.department)} • ${esc(prof.designation)}
                </div>
                <h3 style="margin: 3px 0 4px; font-size: 1.08rem; color: #0f172a;">${esc(prof.name)}</h3>
                <div style="font-size: 0.84rem; color: #475569;">${esc(prof.lab_name || 'Department Research Facility')}</div>
              </div>
              <div style="text-align: right;">
                ${matchPct !== null ? `<span class="badge badge-info">${matchPct}% Fit</span>` : ''}
                <div style="margin-top: 4px;">${ugBadge}</div>
              </div>
            </div>

            <div class="hs-chip-row" style="margin: 10px 0;">
              ${areaChips || '<span class="badge badge-neutral">Core Engineering Research</span>'}
            </div>

            ${kwChips ? `<div class="hs-chip-row" style="margin-bottom: 10px;">${kwChips}</div>` : ''}

            ${prof.match_reason ? `<p style="font-size: 0.82rem; color: #475569; margin: 4px 0 10px; line-height: 1.45;">${esc(prof.match_reason)}</p>` : ''}

            <div class="hs-stat-strip">
              <span><strong>${esc(prof.project_count)}</strong> Projects</span>
              <span>•</span>
              <span><strong>${esc(prof.total_papers_and_pubs)}</strong> Papers &amp; Pubs</span>
              ${prof.total_grant_lakhs > 0 ? `<span>•</span><span><strong>₹${esc(prof.total_grant_lakhs)}L</strong> Grants</span>` : ''}
              ${prof.google_scholar_citations ? `<span>•</span><span><strong>${esc(prof.google_scholar_citations)}</strong> Citations</span>` : ''}
            </div>

            <div style="margin-top: auto; padding-top: 12px; display: flex; justify-content: space-between; align-items: center;">
              <button type="button" class="btn btn-primary btn-sm hs-view-prof-btn" data-fid="${esc(prof.faculty_id)}">
                View Projects &amp; Research Papers →
              </button>
              <span style="font-size: 0.76rem; color: #64748b;">${esc(prof.consultancy_count)} Consultancies</span>
            </div>
          </div>
        `;
      }).join('');

      listEl.querySelectorAll('.hs-view-prof-btn').forEach(btn => {
        btn.addEventListener('click', () => openProfessorDetail(btn.getAttribute('data-fid')));
      });
    } catch (err) {
      listEl.innerHTML = `<div class="hs-notice" style="background:#fee2e2;color:#991b1b;">Error loading professors: ${esc(err.message)}</div>`;
    }
  }

  async function loadProjects() {
    const listEl = document.getElementById('projects-list');
    const countEl = document.getElementById('proj-count-label');
    if (!listEl) return;

    const dept = document.getElementById('proj-dept').value;
    const areaId = document.getElementById('proj-area').value;
    const query = document.getElementById('proj-search').value.trim();
    const detailMode = document.getElementById('proj-detail-filter').value;

    const params = { department: dept, area_id: areaId, query, limit: '200' };
    if (detailMode === 'funded') params.funded_only = 'true';
    else if (detailMode === 'full' || detailMode === 'title_only') params.detail_level = detailMode;

    try {
      const data = await api.getHigherStudiesProjects(params);
      const projects = data.projects || [];
      if (countEl) countEl.textContent = `Showing ${projects.length} of ${data.total || projects.length} research project(s)`;

      if (!projects.length) {
        listEl.innerHTML = `<div class="hs-subcard">No research projects matched your filters.</div>`;
        return;
      }

      listEl.innerHTML = projects.map(p => renderProjectCard(p, true)).join('');
      listEl.querySelectorAll('.hs-prof-jump').forEach(btn => {
        btn.addEventListener('click', () => openProfessorDetail(btn.getAttribute('data-fid')));
      });
    } catch (err) {
      listEl.innerHTML = `<div class="hs-notice" style="background:#fee2e2;color:#991b1b;">Error loading projects: ${esc(err.message)}</div>`;
    }
  }

  async function loadPapers() {
    const listEl = document.getElementById('papers-list');
    const countEl = document.getElementById('paper-count-label');
    if (!listEl) return;

    const dept = document.getElementById('paper-dept').value;
    const query = document.getElementById('paper-search').value.trim();
    const access = document.getElementById('paper-access').value;

    const params = {
      department: dept,
      query,
      open_access_only: access === 'oa' ? 'true' : 'false',
      include_publications: access === 'indexed' || access === 'oa' ? 'false' : 'true',
      limit: '150'
    };

    try {
      const data = await api.getHigherStudiesPapers(params);
      const indexed = data.indexed_papers || [];
      const pubs = data.selected_publications || [];

      if (countEl) {
        countEl.textContent = `Showing ${indexed.length} indexed library paper(s) and ${pubs.length} selected faculty publication(s)`;
      }

      if (!indexed.length && !pubs.length) {
        listEl.innerHTML = `<div class="hs-subcard">No research papers matched your filters.</div>`;
        return;
      }

      let html = '';
      if (indexed.length) {
        html += `<h3 style="margin: 4px 0 8px;">Indexed Library Research Papers (${data.total_indexed_papers})</h3>`;
        html += indexed.map(renderIndexedPaperCard).join('');
      }
      if (pubs.length) {
        html += `<h3 style="margin: 20px 0 8px;">Selected Faculty Journal &amp; Conference Publications (${data.total_selected_publications})</h3>`;
        html += pubs.map(renderSelectedPublicationCard).join('');
      }

      listEl.innerHTML = html;
      listEl.querySelectorAll('.hs-open-reader').forEach(btn => {
        btn.addEventListener('click', () => openPaperReader(btn.getAttribute('data-pid'), 'paper-reader-panel', false));
      });
    } catch (err) {
      listEl.innerHTML = `<div class="hs-notice" style="background:#fee2e2;color:#991b1b;">Error loading papers: ${esc(err.message)}</div>`;
    }
  }

  async function renderPathwaysTab() {
    const el = document.getElementById('pathways-content');
    if (!el || !overviewData) return;

    let readiness = null;
    try {
      readiness = await api.getHigherStudiesReadiness(studentId);
    } catch (_) {}

    const goals = overviewData.higher_studies_goals || [];
    const pathways = overviewData.pathways_and_fellowships || [];

    const readinessHtml = readiness ? `
      <div class="hs-detail-panel" style="margin-bottom: 20px;">
        <div class="hs-subcard-top">
          <div>
            <h3 style="margin: 0 0 4px;">Research Readiness Gate (${esc(readiness.target_area_id)})</h3>
            <p style="margin: 0; font-size: 0.88rem; color: #475569;">${esc(readiness.recommendation)}</p>
          </div>
          <span class="badge ${readiness.passed ? 'badge-success' : 'badge-warning'}">
            ${readiness.passed ? '✓ READY FOR MENTOR APPROACH' : 'IN PROGRESS'}
          </span>
        </div>
        <div class="hs-grid-3" style="margin-top: 12px;">
          <div class="hs-subcard">
            <div style="font-size: 0.78rem; color: #64748b; font-weight: 700;">Foundation Mastery</div>
            <div style="font-size: 1.05rem; font-weight: 700; margin-top: 4px; color: ${readiness.foundation_skills_met ? '#15803d' : '#b45309'};">
              ${readiness.foundation_skills_met ? '✓ >= 75% Verified' : 'Needs >= 75% Tested Evidence'}
            </div>
          </div>
          <div class="hs-subcard">
            <div style="font-size: 0.78rem; color: #64748b; font-weight: 700;">Research Taster Tasks</div>
            <div style="font-size: 1.05rem; font-weight: 700; margin-top: 4px; color: ${readiness.taster_tasks_met ? '#15803d' : '#b45309'};">
              ${esc(readiness.taster_tasks_completed)} / 2 Completed (60%+)
            </div>
          </div>
          <div class="hs-subcard">
            <div style="font-size: 0.78rem; color: #64748b; font-weight: 700;">Paper Comprehension</div>
            <div style="font-size: 1.05rem; font-weight: 700; margin-top: 4px; color: ${readiness.paper_summary_met ? '#15803d' : '#b45309'};">
              ${readiness.paper_summary_met ? '✓ Verified Summary Submitted' : '0 / 1 Paper Summary (60%+)'}
            </div>
          </div>
        </div>
        ${(readiness.reasons || []).length ? `
          <ul style="margin: 10px 0 0 18px; font-size: 0.85rem; color: #b45309;">
            ${readiness.reasons.map(r => `<li>${esc(r)}</li>`).join('')}
          </ul>
        ` : ''}
      </div>
    ` : '';

    const goalsHtml = `
      <h3 style="margin-bottom: 10px;">Higher Studies Goal Tracks</h3>
      <div class="hs-grid-2" style="margin-bottom: 20px;">
        ${goals.map(g => `
          <div class="hs-subcard">
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <strong style="font-size: 1rem;">${esc(g.name)}</strong>
              <span class="badge badge-info">${esc(g.goal_id)}</span>
            </div>
            <p style="margin: 6px 0 0; font-size: 0.86rem; color: #475569;">${esc(g.description)}</p>
          </div>
        `).join('')}
      </div>
    `;

    const fellowshipsHtml = pathways.map(block => {
      if (block.opportunities) {
        return `
          <h3 style="margin-bottom: 10px;">${esc(block.category)}</h3>
          <div class="hs-grid-2" style="margin-bottom: 20px;">
            ${block.opportunities.map(op => {
              const opHref = safeHref(op.official_url);
              return `
                <div class="hs-subcard">
                  <h4 style="margin: 0 0 6px; color: #0f172a;">${esc(op.name)}</h4>
                  <div style="font-size: 0.84rem; color: #475569; line-height: 1.5;">
                    <div><strong>Organizer:</strong> ${esc(op.organizer)}</div>
                    <div><strong>Eligibility:</strong> ${esc(op.eligibility)}</div>
                    <div><strong>Duration:</strong> ${esc(op.duration)}</div>
                    <div><strong>Support:</strong> ${esc(op.stipend_and_support)}</div>
                    <div><strong>Window:</strong> ${esc(op.application_window)}</div>
                  </div>
                  ${opHref ? `<div style="margin-top: 8px;"><a href="${opHref}" target="_blank" rel="noopener noreferrer" class="btn btn-outline btn-sm">Official Portal ↗</a></div>` : ''}
                </div>
              `;
            }).join('')}
          </div>
        `;
      }
      if (block.milestones) {
        return `
          <h3 style="margin-bottom: 10px;">${esc(block.category)}</h3>
          <div style="display: flex; flex-direction: column; gap: 8px;">
            ${block.milestones.map(m => `
              <div class="hs-subcard">
                <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
                  <strong>${esc(m.pathway)}</strong>
                  <span class="badge badge-info">${esc(m.target_timing)}</span>
                </div>
                <p style="margin: 6px 0 0; font-size: 0.85rem; color: #475569;">${esc(m.purpose)}</p>
              </div>
            `).join('')}
          </div>
        `;
      }
      return '';
    }).join('');

    el.innerHTML = readinessHtml + goalsHtml + fellowshipsHtml;
  }

  async function init() {
    try {
      overviewData = await api.getHigherStudiesOverview(studentId);
      const st = overviewData.student || {};
      const stats = overviewData.stats || {};
      const stuBadge = document.getElementById('hs-student-badge');
      if (stuBadge) {
        stuBadge.innerHTML = `<span class="badge badge-info">${esc(st.name || studentId)} (${esc(st.department || 'EE')} • Sem ${esc(st.current_semester || 5)})</span>`;
      }

      const kpiGrid = document.getElementById('hs-kpi-grid');
      if (kpiGrid) {
        kpiGrid.innerHTML = `
          <div class="hs-kpi-card"><div class="hs-kpi-label">Department Faculty</div><div class="hs-kpi-val">${esc(stats.dept_faculty)} <span style="font-size:0.8rem;color:#64748b;font-weight:500;">/ ${esc(stats.total_faculty)} total</span></div></div>
          <div class="hs-kpi-card"><div class="hs-kpi-label">Research Projects</div><div class="hs-kpi-val">${esc(stats.total_projects)} <span style="font-size:0.8rem;color:#64748b;font-weight:500;">(${esc(stats.dept_projects)} in ${esc(st.department)})</span></div></div>
          <div class="hs-kpi-card"><div class="hs-kpi-label">Papers &amp; Publications</div><div class="hs-kpi-val">${esc(stats.total_indexed_papers + stats.total_selected_publications)} <span style="font-size:0.8rem;color:#64748b;font-weight:500;">(${esc(stats.total_indexed_papers)} + ${esc(stats.total_selected_publications)})</span></div></div>
          <div class="hs-kpi-card"><div class="hs-kpi-label">Open-Access Indexed</div><div class="hs-kpi-val">${esc(stats.open_access_papers)}</div></div>
        `;
      }

      const profAreaSelect = document.getElementById('prof-area');
      if (profAreaSelect) {
        (overviewData.granular_research_areas || []).forEach(a => {
          const opt = document.createElement('option');
          opt.value = a.area_id;
          opt.textContent = `[${a.department}] ${a.name}`;
          profAreaSelect.appendChild(opt);
        });
      }

      const projAreaSelect = document.getElementById('proj-area');
      if (projAreaSelect) {
        (overviewData.project_research_areas || []).forEach(a => {
          const opt = document.createElement('option');
          opt.value = a.area_id;
          opt.textContent = `[${a.department}] ${a.name}`;
          projAreaSelect.appendChild(opt);
        });
      }

      if (st.department === 'EE' || st.department === 'MM') {
        document.getElementById('prof-dept').value = st.department;
        document.getElementById('proj-dept').value = st.department;
        document.getElementById('paper-dept').value = st.department;
      }

      document.getElementById('prof-search').addEventListener('input', loadProfessors);
      document.getElementById('prof-dept').addEventListener('change', loadProfessors);
      document.getElementById('prof-area').addEventListener('change', loadProfessors);
      document.getElementById('prof-ug').addEventListener('change', loadProfessors);
      document.getElementById('prof-rank-toggle').addEventListener('change', loadProfessors);

      document.getElementById('proj-search').addEventListener('input', loadProjects);
      document.getElementById('proj-dept').addEventListener('change', loadProjects);
      document.getElementById('proj-area').addEventListener('change', loadProjects);
      document.getElementById('proj-detail-filter').addEventListener('change', loadProjects);

      document.getElementById('paper-search').addEventListener('input', loadPapers);
      document.getElementById('paper-dept').addEventListener('change', loadPapers);
      document.getElementById('paper-access').addEventListener('change', loadPapers);

      await Promise.all([loadProfessors(), loadProjects(), loadPapers(), renderPathwaysTab()]);
    } catch (err) {
      container.innerHTML = `<div class="screen-card"><div class="hs-notice" style="background:#fee2e2;color:#991b1b;">Error initializing Higher Studies explorer: ${esc(err.message)}</div></div>`;
    }
  }

  init();
}
