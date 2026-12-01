/* ==============================================================================
   EBuddy Web UI Shell — Frontend Vanilla JS
   Zero Outbound / Relative Paths Only / Traceable KB Codes
   ============================================================================== */

const EBuddy = {
  escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  },

  safeExternalHref(url) {
    if (!url) return "";
    const trimmed = String(url).trim();
    if (!trimmed) return "";
    const lower = trimmed.toLowerCase();
    if (lower.startsWith("javascript:") || lower.startsWith("data:")) return "";
    return trimmed.includes("://") ? trimmed : "";
  },

  // Active student management
  getActiveStudentId() {
    return localStorage.getItem("ebuddy_active_student_id") || "CONF_STU_EE_POWER_01";
  },

  setActiveStudentId(studentId) {
    localStorage.setItem("ebuddy_active_student_id", studentId);
    window.location.reload();
  },

  async initNavbar() {
    const selector = document.getElementById("nav-student-select");
    if (!selector) return;

    try {
      const res = await fetch("/api/students");
      const data = await res.json();
      const current = this.getActiveStudentId();

      selector.innerHTML = "";
      (data.students || []).forEach(stu => {
        const opt = document.createElement("option");
        opt.value = stu.student_id;
        opt.textContent = `${stu.name} (${stu.programme_id}, Sem ${stu.current_semester})`;
        if (stu.student_id === current) opt.selected = true;
        selector.appendChild(opt);
      });

      selector.addEventListener("change", (e) => {
        this.setActiveStudentId(e.target.value);
      });
    } catch (err) {
      console.error("Failed to populate student selector:", err);
    }
  },

  // ---------------------------------------------------------------------------
  // Page 1: Home
  // ---------------------------------------------------------------------------
  async initHome() {
    const studentId = this.getActiveStudentId();
    const infoEl = document.getElementById("student-profile-info");
    const coursesEl = document.getElementById("completed-courses-list");
    if (!infoEl) return;

    try {
      const res = await fetch(`/api/students/${studentId}`);
      if (!res.ok) throw new Error("Student not found");
      const data = await res.json();

      infoEl.innerHTML = `
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px;">
          <div>
            <div style="font-size: 0.8rem; color: var(--text-muted); font-weight: 700;">STUDENT ID</div>
            <div style="font-size: 1.1rem; font-weight: 700; font-family: var(--font-mono);">${data.student_id}</div>
          </div>
          <div>
            <div style="font-size: 0.8rem; color: var(--text-muted); font-weight: 700;">NAME</div>
            <div style="font-size: 1.1rem; font-weight: 600;">${data.name}</div>
          </div>
          <div>
            <div style="font-size: 0.8rem; color: var(--text-muted); font-weight: 700;">PROGRAMME</div>
            <div><span class="badge badge-info">${data.programme_id}</span></div>
          </div>
          <div>
            <div style="font-size: 0.8rem; color: var(--text-muted); font-weight: 700;">SEMESTER</div>
            <div style="font-size: 1.1rem; font-weight: 600;">Semester ${data.current_semester}</div>
          </div>
          <div>
            <div style="font-size: 0.8rem; color: var(--text-muted); font-weight: 700;">CGPA</div>
            <div style="font-size: 1.1rem; font-weight: 700; color: #15803d;">${data.cgpa || 8.0}</div>
          </div>
          <div>
            <div style="font-size: 0.8rem; color: var(--text-muted); font-weight: 700;">ACTIVE BACKLOGS</div>
            <div style="font-size: 1.1rem; font-weight: 600;">${data.backlogs || 0}</div>
          </div>
        </div>
      `;

      if (coursesEl) {
        if (!data.completed_courses || data.completed_courses.length === 0) {
          coursesEl.innerHTML = `<span style="color: var(--text-muted);">None recorded (First Year Common Curriculum completed)</span>`;
        } else {
          coursesEl.innerHTML = data.completed_courses.map(c => `
            <span class="badge badge-code" style="margin: 4px; display: inline-block;">
              ✓ ${c}
            </span>
          `).join(" ");
        }
      }
    } catch (err) {
      infoEl.innerHTML = `<div class="alert alert-danger">Error loading student profile: ${err.message}</div>`;
    }
  },

  // ---------------------------------------------------------------------------
  // Page 2: Goals
  // ---------------------------------------------------------------------------
  async initGoals() {
    const studentId = this.getActiveStudentId();
    const container = document.getElementById("goals-container");
    if (!container) return;

    try {
      const sRes = await fetch(`/api/students/${studentId}`);
      const student = await sRes.json();
      const prog = student.programme_id || "BTECH_EE";

      const gRes = await fetch(`/api/goals?programme_id=${prog}`);
      const gData = await gRes.json();

      container.innerHTML = (gData.goals || []).map((g, idx) => `
        <div class="card" style="margin-bottom: 16px; border: 2px solid ${idx === 0 ? 'var(--color-accent)' : 'var(--border-light)'};">
          <label style="display: flex; gap: 16px; cursor: pointer; align-items: flex-start;">
            <input type="radio" name="selected_goal" value="${g.goal_id}" ${idx === 0 ? 'checked' : ''} style="margin-top: 6px; width: 18px; height: 18px;">
            <div style="flex: 1;">
              <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px;">
                <span class="badge badge-code">${g.goal_id}</span>
                <span class="badge badge-${g.status === 'verified' ? 'verified' : 'draft'}">${g.status}</span>
                <span class="badge badge-info">${g.category}</span>
              </div>
              <h3 style="font-size: 1.15rem; color: var(--color-primary); margin-bottom: 4px;">${g.name}</h3>
              <p style="color: var(--text-secondary); font-size: 0.9rem; margin-bottom: 8px;">${g.description}</p>
              <div style="font-size: 0.8rem; color: var(--text-muted);">
                Target Skill Requirements: <strong>${g.skill_requirements_count}</strong> | Source: <code>${g.source_id}</code>
                ${g.category === 'higher_studies' ? `<span style="margin-left: 12px;"><a href="/higher-studies" style="color: var(--color-accent); font-weight: 700;">Explore Professors, Projects & Papers →</a></span>` : ''}
              </div>
            </div>
          </label>
        </div>
      `).join("");

      const btn = document.getElementById("btn-build-roadmap");
      if (btn) {
        btn.onclick = async () => {
          const checked = document.querySelector('input[name="selected_goal"]:checked');
          if (!checked) return alert("Please select a target goal.");
          const goalId = checked.value;

          btn.disabled = true;
          btn.textContent = "Building Roadmap with Agent 1...";

          try {
            const buildRes = await fetch("/api/roadmap/generate", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ student_id: studentId, goal_id: goalId })
            });
            if (!buildRes.ok) throw new Error("Failed to generate plan");
            window.location.href = "/roadmap";
          } catch (e) {
            alert("Error building roadmap: " + e.message);
            btn.disabled = false;
            btn.textContent = "Build my roadmap";
          }
        };
      }
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">Error loading goals: ${err.message}</div>`;
    }
  },

  // ---------------------------------------------------------------------------
  // Page 3: Roadmap
  // ---------------------------------------------------------------------------
  async initRoadmap() {
    const studentId = this.getActiveStudentId();
    const container = document.getElementById("roadmap-container");
    const warningsEl = document.getElementById("roadmap-warnings");
    const proposalsEl = document.getElementById("roadmap-proposals");
    if (!container) return;

    try {
      const res = await fetch(`/api/roadmap/${studentId}`);
      if (!res.ok) {
        container.innerHTML = `
          <div class="card" style="text-align: center; padding: 40px;">
            <h3>No Roadmap Generated Yet</h3>
            <p style="color: var(--text-muted); margin: 12px 0;">Build your personalized curriculum roadmap by selecting your target goal.</p>
            <a href="/goals" class="btn btn-primary">Select Goal & Build Roadmap</a>
          </div>
        `;
        return;
      }
      const data = await res.json();

      // Warnings
      if (warningsEl) {
        const warns = data.warnings || [];
        if (warns.length > 0) {
          warningsEl.innerHTML = warns.map(w => `
            <div class="alert alert-warning" style="margin-bottom: 8px;">
              <strong>⚠️ Advisory Notice:</strong> ${w}
            </div>
          `).join("");
        } else {
          warningsEl.innerHTML = "";
        }
      }

      // Version badge
      const verEl = document.getElementById("roadmap-version-badge");
      if (verEl) {
        verEl.innerHTML = `
          <span class="badge badge-info" style="font-size: 0.9rem; padding: 6px 12px;">
            Roadmap Version ${data.version} (${data.committed_by})
          </span>
          <span style="font-size: 0.85rem; color: var(--text-muted); margin-left: 12px;">
            Total Planned Credits: <strong>${data.total_credits}</strong> across ${data.total_items} items
          </span>
        `;
      }

      // Pending proposals
      if (proposalsEl) {
        const props = data.pending_proposals || [];
        if (props.length > 0) {
          proposalsEl.innerHTML = `
            <div class="alert alert-info" style="display: flex; justify-content: space-between; align-items: center;">
              <div>
                <strong>⚖ ${props.length} Pending Change Proposal(s) awaiting your decision.</strong>
              </div>
              <a href="/approvals" class="btn btn-sm btn-primary">Review Proposals</a>
            </div>
          `;
        } else {
          proposalsEl.innerHTML = "";
        }
      }

      // Semesters
      container.innerHTML = (data.semesters || []).map(sem => `
        <div class="card" style="margin-bottom: 24px;">
          <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-light); padding-bottom: 12px; margin-bottom: 16px;">
            <h3 style="font-size: 1.2rem; color: var(--color-primary);">Semester ${sem.semester_number}</h3>
            <span class="badge badge-info" style="font-size: 0.85rem;">
              Credits: ${sem.semester_credits}
            </span>
          </div>

          <div style="display: flex; flex-direction: column; gap: 12px;">
            ${sem.items.map(it => `
              <div style="border: 1px solid var(--border-light); border-radius: var(--radius-md); padding: 14px; background: #fafafa;">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 8px;">
                  <div>
                    <span class="badge badge-code" style="font-size: 0.85rem;">${it.kb_code}</span>
                    <span class="badge badge-${it.status === 'verified' ? 'verified' : 'draft'}">${it.status}</span>
                    <strong style="font-size: 1.05rem; margin-left: 8px; color: var(--text-primary);">${it.title}</strong>
                  </div>
                  <span style="font-size: 0.85rem; font-weight: 700; color: var(--text-secondary);">${it.credits} Credits</span>
                </div>

                <div style="margin-top: 8px; font-size: 0.875rem; color: var(--text-secondary); line-height: 1.5;">
                  <strong>Why this course:</strong> ${it.reason?.why_this || it.reason?.intent || 'Curriculum Requirement'}
                </div>

                ${it.reason?.target_skills?.length ? `
                  <div style="margin-top: 6px; font-size: 0.8rem; color: var(--text-muted);">
                    Skills: ${it.reason.target_skills.map(s => `<code>${s}</code>`).join(", ")}
                  </div>
                ` : ''}
              </div>
            `).join("")}
          </div>
        </div>
      `).join("");

    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">Error loading roadmap: ${err.message}</div>`;
    }
  },

  // ---------------------------------------------------------------------------
  // Page 4: Diagnostic
  // ---------------------------------------------------------------------------
  async initDiagnostic() {
    const studentId = this.getActiveStudentId();
    const container = document.getElementById("diagnostic-container");
    if (!container) return;

    const loadQuestion = async () => {
      try {
        const res = await fetch(`/api/diagnostic/${studentId}/next`);
        const data = await res.json();

        if (data.complete) {
          const st = data.state || {};
          container.innerHTML = `
            <div class="card" style="text-align: center; padding: 36px;">
              <span class="badge badge-verified" style="font-size: 1rem; padding: 6px 16px; margin-bottom: 16px;">
                ✓ ASSESSMENT COMPLETE
              </span>
              <h2 style="margin: 16px 0; color: var(--color-primary);">Adaptive Ability Assessment Concluded</h2>
              <div style="font-size: 2.5rem; font-weight: 800; color: var(--color-accent); margin-bottom: 8px;">
                ${st.ability_estimate || 50.0} <span style="font-size: 1.2rem; color: var(--text-muted);">/ 100</span>
              </div>
              <p style="color: var(--text-secondary); margin-bottom: 20px;">
                Confidence Spread Rating: <strong>${st.confidence >= 0.84 ? 'High Confidence (Converged)' : 'Moderate Confidence'}</strong> (${st.confidence || 0.85})
              </p>
              <div style="display: flex; justify-content: center; gap: 12px;">
                <a href="/roadmap" class="btn btn-primary">View Adapted Roadmap</a>
                <button id="btn-restart-diag" class="btn btn-secondary">Retake Assessment</button>
              </div>
            </div>
          `;
          const restartBtn = document.getElementById("btn-restart-diag");
          if (restartBtn) {
            restartBtn.onclick = async () => {
              await fetch("/api/diagnostic/start", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ student_id: studentId })
              });
              loadQuestion();
            };
          }
          return;
        }

        const ex = data.exercise;
        const st = data.state || {};
        const qNum = (st.answers_count || 0) + 1;

        container.innerHTML = `
          <div class="card">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; border-bottom: 1px solid var(--border-light); padding-bottom: 12px;">
              <div>
                <span class="badge badge-code">${ex.exercise_id}</span>
                <span class="badge badge-${ex.status === 'verified' ? 'verified' : 'draft'}">${ex.status}</span>
                <span class="badge badge-info">${ex.skill_id}</span>
              </div>
              <span style="font-weight: 700; font-size: 0.9rem; color: var(--text-secondary);">
                Question ${qNum} of max ${st.max_items || 8}
              </span>
            </div>

            <h3 style="font-size: 1.15rem; line-height: 1.6; margin-bottom: 20px; color: var(--text-primary);">
              ${ex.question_text}
            </h3>

            <div style="display: flex; flex-direction: column; gap: 12px; margin-bottom: 24px;">
              ${(ex.options || []).map((opt, i) => `
                <label style="display: flex; gap: 12px; align-items: center; padding: 12px 16px; border: 1px solid var(--border-light); border-radius: var(--radius-md); cursor: pointer; background: #fafafa;">
                  <input type="radio" name="diag_opt" value="${opt}" style="width: 18px; height: 18px;">
                  <span style="font-size: 0.95rem;">${opt}</span>
                </label>
              `).join("")}
            </div>

            <div id="diag-feedback" style="margin-bottom: 16px;"></div>

            <div style="display: flex; justify-content: space-between; align-items: center;">
              <span style="font-size: 0.85rem; color: var(--text-muted);">
                Estimated Running Ability: <strong>${st.ability_estimate || 50.0}</strong>
              </span>
              <button id="btn-submit-answer" class="btn btn-primary">Submit Answer</button>
            </div>
          </div>
        `;

        const submitBtn = document.getElementById("btn-submit-answer");
        submitBtn.onclick = async () => {
          const sel = document.querySelector('input[name="diag_opt"]:checked');
          if (!sel) return alert("Please select an answer.");
          
          submitBtn.disabled = true;
          submitBtn.textContent = "Grading...";

          try {
            const ansRes = await fetch(`/api/diagnostic/${studentId}/answer`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                exercise_id: ex.exercise_id,
                skill_id: ex.skill_id,
                student_answer: sel.value
              })
            });
            const ansData = await ansRes.json();
            
            const fbEl = document.getElementById("diag-feedback");
            fbEl.innerHTML = `
              <div class="alert ${ansData.is_correct ? 'alert-info' : 'alert-warning'}">
                <strong>${ansData.is_correct ? '✓ Correct!' : '✗ Incorrect'}</strong> — Score: ${ansData.score}/100. ${ansData.feedback || ''}
              </div>
            `;

            setTimeout(() => {
              loadQuestion();
            }, 1200);
          } catch (err) {
            alert("Error submitting answer: " + err.message);
            submitBtn.disabled = false;
            submitBtn.textContent = "Submit Answer";
          }
        };

      } catch (err) {
        container.innerHTML = `<div class="alert alert-danger">Error loading diagnostic: ${err.message}</div>`;
      }
    };

    loadQuestion();
  },

  // ---------------------------------------------------------------------------
  // Page 5: Tutor Chat
  // ---------------------------------------------------------------------------
  async initChat() {
    const studentId = this.getActiveStudentId();
    const messagesEl = document.getElementById("chat-messages");
    const inputEl = document.getElementById("chat-input");
    const sendBtn = document.getElementById("btn-chat-send");
    if (!messagesEl || !inputEl || !sendBtn) return;

    const appendMessage = (sender, text, meta = null) => {
      const bubble = document.createElement("div");
      bubble.className = `chat-bubble ${sender}`;

      let metaHtml = "";
      if (meta && meta.cited_codes && meta.cited_codes.length > 0) {
        metaHtml = `
          <div style="margin-top: 8px; padding-top: 6px; border-top: 1px dashed rgba(0,0,0,0.15); font-size: 0.8rem;">
            <strong>Cited KB Entities:</strong> ${meta.cited_codes.map(c => `<span class="badge badge-code">${c}</span>`).join(" ")}
          </div>
        `;
      }

      if (meta && meta.intent) {
        metaHtml = `
          <div style="margin-bottom: 4px; font-size: 0.75rem; color: var(--text-muted); text-transform: uppercase;">
            Intent: <strong>${meta.intent}</strong>
          </div>
        ` + metaHtml;
      }

      bubble.innerHTML = `<div>${text.replace(/\n/g, '<br>')}</div>${metaHtml}`;
      messagesEl.appendChild(bubble);
      messagesEl.scrollTop = messagesEl.scrollHeight;
    };

    // Welcome greeting
    appendMessage("buddy", "Hello! I am your IIT Bhubaneswar academic learning buddy. Ask me questions regarding your course requirements, prerequisites, study schedule adjustments, or workload constraints.");

    const sendMessage = async () => {
      const text = inputEl.value.trim();
      if (!text) return;

      appendMessage("student", text);
      inputEl.value = "";
      sendBtn.disabled = true;

      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ student_id: studentId, message: text })
        });
        const data = await res.json();
        appendMessage("buddy", data.response || "No response generated.", {
          intent: data.inferred_intent,
          cited_codes: data.cited_kb_codes
        });
      } catch (err) {
        appendMessage("buddy", "Error connecting to tutor service: " + err.message);
      } finally {
        sendBtn.disabled = false;
      }
    };

    sendBtn.onclick = sendMessage;
    inputEl.onkeydown = (e) => {
      if (e.key === "Enter") sendMessage();
    };

    // Quick prompt buttons
    document.querySelectorAll(".quick-prompt-btn").forEach(b => {
      b.onclick = () => {
        inputEl.value = b.getAttribute("data-prompt");
        sendMessage();
      };
    });
  },

  // ---------------------------------------------------------------------------
  // Page 6: Approvals
  // ---------------------------------------------------------------------------
  async initApprovals() {
    const studentId = this.getActiveStudentId();
    const container = document.getElementById("approvals-container");
    if (!container) return;

    try {
      const res = await fetch(`/api/proposals/${studentId}`);
      const data = await res.json();
      const proposals = data.proposals || [];

      if (proposals.length === 0) {
        container.innerHTML = `
          <div class="card" style="text-align: center; padding: 40px;">
            <h3>No Pending Change Proposals</h3>
            <p style="color: var(--text-muted); margin-top: 8px;">
              Proposals created by Agent 2 (Learning Resources), Agent 3 (Assessment Remediation), or Agent 4 (Workload/Credit Adjustments) will appear here for your approval.
            </p>
          </div>
        `;
        return;
      }

      container.innerHTML = proposals.map(p => `
        <div class="card" style="margin-bottom: 20px;">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px;">
            <div>
              <span class="badge badge-code">${p.proposal_id}</span>
              <span class="badge badge-draft">AWAITING APPROVAL</span>
              <span class="badge badge-info">${p.proposer_agent}</span>
            </div>
            <span style="font-size: 0.85rem; font-weight: 700; color: var(--color-primary);">${p.proposal_type}</span>
          </div>

          <h3 style="font-size: 1.1rem; color: var(--color-primary); margin-bottom: 6px;">${p.impact_summary}</h3>
          <p style="color: var(--text-secondary); font-size: 0.95rem; margin-bottom: 12px; line-height: 1.5;">
            <strong>Reasoning:</strong> ${p.reasoning}
          </p>

          <div style="background: var(--bg-subtle); padding: 12px; border-radius: var(--radius-sm); font-size: 0.85rem; margin-bottom: 16px;">
            <strong>Proposed Modifications:</strong>
            <pre style="margin-top: 4px; font-family: var(--font-mono); white-space: pre-wrap;">${JSON.stringify(p.proposed_modifications, null, 2)}</pre>
          </div>

          <div style="display: flex; gap: 12px; justify-content: flex-end;">
            <button class="btn btn-danger btn-sm btn-reject-prop" data-id="${p.proposal_id}">✗ Reject</button>
            <button class="btn btn-success btn-sm btn-approve-prop" data-id="${p.proposal_id}">✓ Approve (Re-plan via Agent 1)</button>
          </div>
        </div>
      `).join("");

      // Action Handlers
      container.querySelectorAll(".btn-approve-prop").forEach(btn => {
        btn.onclick = async () => {
          const propId = btn.getAttribute("data-id");
          btn.disabled = true;
          btn.textContent = "Agent 1 Re-planning...";

          try {
            const decRes = await fetch(`/api/proposals/${studentId}/${propId}/decide`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ approve: true, feedback: "Approved via Web UI" })
            });
            const decData = await decRes.json();
            alert(decData.message || "Proposal approved! New roadmap version committed.");
            window.location.reload();
          } catch (e) {
            alert("Error: " + e.message);
            btn.disabled = false;
          }
        };
      });

      container.querySelectorAll(".btn-reject-prop").forEach(btn => {
        btn.onclick = async () => {
          const propId = btn.getAttribute("data-id");
          btn.disabled = true;

          try {
            await fetch(`/api/proposals/${studentId}/${propId}/decide`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ approve: false, feedback: "Rejected via Web UI" })
            });
            alert("Proposal rejected. Current roadmap remains unchanged.");
            window.location.reload();
          } catch (e) {
            alert("Error: " + e.message);
            btn.disabled = false;
          }
        };
      });

    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">Error loading proposals: ${err.message}</div>`;
    }
  },

  // ---------------------------------------------------------------------------
  // Page 7: Admin
  // ---------------------------------------------------------------------------
  async initAdmin() {
    const statusEl = document.getElementById("admin-status-panel");
    const tableSelect = document.getElementById("admin-table-select");
    const previewEl = document.getElementById("admin-table-preview");
    const reloadBtn = document.getElementById("btn-reload-seed");
    if (!statusEl) return;

    // Load status
    const loadStatus = async () => {
      try {
        const res = await fetch("/api/admin/status");
        const data = await res.json();
        
        statusEl.innerHTML = `
          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px;">
            <div>
              <div style="font-size: 0.8rem; color: var(--text-muted); font-weight: 700;">DATABASE HEALTH</div>
              <div><span class="badge badge-${data.db_healthy ? 'verified' : 'draft'}">${data.db_healthy ? 'HEALTHY & CONNECTED' : 'DEGRADED'}</span></div>
            </div>
            <div>
              <div style="font-size: 0.8rem; color: var(--text-muted); font-weight: 700;">LLM CONFIGURATION</div>
              <div><span class="badge badge-${data.llm_configured ? 'verified' : 'draft'}">${data.llm_configured ? 'CONFIGURED' : 'UNCONFIGURED (PLACEHOLDER)'}</span></div>
            </div>
            <div>
              <div style="font-size: 0.8rem; color: var(--text-muted); font-weight: 700;">CONFIGURED MODEL</div>
              <div style="font-family: var(--font-mono); font-size: 0.95rem;">${data.configured_llm_model}</div>
            </div>
            <div>
              <div style="font-size: 0.8rem; color: var(--text-muted); font-weight: 700;">ADMINER PORT</div>
              <div style="font-family: var(--font-mono); font-size: 0.95rem;">${data.adminer_port || 8080}</div>
            </div>
          </div>

          <div style="margin-top: 20px; border-top: 1px solid var(--border-light); padding-top: 16px;">
            <div style="font-size: 0.85rem; font-weight: 700; color: var(--text-secondary); margin-bottom: 8px;">CORE ROW COUNTS:</div>
            <div style="display: flex; flex-wrap: wrap; gap: 8px;">
              ${Object.entries(data.counts || {}).map(([k, v]) => `
                <span class="badge badge-code">${k}: <strong>${v}</strong></span>
              `).join(" ")}
            </div>
          </div>
        `;
      } catch (err) {
        statusEl.innerHTML = `<div class="alert alert-danger">Error loading status: ${err.message}</div>`;
      }
    };

    loadStatus();

    // Table viewer
    if (tableSelect && previewEl) {
      const loadTableData = async (tbl) => {
        previewEl.innerHTML = `<div style="padding: 20px; color: var(--text-muted);">Loading ${tbl}...</div>`;
        try {
          const res = await fetch(`/api/admin/tables/${tbl}`);
          const data = await res.json();
          
          if (!data.rows || data.rows.length === 0) {
            previewEl.innerHTML = `<div style="padding: 20px; color: var(--text-muted);">Table ${tbl} is empty.</div>`;
            return;
          }

          const cols = data.columns || [];
          previewEl.innerHTML = `
            <div style="padding: 12px; font-size: 0.85rem; color: var(--text-muted); border-bottom: 1px solid var(--border-light);">
              Showing first <strong>${data.count}</strong> rows of <code>${data.table}</code>
            </div>
            <div class="table-responsive">
              <table>
                <thead>
                  <tr>${cols.map(c => `<th>${c}</th>`).join("")}</tr>
                </thead>
                <tbody>
                  ${data.rows.map(row => `
                    <tr>${cols.map(c => `<td>${row[c] !== null ? String(row[c]).slice(0, 80) : '<em style="color:#94a3b8">null</em>'}</td>`).join("")}</tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          `;
        } catch (err) {
          previewEl.innerHTML = `<div class="alert alert-danger">Error fetching table data: ${err.message}</div>`;
        }
      };

      tableSelect.addEventListener("change", (e) => {
        loadTableData(e.target.value);
      });

      loadTableData(tableSelect.value);
    }

    // Reload seed button
    if (reloadBtn) {
      reloadBtn.onclick = async () => {
        if (!confirm("Are you sure you want to reset and reload all knowledge base seeds?")) return;
        reloadBtn.disabled = true;
        reloadBtn.textContent = "Reloading Seeds...";

        try {
          const res = await fetch("/api/admin/reload-seed", { method: "POST" });
          const data = await res.json();
          alert(data.message || "Seed reset successful.");
          loadStatus();
          if (tableSelect) tableSelect.dispatchEvent(new Event("change"));
        } catch (err) {
          alert("Error reloading seeds: " + err.message);
        } finally {
          reloadBtn.disabled = false;
          reloadBtn.textContent = "Reload Seed Data";
        }
      };
    }
  },

  // ---------------------------------------------------------------------------
  // Page 8: Higher Studies & Faculty Research Explorer
  // ---------------------------------------------------------------------------
  async initHigherStudies() {
    const kpiGrid = document.getElementById("hs-kpi-grid");
    const profListEl = document.getElementById("professors-list");
    if (!kpiGrid || !profListEl) return;

    const studentId = this.getActiveStudentId();
    const esc = (v) => this.escapeHtml(v);
    const safeHref = (u) => this.safeExternalHref(u);

    let overviewData = null;
    let activeTab = "professors";
    let projectsLoaded = false;
    let papersLoaded = false;
    let pathwaysLoaded = false;

    const tabButtons = document.querySelectorAll("[data-hs-tab]");
    const tabPanels = {
      professors: document.getElementById("hs-panel-professors"),
      projects: document.getElementById("hs-panel-projects"),
      papers: document.getElementById("hs-panel-papers"),
      pathways: document.getElementById("hs-panel-pathways")
    };

    const switchTab = (tabName) => {
      activeTab = tabName;
      tabButtons.forEach(btn => {
        const isMatch = btn.getAttribute("data-hs-tab") === tabName;
        btn.classList.toggle("active", isMatch);
        btn.setAttribute("aria-selected", isMatch ? "true" : "false");
      });
      Object.entries(tabPanels).forEach(([name, panel]) => {
        if (panel) panel.style.display = name === tabName ? "block" : "none";
      });

      if (tabName === "projects" && !projectsLoaded) {
        projectsLoaded = true;
        loadProjects();
      } else if (tabName === "papers" && !papersLoaded) {
        papersLoaded = true;
        loadPapers();
      } else if (tabName === "pathways" && !pathwaysLoaded) {
        pathwaysLoaded = true;
        renderPathways();
      }
    };

    tabButtons.forEach(btn => {
      btn.addEventListener("click", () => switchTab(btn.getAttribute("data-hs-tab")));
    });

    const formatGrant = (proj) => {
      if (proj.grant_lakhs === null || proj.grant_lakhs === undefined) {
        return "Grant undisclosed";
      }
      return `₹${Number(proj.grant_lakhs).toFixed(2)} Lakhs`;
    };

    const formatDuration = (proj) => {
      if (proj.start_year && proj.end_year) return `${proj.start_year}–${proj.end_year}`;
      if (proj.start_year) return `${proj.start_year}–Present`;
      if (proj.end_year) return `Until ${proj.end_year}`;
      return "Dates undisclosed";
    };

    const renderProjectCard = (proj, showFacultyButtons = true) => {
      const members = proj.faculty_members || [];
      const keywords = proj.keywords || [];
      const isTitleOnly = proj.detail_level === "title_only" || !proj.scope_text;

      return `
        <div class="hs-subcard" style="background: #ffffff;">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 8px; margin-bottom: 8px;">
            <div style="display: flex; flex-wrap: wrap; gap: 6px; align-items: center;">
              <span class="badge badge-code">${esc(proj.project_id)}</span>
              <span class="badge badge-info">${esc(proj.department)} • ${esc(proj.area_name)}</span>
              ${proj.role ? `<span class="badge badge-verified">Role: ${esc(proj.role)}</span>` : ""}
              <span class="badge ${isTitleOnly ? "badge-draft" : "badge-verified"}">
                ${isTitleOnly ? "Title-Only Record" : "Full Scope"}
              </span>
              ${proj.amount_suspect ? `<span class="badge badge-draft">Amount Flagged for Review</span>` : ""}
              ${proj.legibility === "partial" ? `<span class="badge badge-draft">Partial Source Legibility</span>` : ""}
            </div>
            <span style="font-size: 0.85rem; font-weight: 700; color: var(--color-primary);">
              ${esc(formatGrant(proj))} • ${esc(formatDuration(proj))}
            </span>
          </div>

          <h4 style="font-size: 1.02rem; color: var(--text-primary); margin-bottom: 6px;">${esc(proj.title)}</h4>

          <div style="font-size: 0.85rem; color: var(--text-secondary); margin-bottom: 8px;">
            <strong>Funding Agency:</strong> ${esc(proj.funding_agency)}
            ${proj.source_id ? ` &nbsp;|&nbsp; <strong>Source:</strong> <code>${esc(proj.source_id)}</code>` : ""}
            ${proj.source_confidence ? ` (${esc(proj.source_confidence)})` : ""}
          </div>

          ${proj.scope_text
            ? `<p style="font-size: 0.9rem; color: var(--text-primary); line-height: 1.55; margin-bottom: 10px;">${esc(proj.scope_text)}</p>`
            : `<p style="font-size: 0.85rem; color: var(--text-muted); font-style: italic; margin-bottom: 10px;">Detailed scope text is not recorded in the institutional archive for this project (title-only entry).</p>`
          }

          ${proj.alt_value ? `<div class="alert alert-warning" style="padding: 8px 12px; margin-bottom: 10px; font-size: 0.82rem;"><strong>Alternate Source Note:</strong> ${esc(proj.alt_value)}</div>` : ""}

          ${showFacultyButtons && members.length ? `
            <div style="display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 8px;">
              <strong style="font-size: 0.82rem; color: var(--text-secondary);">Faculty Investigator(s):</strong>
              ${members.map(m => m.is_person
                ? `<button type="button" class="btn btn-secondary btn-sm btn-open-prof" data-fac-id="${esc(m.faculty_id)}">${esc(m.name)} (${esc(m.role)})</button>`
                : `<span class="hs-chip">${esc(m.name)} (${esc(m.role)})</span>`
              ).join("")}
            </div>
          ` : ""}

          ${keywords.length ? `
            <div style="display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px;">
              ${keywords.map(k => `<span class="hs-chip"># ${esc(k)}</span>`).join("")}
            </div>
          ` : ""}
        </div>
      `;
    };

    const renderIndexedPaperCard = (paper) => {
      const doiHref = safeHref(paper.doi_url);
      const skills = paper.skills || [];
      return `
        <div class="hs-subcard" style="background: #ffffff;">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 8px; margin-bottom: 8px;">
            <div style="display: flex; flex-wrap: wrap; gap: 6px; align-items: center;">
              <span class="badge badge-code">${esc(paper.paper_id)}</span>
              <span class="badge badge-info">${esc(paper.department)} • ${esc(paper.year)}</span>
              <span class="badge ${paper.open_access ? "badge-verified" : "badge-draft"}">
                ${paper.open_access ? `Open Access (${esc(paper.licence || "OA")})` : "Publisher Copyright (Abstract Only)"}
              </span>
            </div>
            <button type="button" class="btn btn-primary btn-sm btn-open-paper" data-paper-id="${esc(paper.paper_id)}">
              Open Guided Reader & Quiz →
            </button>
          </div>

          <h4 style="font-size: 1.02rem; color: var(--text-primary); margin-bottom: 6px;">${esc(paper.title)}</h4>
          <div style="font-size: 0.85rem; color: var(--text-secondary); margin-bottom: 8px;">
            <strong>Authors:</strong> ${esc(paper.authors)} &nbsp;|&nbsp;
            <strong>Venue:</strong> ${esc(paper.venue)}
            ${doiHref ? ` &nbsp;|&nbsp; <a href="${esc(doiHref)}" target="_blank" rel="noopener noreferrer" style="color: var(--color-accent); font-weight: 600;">DOI / Publisher Link ↗</a>` : ""}
          </div>

          ${paper.abstract ? `<p style="font-size: 0.88rem; color: var(--text-secondary); line-height: 1.5; margin-bottom: 10px;">${esc(paper.abstract)}</p>` : ""}

          ${skills.length ? `
            <div style="display: flex; flex-wrap: wrap; gap: 6px;">
              ${skills.map(s => `<span class="hs-chip">Skill: ${esc(s.skill_name)} (Target ${esc(s.required_level)}%)</span>`).join("")}
            </div>
          ` : ""}
        </div>
      `;
    };

    const renderSelectedPubCard = (pub) => {
      const citStr = (pub.approx_citations !== null && pub.approx_citations !== undefined)
        ? `~${pub.approx_citations} citations${pub.citations_as_of ? ` (as of ${pub.citations_as_of})` : ""}`
        : "Citation count unavailable";
      return `
        <div class="hs-subcard" style="background: #ffffff;">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 8px; margin-bottom: 6px;">
            <div style="display: flex; flex-wrap: wrap; gap: 6px; align-items: center;">
              <span class="badge badge-code">${esc(pub.publication_id)}</span>
              <span class="badge badge-info">${esc(pub.year || "N/A")}</span>
              ${pub.selection_only ? `<span class="badge badge-draft">Faculty Selected Publication</span>` : ""}
            </div>
            <span style="font-size: 0.82rem; font-weight: 700; color: var(--text-secondary);">${esc(citStr)}</span>
          </div>
          <h4 style="font-size: 0.98rem; color: var(--text-primary); margin-bottom: 4px;">${esc(pub.title)}</h4>
          <div style="font-size: 0.84rem; color: var(--text-secondary);">
            <strong>Faculty:</strong> ${esc(pub.faculty_name)} &nbsp;|&nbsp;
            <strong>Journal / Venue:</strong> ${esc(pub.journal_or_venue || "Not specified")} &nbsp;|&nbsp;
            <strong>Source:</strong> <code>${esc(pub.source_id)}</code>
          </div>
        </div>
      `;
    };

    const openPaperReader = async (paperId) => {
      const readerPanel = document.getElementById("paper-reader-panel");
      if (!readerPanel) return;

      switchTab("papers");
      readerPanel.style.display = "block";
      readerPanel.innerHTML = `<div class="hs-detail-panel">Loading guided paper reader for ${esc(paperId)}...</div>`;
      readerPanel.scrollIntoView({ behavior: "smooth", block: "start" });

      try {
        const res = await fetch(`/api/higher-studies/papers/${encodeURIComponent(paperId)}`);
        if (!res.ok) throw new Error("Paper record not found.");
        const data = await res.json();
        const doiHref = safeHref(data.doi_url);

        readerPanel.innerHTML = `
          <div class="hs-detail-panel">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 14px; border-bottom: 1px solid var(--border-light); padding-bottom: 12px;">
              <div>
                <div style="display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px;">
                  <span class="badge badge-code">${esc(data.paper_id)}</span>
                  <span class="badge badge-info">${esc(data.department)} • ${esc(data.year)}</span>
                  <span class="badge ${data.open_access ? "badge-verified" : "badge-draft"}">
                    ${data.open_access ? `Open Access (${esc(data.licence || "CC-BY")})` : "Non-OA: Abstract & Metadata Only"}
                  </span>
                </div>
                <h2 style="margin-bottom: 4px;">${esc(data.title)}</h2>
                <div style="font-size: 0.9rem; color: var(--text-secondary);">
                  <strong>Authors:</strong> ${esc(data.authors)} &nbsp;|&nbsp; <strong>Venue:</strong> ${esc(data.venue)}
                  ${doiHref ? ` &nbsp;|&nbsp; <a href="${esc(doiHref)}" target="_blank" rel="noopener noreferrer" style="color: var(--color-accent); font-weight: 700;">Open Publisher / DOI ↗</a>` : ""}
                </div>
              </div>
              <button type="button" id="btn-close-paper-reader" class="btn btn-secondary btn-sm">✕ Close Reader</button>
            </div>

            <div style="margin-bottom: 18px;">
              <h3 style="font-size: 1rem; color: var(--color-primary); margin-bottom: 8px;">Abstract & Verified Excerpts</h3>
              ${(data.annotated_sections || []).map(sec => `
                <div class="hs-subcard" style="margin-bottom: 10px;">
                  ${sec.notice ? `<div class="alert alert-warning" style="padding: 8px 12px; margin-bottom: 8px;">${esc(sec.notice)}</div>` : ""}
                  <p style="font-size: 0.92rem; line-height: 1.55; margin-bottom: 6px;">${esc(sec.text_snippet)}</p>
                  <div style="font-size: 0.78rem; color: var(--text-muted);"><strong>Citation:</strong> ${esc(sec.citation)}</div>
                </div>
              `).join("")}
            </div>

            <div class="grid-2" style="margin-bottom: 18px;">
              <div class="hs-subcard">
                <h3 style="font-size: 0.98rem; color: var(--color-primary); margin-bottom: 8px;">Key Technical Glossary</h3>
                ${(data.glossary || []).map(g => `
                  <div style="margin-bottom: 8px; font-size: 0.86rem;">
                    <strong>${esc(g.term)}:</strong> <span style="color: var(--text-secondary);">${esc(g.definition)}</span>
                  </div>
                `).join("")}
              </div>

              <div class="hs-subcard">
                <h3 style="font-size: 0.98rem; color: var(--color-primary); margin-bottom: 8px;">Mapped Prerequisite Skills</h3>
                <div style="display: flex; flex-wrap: wrap; gap: 8px;">
                  ${(data.required_skills || []).length
                    ? data.required_skills.map(s => `<span class="badge badge-info">${esc(s.skill_name)} (Lvl ${esc(s.required_level)})</span>`).join("")
                    : `<span style="color: var(--text-muted); font-size: 0.85rem;">No explicit skill prerequisites recorded.</span>`
                  }
                </div>
              </div>
            </div>

            <div class="hs-subcard" style="background: #f8fafc;">
              <h3 style="font-size: 1rem; color: var(--color-primary); margin-bottom: 10px;">Paper Comprehension Check-in</h3>
              <form id="paper-quiz-form">
                ${(data.comprehension_quiz || []).map((q, qIdx) => `
                  <div style="margin-bottom: 14px;">
                    <div style="font-weight: 600; font-size: 0.92rem; margin-bottom: 6px;">Q${qIdx + 1}. ${esc(q.question)}</div>
                    <div style="display: flex; flex-direction: column; gap: 6px;">
                      ${(q.options || []).map((opt, oIdx) => `
                        <label style="display: flex; gap: 8px; align-items: center; font-size: 0.88rem; cursor: pointer;">
                          <input type="radio" name="pq_${esc(q.question_id)}" value="${esc(opt)}" ${oIdx === 0 ? "checked" : ""}>
                          <span>${esc(opt)}</span>
                        </label>
                      `).join("")}
                    </div>
                  </div>
                `).join("")}
                <button type="submit" class="btn btn-primary btn-sm">Verify Paper Comprehension</button>
              </form>
              <div id="paper-quiz-feedback" style="margin-top: 12px;"></div>
            </div>
          </div>
        `;

        document.getElementById("btn-close-paper-reader").onclick = () => {
          readerPanel.style.display = "none";
          readerPanel.innerHTML = "";
        };

        document.getElementById("paper-quiz-form").onsubmit = async (e) => {
          e.preventDefault();
          const answers = {};
          (data.comprehension_quiz || []).forEach(q => {
            const sel = document.querySelector(`input[name="pq_${q.question_id}"]:checked`);
            if (sel) answers[q.question_id] = sel.value;
          });
          const fbRes = await fetch(`/api/higher-studies/papers/${encodeURIComponent(paperId)}/quiz`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ student_id: studentId, answers })
          });
          const fb = await fbRes.json();
          const fbEl = document.getElementById("paper-quiz-feedback");
          fbEl.innerHTML = `
            <div class="alert ${fb.passed ? "alert-info" : "alert-warning"}" style="margin-bottom: 0;">
              <strong>${fb.passed ? "✓ Comprehension Verified" : "✕ Review Needed"}</strong>
              — Score: ${esc(fb.score)}% (${esc(fb.correct_count)}/${esc(fb.total_questions)}). ${esc(fb.feedback)}
            </div>
          `;
        };
      } catch (err) {
        readerPanel.innerHTML = `<div class="alert alert-danger">Failed to load paper details: ${esc(err.message)}</div>`;
      }
    };

    const openProfessorDetail = async (facultyId, autoGenerateApproach = false) => {
      const detailPanel = document.getElementById("professor-detail-panel");
      if (!detailPanel) return;

      switchTab("professors");
      detailPanel.style.display = "block";
      detailPanel.innerHTML = `<div class="hs-detail-panel">Loading professor projects & research papers for ${esc(facultyId)}...</div>`;
      detailPanel.scrollIntoView({ behavior: "smooth", block: "start" });

      try {
        const res = await fetch(`/api/higher-studies/professors/${encodeURIComponent(facultyId)}`);
        if (!res.ok) throw new Error("Professor record not found.");
        const data = await res.json();
        const prof = data.professor;
        const projects = data.projects || [];
        const consultancies = data.consultancies || [];
        const indexedPapers = data.indexed_papers || [];
        const selectedPubs = data.selected_publications || [];

        const profileHref = safeHref(prof.profile_url);
        const scholarHref = safeHref(prof.scholar_url);

        detailPanel.innerHTML = `
          <div class="hs-detail-panel">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px; border-bottom: 1px solid var(--border-light); padding-bottom: 14px; margin-bottom: 16px;">
              <div>
                <div style="display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px;">
                  <span class="badge badge-code">${esc(prof.faculty_id)}</span>
                  <span class="badge badge-info">${esc(prof.department)} • ${esc(prof.designation)}</span>
                  <span class="badge ${prof.takes_ug_students === "yes" ? "badge-verified" : "badge-draft"}">
                    UG Mentorship: ${esc(prof.takes_ug_students)}
                  </span>
                  ${prof.google_scholar_citations !== null && prof.google_scholar_citations !== undefined
                    ? `<span class="badge badge-info">Scholar Citations: ${esc(prof.google_scholar_citations)}</span>` : ""}
                </div>
                <h2 style="margin-bottom: 4px;">${esc(prof.name)}</h2>
                <div style="font-size: 0.9rem; color: var(--text-secondary);">
                  <strong>Lab:</strong> ${esc(prof.lab_name || "Department Research Facility")}
                  ${prof.email_public ? ` &nbsp;|&nbsp; <strong>Email:</strong> <code>${esc(prof.email_public)}</code>` : ""}
                  ${profileHref ? ` &nbsp;|&nbsp; <a href="${esc(profileHref)}" target="_blank" rel="noopener noreferrer" style="color: var(--color-accent); font-weight: 600;">Faculty Profile ↗</a>` : ""}
                  ${scholarHref ? ` &nbsp;|&nbsp; <a href="${esc(scholarHref)}" target="_blank" rel="noopener noreferrer" style="color: var(--color-accent); font-weight: 600;">Scholar Profile ↗</a>` : ""}
                </div>
              </div>
              <div style="display: flex; gap: 8px; flex-wrap: wrap;">
                <button type="button" id="btn-gen-approach" class="btn btn-primary btn-sm">✉ Prepare Approach Email & CV Draft</button>
                <button type="button" id="btn-close-prof-detail" class="btn btn-secondary btn-sm">✕ Close</button>
              </div>
            </div>

            <!-- Research Areas -->
            <div style="margin-bottom: 20px;">
              <h3 style="font-size: 1rem; color: var(--color-primary); margin-bottom: 8px;">Research Focus Areas</h3>
              ${prof.main_research_areas_summary
                ? `<p style="font-size: 0.9rem; color: var(--text-secondary); margin-bottom: 8px;">${esc(prof.main_research_areas_summary)}</p>` : ""}
              <div class="grid-2" style="gap: 10px;">
                ${(prof.research_areas || []).length
                  ? prof.research_areas.map(a => `
                    <div class="hs-subcard" style="padding: 10px 12px;">
                      <strong style="font-size: 0.9rem; color: var(--color-primary);">${esc(a.name)}</strong>
                      <div style="font-size: 0.82rem; color: var(--text-secondary); margin-top: 2px;">${esc(a.description)}</div>
                    </div>
                  `).join("")
                  : `<div style="font-size: 0.88rem; color: var(--text-muted);">Core departmental research specialization.</div>`
                }
              </div>
            </div>

            <!-- Approach Package Output Container -->
            <div id="prof-approach-container" style="margin-bottom: 20px;"></div>

            <!-- Sponsored & Funded Research Projects -->
            <div style="margin-bottom: 22px;">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                <h3 style="font-size: 1.05rem; color: var(--color-primary);">
                  Sponsored Research Projects (${projects.length})
                </h3>
                <span style="font-size: 0.85rem; font-weight: 700; color: var(--text-secondary);">
                  Disclosed Grant Total: ₹${Number(prof.total_grant_lakhs || 0).toFixed(2)} Lakhs
                </span>
              </div>
              ${projects.length
                ? `<div style="display: flex; flex-direction: column; gap: 12px;">${projects.map(p => renderProjectCard(p, false)).join("")}</div>`
                : `<div class="hs-subcard" style="color: var(--text-muted);">No sponsored research projects recorded for this faculty member in the current seed database.</div>`
              }
            </div>

            <!-- Consultancy Engagements -->
            ${consultancies.length ? `
              <div style="margin-bottom: 22px;">
                <h3 style="font-size: 1.05rem; color: var(--color-primary); margin-bottom: 10px;">
                  Industry Consultancy Engagements (${consultancies.length})
                </h3>
                <div style="display: flex; flex-direction: column; gap: 10px;">
                  ${consultancies.map(c => `
                    <div class="hs-subcard">
                      <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px;">
                        <div>
                          <span class="badge badge-code">${esc(c.engagement_id)}</span>
                          <strong style="margin-left: 6px;">Client: ${esc(c.client)}</strong>
                        </div>
                        <span style="font-size: 0.85rem; font-weight: 700; color: var(--color-primary);">
                          ${esc(c.amount_raw || (c.amount_lakhs ? `₹${c.amount_lakhs} Lakhs` : "Amount undisclosed"))} • ${esc(c.duration_years || "Duration undisclosed")}
                        </span>
                      </div>
                      <div style="font-size: 0.8rem; color: var(--text-muted); margin-top: 4px;">Source: <code>${esc(c.source_id)}</code></div>
                    </div>
                  `).join("")}
                </div>
              </div>
            ` : ""}

            <!-- Indexed Library Papers -->
            <div style="margin-bottom: 22px;">
              <h3 style="font-size: 1.05rem; color: var(--color-primary); margin-bottom: 10px;">
                Indexed Library Research Papers (${indexedPapers.length})
              </h3>
              ${indexedPapers.length
                ? `<div style="display: flex; flex-direction: column; gap: 12px;">${indexedPapers.map(pa => renderIndexedPaperCard(pa)).join("")}</div>`
                : `<div class="hs-subcard" style="color: var(--text-muted);">No papers in the 120-paper indexed library matched this faculty member's author signature. ${selectedPubs.length ? "See selected faculty publications below." : "Browse the Research Papers tab to explore all department papers."}</div>`
              }
            </div>

            <!-- Selected Faculty Publications -->
            ${selectedPubs.length ? `
              <div>
                <h3 style="font-size: 1.05rem; color: var(--color-primary); margin-bottom: 10px;">
                  Selected Faculty Publications (${selectedPubs.length})
                </h3>
                <div style="display: flex; flex-direction: column; gap: 10px;">
                  ${selectedPubs.map(pub => renderSelectedPubCard(pub)).join("")}
                </div>
              </div>
            ` : ""}
          </div>
        `;

        document.getElementById("btn-close-prof-detail").onclick = () => {
          detailPanel.style.display = "none";
          detailPanel.innerHTML = "";
        };

        detailPanel.querySelectorAll(".btn-open-paper").forEach(btn => {
          btn.onclick = () => openPaperReader(btn.getAttribute("data-paper-id"));
        });

        const loadApproachDraft = async () => {
          const appEl = document.getElementById("prof-approach-container");
          if (!appEl) return;
          appEl.innerHTML = `<div class="hs-subcard">Generating grounded approach package...</div>`;
          try {
            const aRes = await fetch("/api/higher-studies/approach", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ student_id: studentId, faculty_id: facultyId, available_hours_weekly: 12.0 })
            });
            const draft = await aRes.json();
            appEl.innerHTML = `
              <div class="hs-subcard" style="border-color: var(--color-accent); background: #f8fafc;">
                <div class="alert alert-warning" style="margin-bottom: 12px;">
                  <strong>Strict Rule:</strong> EBuddy NEVER sends emails or contacts professors on your behalf. Edit and personalize this draft before sending from your official IIT BBS email.
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                  <h4 style="color: var(--color-primary);">Editable Approach Email Draft</h4>
                  <button type="button" id="btn-copy-email-draft" class="btn btn-secondary btn-sm">📋 Copy Draft</button>
                </div>
                <textarea id="approach-email-textarea" class="hs-textarea">${esc(draft.draft_email)}</textarea>
                <div class="grid-2" style="margin-top: 14px; gap: 14px;">
                  <div>
                    <h4 style="font-size: 0.92rem; color: var(--color-primary); margin-bottom: 6px;">Grounded CV Bullets</h4>
                    <ul style="padding-left: 18px; font-size: 0.85rem; color: var(--text-secondary); line-height: 1.55;">
                      ${(draft.cv_bullets || []).map(b => `<li>${esc(b)}</li>`).join("")}
                    </ul>
                  </div>
                  <div>
                    <h4 style="font-size: 0.92rem; color: var(--color-primary); margin-bottom: 6px;">5 Likely Faculty Discussion Questions</h4>
                    <ol style="padding-left: 18px; font-size: 0.85rem; color: var(--text-secondary); line-height: 1.55;">
                      ${(draft.interview_questions || []).map(q => `<li>${esc(q)}</li>`).join("")}
                    </ol>
                  </div>
                </div>
              </div>
            `;
            document.getElementById("btn-copy-email-draft").onclick = async () => {
              const ta = document.getElementById("approach-email-textarea");
              if (navigator.clipboard && ta) {
                await navigator.clipboard.writeText(ta.value);
                alert("Email draft copied to clipboard.");
              }
            };
          } catch (err) {
            appEl.innerHTML = `<div class="alert alert-danger">Error generating approach draft: ${esc(err.message)}</div>`;
          }
        };

        document.getElementById("btn-gen-approach").onclick = loadApproachDraft;
        if (autoGenerateApproach) {
          loadApproachDraft();
        }
      } catch (err) {
        detailPanel.innerHTML = `<div class="alert alert-danger">Error loading professor details: ${esc(err.message)}</div>`;
      }
    };

    const loadProfessors = async () => {
      const q = document.getElementById("prof-search")?.value || "";
      const dept = document.getElementById("prof-dept")?.value || "ALL";
      const areaId = document.getElementById("prof-area")?.value || "";
      const takesUg = document.getElementById("prof-ug")?.value || "";
      const rank = document.getElementById("prof-rank-toggle")?.checked || false;
      const countEl = document.getElementById("prof-count-label");

      const params = new URLSearchParams();
      if (dept && dept !== "ALL") params.set("department", dept);
      if (areaId) params.set("area_id", areaId);
      if (q.trim()) params.set("query", q.trim());
      if (takesUg) params.set("takes_ug", takesUg);
      params.set("student_id", studentId);
      params.set("rank", rank ? "true" : "false");

      try {
        const res = await fetch(`/api/higher-studies/professors?${params.toString()}`);
        const data = await res.json();
        const profs = data.professors || [];
        if (countEl) countEl.textContent = `Showing ${profs.length} verified professor(s)`;

        if (!profs.length) {
          profListEl.innerHTML = `<div class="card" style="grid-column: 1 / -1; text-align: center; color: var(--text-muted);">No professors matched the selected filters. Try clearing search terms or switching department to All.</div>`;
          return;
        }

        profListEl.innerHTML = profs.map(p => `
          <div class="card" style="margin-bottom: 0; display: flex; flex-direction: column; justify-content: space-between;">
            <div>
              <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; margin-bottom: 8px;">
                <div style="display: flex; flex-wrap: wrap; gap: 6px;">
                  <span class="badge badge-info">${esc(p.department)}</span>
                  <span class="badge ${p.takes_ug_students === "yes" ? "badge-verified" : "badge-draft"}">
                    UG: ${esc(p.takes_ug_students)}
                  </span>
                </div>
                ${p.match_score !== undefined ? `<span class="badge badge-verified">Skill Fit: ${(p.match_score * 100).toFixed(0)}%</span>` : ""}
              </div>

              <h3 style="font-size: 1.12rem; color: var(--color-primary); margin-bottom: 3px;">${esc(p.name)}</h3>
              <div style="font-size: 0.85rem; color: var(--text-secondary); margin-bottom: 10px;">
                ${esc(p.designation)} • ${esc(p.lab_name || "Department Research Lab")}
              </div>

              <div style="display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px;">
                ${(p.research_areas || []).map(a => `<span class="hs-chip">${esc(a.name)}</span>`).join("")}
              </div>

              <div style="font-size: 0.85rem; color: var(--text-primary); background: var(--bg-subtle); padding: 10px 12px; border-radius: var(--radius-sm); margin-bottom: 10px;">
                <strong>Projects:</strong> ${esc(p.project_count)}
                ${p.total_grant_lakhs > 0 ? ` (₹${Number(p.total_grant_lakhs).toFixed(1)} L)` : ""}
                &nbsp;|&nbsp;
                <strong>Papers & Pubs:</strong> ${esc(p.total_papers_and_pubs)}
                ${p.consultancy_count > 0 ? ` &nbsp;|&nbsp; <strong>Consultancy:</strong> ${esc(p.consultancy_count)}` : ""}
              </div>

              ${(p.top_keywords || []).length ? `
                <div style="display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 12px;">
                  ${p.top_keywords.slice(0, 4).map(k => `<span class="hs-chip"># ${esc(k)}</span>`).join("")}
                </div>
              ` : ""}
            </div>

            <div style="display: flex; gap: 8px; flex-wrap: wrap; padding-top: 10px; border-top: 1px solid var(--border-light);">
              <button type="button" class="btn btn-primary btn-sm btn-view-prof" data-fac-id="${esc(p.faculty_id)}">
                View Projects & Papers →
              </button>
              <button type="button" class="btn btn-secondary btn-sm btn-approach-prof" data-fac-id="${esc(p.faculty_id)}">
                ✉ Approach Draft
              </button>
            </div>
          </div>
        `).join("");

        profListEl.querySelectorAll(".btn-view-prof").forEach(btn => {
          btn.onclick = () => openProfessorDetail(btn.getAttribute("data-fac-id"), false);
        });
        profListEl.querySelectorAll(".btn-approach-prof").forEach(btn => {
          btn.onclick = () => openProfessorDetail(btn.getAttribute("data-fac-id"), true);
        });
      } catch (err) {
        profListEl.innerHTML = `<div class="alert alert-danger" style="grid-column: 1 / -1;">Error loading professors: ${esc(err.message)}</div>`;
      }
    };

    const loadProjects = async () => {
      const container = document.getElementById("projects-list");
      const countEl = document.getElementById("proj-count-label");
      if (!container) return;

      const q = document.getElementById("proj-search")?.value || "";
      const dept = document.getElementById("proj-dept")?.value || "ALL";
      const areaId = document.getElementById("proj-area")?.value || "";
      const mode = document.getElementById("proj-detail-filter")?.value || "all";

      const params = new URLSearchParams();
      if (dept && dept !== "ALL") params.set("department", dept);
      if (areaId) params.set("area_id", areaId);
      if (q.trim()) params.set("query", q.trim());
      if (mode === "funded") params.set("funded_only", "true");
      if (mode === "full" || mode === "title_only") params.set("detail_level", mode);
      params.set("limit", "150");

      try {
        const res = await fetch(`/api/higher-studies/projects?${params.toString()}`);
        const data = await res.json();
        const projects = data.projects || [];
        if (countEl) countEl.textContent = `Showing ${projects.length} of ${data.total || projects.length} research project(s)`;

        if (!projects.length) {
          container.innerHTML = `<div class="card" style="text-align: center; color: var(--text-muted);">No research projects matched the selected filters.</div>`;
          return;
        }

        container.innerHTML = projects.map(p => renderProjectCard(p, true)).join("");
        container.querySelectorAll(".btn-open-prof").forEach(btn => {
          btn.onclick = () => openProfessorDetail(btn.getAttribute("data-fac-id"), false);
        });
      } catch (err) {
        container.innerHTML = `<div class="alert alert-danger">Error loading projects: ${esc(err.message)}</div>`;
      }
    };

    const loadPapers = async () => {
      const container = document.getElementById("papers-list");
      const countEl = document.getElementById("paper-count-label");
      if (!container) return;

      const q = document.getElementById("paper-search")?.value || "";
      const dept = document.getElementById("paper-dept")?.value || "ALL";
      const access = document.getElementById("paper-access")?.value || "all";

      const params = new URLSearchParams();
      if (dept && dept !== "ALL") params.set("department", dept);
      if (q.trim()) params.set("query", q.trim());
      if (access === "oa") params.set("open_access_only", "true");
      if (access === "indexed") params.set("include_publications", "false");
      params.set("limit", "120");

      try {
        const res = await fetch(`/api/higher-studies/papers?${params.toString()}`);
        const data = await res.json();
        const indexed = data.indexed_papers || [];
        const pubs = data.selected_publications || [];

        if (countEl) {
          countEl.textContent = `Showing ${indexed.length} indexed library paper(s) and ${pubs.length} selected faculty publication(s)`;
        }

        if (!indexed.length && !pubs.length) {
          container.innerHTML = `<div class="card" style="text-align: center; color: var(--text-muted);">No research papers matched your search.</div>`;
          return;
        }

        let html = "";
        if (indexed.length) {
          html += `<h3 style="color: var(--color-primary);">Indexed Research Papers (${data.total_indexed_papers})</h3>`;
          html += indexed.map(p => renderIndexedPaperCard(p)).join("");
        }
        if (pubs.length) {
          html += `<h3 style="color: var(--color-primary); margin-top: 12px;">Selected Faculty Publications (${data.total_selected_publications})</h3>`;
          html += pubs.map(pub => renderSelectedPubCard(pub)).join("");
        }
        container.innerHTML = html;

        container.querySelectorAll(".btn-open-paper").forEach(btn => {
          btn.onclick = () => openPaperReader(btn.getAttribute("data-paper-id"));
        });
      } catch (err) {
        container.innerHTML = `<div class="alert alert-danger">Error loading papers: ${esc(err.message)}</div>`;
      }
    };

    const renderPathways = async () => {
      const container = document.getElementById("pathways-content");
      if (!container || !overviewData) return;

      let readiness = null;
      try {
        const rRes = await fetch(`/api/higher-studies/readiness/${encodeURIComponent(studentId)}`);
        readiness = await rRes.json();
      } catch (_) {}

      const goals = overviewData.higher_studies_goals || [];
      const pathways = overviewData.pathways_and_fellowships || [];

      container.innerHTML = `
        <div class="grid-2" style="margin-bottom: 20px;">
          <!-- Higher Studies Goals -->
          <div class="card" style="margin-bottom: 0;">
            <h2>Higher Studies Degree & Research Tracks</h2>
            <p style="font-size: 0.9rem; color: var(--text-secondary); margin-bottom: 14px;">
              Set a Higher Studies goal to align your semester roadmap with research electives, diagnostics, and lab readiness.
            </p>
            <div style="display: flex; flex-direction: column; gap: 12px;">
              ${goals.map(g => `
                <div class="hs-subcard">
                  <div style="display: flex; gap: 6px; margin-bottom: 6px;">
                    <span class="badge badge-code">${esc(g.goal_id)}</span>
                    <span class="badge badge-info">${esc(g.category)}</span>
                  </div>
                  <h4 style="color: var(--color-primary); margin-bottom: 4px;">${esc(g.name)}</h4>
                  <p style="font-size: 0.85rem; color: var(--text-secondary); margin-bottom: 10px;">${esc(g.description)}</p>
                  <button type="button" class="btn btn-primary btn-sm btn-activate-hs-goal" data-goal-id="${esc(g.goal_id)}">
                    Build Roadmap for This Goal →
                  </button>
                </div>
              `).join("")}
            </div>
          </div>

          <!-- Readiness Gate -->
          <div class="card" style="margin-bottom: 0;">
            <h2>Research Lab Readiness Gate</h2>
            <p style="font-size: 0.9rem; color: var(--text-secondary); margin-bottom: 14px;">
              Objective readiness criteria before approaching faculty (never passes on self-declaration alone).
            </p>
            ${readiness ? `
              <div class="alert ${readiness.passed ? "alert-info" : "alert-warning"}" style="margin-bottom: 12px;">
                <strong>Status: ${readiness.passed ? "✓ READY FOR FACULTY OUTREACH" : "⏳ PREPARATION IN PROGRESS"}</strong>
              </div>
              <div style="display: flex; flex-direction: column; gap: 8px; font-size: 0.88rem;">
                <div class="hs-subcard">
                  <strong>1. Tested Foundation Skills (>= 75%):</strong>
                  <span class="badge ${readiness.foundation_skills_met ? "badge-verified" : "badge-draft"}">${readiness.foundation_skills_met ? "Met" : "Pending"}</span>
                </div>
                <div class="hs-subcard">
                  <strong>2. Research Taster Tasks (2 required >= 60%):</strong>
                  <span>${esc(readiness.taster_tasks_completed)} / 2 completed</span>
                </div>
                <div class="hs-subcard">
                  <strong>3. Guided Paper Summary Quiz (1 required >= 60%):</strong>
                  <span>Best score: ${esc(readiness.paper_summary_score)}%</span>
                </div>
              </div>
              <ul style="margin-top: 12px; padding-left: 18px; font-size: 0.84rem; color: var(--text-secondary);">
                ${(readiness.reasons || []).map(r => `<li>${esc(r)}</li>`).join("")}
              </ul>
            ` : `<div class="hs-subcard">Readiness data unavailable.</div>`}
          </div>
        </div>

        ${pathways.map(block => `
          <div class="card">
            <h2>${esc(block.category)}</h2>
            ${block.opportunities ? `
              <div class="grid-2" style="gap: 14px;">
                ${block.opportunities.map(op => {
                  const opHref = safeHref(op.official_url);
                  return `
                    <div class="hs-subcard">
                      <h4 style="color: var(--color-primary); margin-bottom: 6px;">${esc(op.name)}</h4>
                      <div style="font-size: 0.85rem; color: var(--text-secondary); line-height: 1.55;">
                        <div><strong>Organizer:</strong> ${esc(op.organizer)}</div>
                        <div><strong>Eligibility:</strong> ${esc(op.eligibility)}</div>
                        <div><strong>Duration:</strong> ${esc(op.duration)}</div>
                        <div><strong>Stipend & Support:</strong> ${esc(op.stipend_and_support)}</div>
                        <div><strong>Application Window:</strong> ${esc(op.application_window)}</div>
                        ${opHref ? `<div style="margin-top: 6px;"><a href="${esc(opHref)}" target="_blank" rel="noopener noreferrer" style="color: var(--color-accent); font-weight: 600;">Official Portal ↗</a></div>` : ""}
                      </div>
                    </div>
                  `;
                }).join("")}
              </div>
            ` : ""}
            ${block.milestones ? `
              <div style="display: flex; flex-direction: column; gap: 10px;">
                ${block.milestones.map(m => `
                  <div class="hs-subcard">
                    <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
                      <strong style="color: var(--color-primary);">${esc(m.pathway)}</strong>
                      <span class="badge badge-info">${esc(m.target_timing)}</span>
                    </div>
                    <p style="font-size: 0.88rem; color: var(--text-secondary); margin-top: 4px;">${esc(m.purpose)}</p>
                  </div>
                `).join("")}
              </div>
            ` : ""}
          </div>
        `).join("")}
      `;

      container.querySelectorAll(".btn-activate-hs-goal").forEach(btn => {
        btn.onclick = async () => {
          const gid = btn.getAttribute("data-goal-id");
          btn.disabled = true;
          btn.textContent = "Generating Roadmap...";
          try {
            const genRes = await fetch("/api/roadmap/generate", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ student_id: studentId, goal_id: gid })
            });
            if (!genRes.ok) throw new Error("Failed to generate roadmap.");
            window.location.href = "/roadmap";
          } catch (err) {
            alert("Error: " + err.message);
            btn.disabled = false;
            btn.textContent = "Build Roadmap for This Goal →";
          }
        };
      });
    };

    // Debounce helper for search inputs
    const debounce = (fn, ms = 220) => {
      let t = null;
      return (...args) => {
        clearTimeout(t);
        t = setTimeout(() => fn(...args), ms);
      };
    };

    try {
      const ovRes = await fetch(`/api/higher-studies/overview?student_id=${encodeURIComponent(studentId)}`);
      overviewData = await ovRes.json();

      const st = overviewData.student || {};
      const stats = overviewData.stats || {};
      const stuBadge = document.getElementById("hs-student-badge");
      if (stuBadge) {
        stuBadge.innerHTML = `
          <span class="badge badge-info" style="font-size: 0.85rem; padding: 6px 12px;">
            ${esc(st.name || studentId)} • ${esc(st.department || "EE")} (Sem ${esc(st.current_semester || 1)}, CGPA ${esc(st.cgpa || "N/A")})
          </span>
        `;
      }

      kpiGrid.innerHTML = `
        <div class="card kpi-card">
          <div class="kpi-label">Verified Professors</div>
          <div class="kpi-value">${esc(stats.total_faculty || 0)}</div>
          <div class="kpi-sub">${esc(stats.dept_faculty || 0)} in your dept (${esc(st.department || "EE")})</div>
        </div>
        <div class="card kpi-card">
          <div class="kpi-label">Research Projects</div>
          <div class="kpi-value">${esc(stats.total_projects || 0)}</div>
          <div class="kpi-sub">${esc(stats.dept_projects || 0)} in ${esc(st.department || "EE")} • ${esc(stats.total_consultancies || 0)} consultancies</div>
        </div>
        <div class="card kpi-card">
          <div class="kpi-label">Research Papers & Pubs</div>
          <div class="kpi-value">${esc((stats.total_indexed_papers || 0) + (stats.total_selected_publications || 0))}</div>
          <div class="kpi-sub">${esc(stats.total_indexed_papers || 0)} indexed + ${esc(stats.total_selected_publications || 0)} selected pubs</div>
        </div>
        <div class="card kpi-card">
          <div class="kpi-label">Open-Access Full Text</div>
          <div class="kpi-value">${esc(stats.open_access_papers || 0)}</div>
          <div class="kpi-sub">Guided reader & quizzes ready</div>
        </div>
      `;

      // Populate area dropdowns & set default department to student's department
      const dept = st.department || "EE";
      const profDeptSel = document.getElementById("prof-dept");
      const projDeptSel = document.getElementById("proj-dept");
      const paperDeptSel = document.getElementById("paper-dept");
      if (profDeptSel) profDeptSel.value = dept;
      if (projDeptSel) projDeptSel.value = dept;
      if (paperDeptSel) paperDeptSel.value = dept;

      const populateAreaSelect = (selectEl, areas, selectedDept, defaultLabel) => {
        if (!selectEl) return;
        const prev = selectEl.value;
        selectEl.innerHTML = `<option value="">${esc(defaultLabel)}</option>`;
        (areas || []).forEach(a => {
          if (selectedDept && selectedDept !== "ALL" && a.department && a.department !== selectedDept) return;
          const opt = document.createElement("option");
          opt.value = a.area_id;
          opt.textContent = selectedDept === "ALL" && a.department ? `[${a.department}] ${a.name}` : a.name;
          if (a.area_id === prev) opt.selected = true;
          selectEl.appendChild(opt);
        });
      };

      const profAreaSel = document.getElementById("prof-area");
      const projAreaSel = document.getElementById("proj-area");
      populateAreaSelect(profAreaSel, overviewData.granular_research_areas, dept, "All Research Areas");
      populateAreaSelect(projAreaSel, overviewData.project_research_areas, dept, "All Project Areas");

      // Bind filter listeners
      document.getElementById("prof-search")?.addEventListener("input", debounce(loadProfessors));
      document.getElementById("prof-dept")?.addEventListener("change", (e) => {
        populateAreaSelect(profAreaSel, overviewData.granular_research_areas, e.target.value, "All Research Areas");
        if (profAreaSel) profAreaSel.value = "";
        loadProfessors();
      });
      document.getElementById("prof-area")?.addEventListener("change", loadProfessors);
      document.getElementById("prof-ug")?.addEventListener("change", loadProfessors);
      document.getElementById("prof-rank-toggle")?.addEventListener("change", loadProfessors);

      document.getElementById("proj-search")?.addEventListener("input", debounce(loadProjects));
      document.getElementById("proj-dept")?.addEventListener("change", (e) => {
        populateAreaSelect(projAreaSel, overviewData.project_research_areas, e.target.value, "All Project Areas");
        if (projAreaSel) projAreaSel.value = "";
        loadProjects();
      });
      document.getElementById("proj-area")?.addEventListener("change", loadProjects);
      document.getElementById("proj-detail-filter")?.addEventListener("change", loadProjects);

      document.getElementById("paper-search")?.addEventListener("input", debounce(loadPapers));
      document.getElementById("paper-dept")?.addEventListener("change", loadPapers);
      document.getElementById("paper-access")?.addEventListener("change", loadPapers);

      loadProfessors();
    } catch (err) {
      profListEl.innerHTML = `<div class="alert alert-danger" style="grid-column: 1 / -1;">Error initializing Higher Studies explorer: ${esc(err.message)}</div>`;
    }
  }
};

// Initialize on DOM load
document.addEventListener("DOMContentLoaded", () => {
  EBuddy.initNavbar();
});
