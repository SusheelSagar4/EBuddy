/**
 * API Client for Personalised Learning Buddy (IIT Bhubaneswar)
 * Zero external CDN dependencies - standard browser Fetch API.
 */
class ApiClient {
  constructor(baseUrl = '') {
    this.baseUrl = baseUrl;
  }

  async _request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const headers = {
      'Content-Type': 'application/json',
      ...(options.headers || {})
    };
    try {
      const response = await fetch(url, { ...options, headers });
      if (!response.ok) {
        const errorBody = await response.json().catch(() => ({ detail: response.statusText }));
        throw new Error(errorBody.detail || `HTTP Error ${response.status}`);
      }
      return await response.json();
    } catch (err) {
      console.error(`API Request failed: ${endpoint}`, err);
      throw err;
    }
  }

  // Student Endpoints
  async onboard(studentData) {
    return this._request('/api/student/onboard', {
      method: 'POST',
      body: JSON.stringify(studentData)
    });
  }

  async getDiagnostic(studentId) {
    return this._request(`/api/student/${studentId}/diagnostic`);
  }

  async submitDiagnostic(studentId, submission) {
    return this._request(`/api/student/${studentId}/diagnostic`, {
      method: 'POST',
      body: JSON.stringify(submission)
    });
  }

  async getPlan(studentId) {
    return this._request(`/api/student/${studentId}/plan`);
  }

  async validatePlan(studentId, plan) {
    return this._request(`/api/student/${studentId}/plan/validate`, {
      method: 'POST',
      body: JSON.stringify(plan)
    });
  }

  async getLearn(studentId, skillId = null) {
    const q = skillId ? `?skill_id=${encodeURIComponent(skillId)}` : '';
    return this._request(`/api/student/${studentId}/learn${q}`);
  }

  async submitExercise(studentId, submission) {
    return this._request(`/api/student/${studentId}/learn/submit`, {
      method: 'POST',
      body: JSON.stringify(submission)
    });
  }

  async getProgress(studentId) {
    return this._request(`/api/student/${studentId}/progress`);
  }

  async chat(studentId, message) {
    return this._request(`/api/student/${studentId}/chat`, {
      method: 'POST',
      body: JSON.stringify({ message })
    });
  }

  // Simulation Endpoints
  async simulateQuiz(studentId, quizData) {
    return this._request(`/api/sim/${studentId}/quiz`, {
      method: 'POST',
      body: JSON.stringify(quizData)
    });
  }

  // Admin Endpoints
  async getPersonas() {
    return this._request('/api/admin/personas');
  }

  async getKbStats() {
    return this._request('/api/admin/kb-stats');
  }

  async getHealth() {
    return this._request('/health');
  }

  // Higher Studies, Professor Projects & Research Papers Endpoints
  async getHigherStudiesOverview(studentId) {
    return this._request(`/api/higher-studies/overview?student_id=${encodeURIComponent(studentId)}`);
  }

  async getHigherStudiesProfessors(params = {}) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && String(v) !== '') qs.set(k, v);
    });
    return this._request(`/api/higher-studies/professors?${qs.toString()}`);
  }

  async getHigherStudiesProfessorDetail(facultyId) {
    return this._request(`/api/higher-studies/professors/${encodeURIComponent(facultyId)}`);
  }

  async getHigherStudiesProjects(params = {}) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && String(v) !== '') qs.set(k, v);
    });
    return this._request(`/api/higher-studies/projects?${qs.toString()}`);
  }

  async getHigherStudiesPapers(params = {}) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && String(v) !== '') qs.set(k, v);
    });
    return this._request(`/api/higher-studies/papers?${qs.toString()}`);
  }

  async getHigherStudiesPaperDetail(paperId) {
    return this._request(`/api/higher-studies/papers/${encodeURIComponent(paperId)}`);
  }

  async submitHigherStudiesPaperQuiz(paperId, studentId, answers) {
    return this._request(`/api/higher-studies/papers/${encodeURIComponent(paperId)}/quiz`, {
      method: 'POST',
      body: JSON.stringify({ student_id: studentId, answers })
    });
  }

  async createHigherStudiesApproach(studentId, facultyId, availableHoursWeekly = 12.0) {
    return this._request('/api/higher-studies/approach', {
      method: 'POST',
      body: JSON.stringify({
        student_id: studentId,
        faculty_id: facultyId,
        available_hours_weekly: availableHoursWeekly
      })
    });
  }

  async getHigherStudiesReadiness(studentId, areaId = '') {
    const q = areaId ? `?area_id=${encodeURIComponent(areaId)}` : '';
    return this._request(`/api/higher-studies/readiness/${encodeURIComponent(studentId)}${q}`);
  }
}

export const api = new ApiClient();

