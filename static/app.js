const CONFIG = window.APP_CONFIG || {};
const READ_ONLY = Boolean(window.READ_ONLY);
const state = {
  activeTab: "dashboard",
  selectedIds: {},
  records: {},
  students: [],
  searchTimers: {},
  modalCallback: null,
};

function escapeHtml(val) {
  if (val === null || val === undefined) return "";
  return String(val)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatCurrency(num) {
  const value = Number(num || 0);
  return "₹" + value.toLocaleString("en-IN", { minimumFractionDigits: 0, maximumFractionDigits: 2 });
}

function showToast(message, type = "success") {
  const container = document.getElementById("toastContainer");
  const toast = document.createElement("div");
  toast.className = `toast ${type === "error" ? "error" : ""}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3400);
}

function toggleSidebar(open) {
  document.getElementById("sidebar").classList.toggle("open", open);
  document.getElementById("sidebarBackdrop").classList.toggle("open", open);
}

function openModal(title, message, onConfirm, confirmLabel = "Confirm") {
  document.getElementById("modalTitle").textContent = title;
  document.getElementById("modalMessage").textContent = message;
  const btn = document.getElementById("modalConfirmBtn");
  btn.textContent = confirmLabel;
  state.modalCallback = onConfirm;
  btn.onclick = () => {
    const cb = state.modalCallback;
    closeModal();
    if (cb) cb();
  };
  document.getElementById("confirmModal").classList.remove("hidden");
}

function closeModal() {
  document.getElementById("confirmModal").classList.add("hidden");
  state.modalCallback = null;
}

async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

function switchTab(tab) {
  state.activeTab = tab;
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tab);
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("active", panel.id === `tab-${tab}`);
  });

  if (tab === "dashboard") {
    document.getElementById("pageTitle").textContent = "Dashboard";
    document.getElementById("pageSubtitle").textContent = "School overview & live records";
    refreshDashboard();
  } else {
    const cfg = CONFIG[tab];
    document.getElementById("pageTitle").textContent = READ_ONLY ? cfg.label : `${cfg.label} Management`;
    document.getElementById("pageSubtitle").textContent = READ_ONLY
      ? `Browse and search ${cfg.label.toLowerCase()} records (view-only)`
      : `Add, update, search, or delete ${cfg.label.toLowerCase()} records`;
    loadRecords(tab);
  }
  toggleSidebar(false);
}

function refreshCurrentView() {
  refreshDashboard();
  if (state.activeTab !== "dashboard") {
    loadRecords(state.activeTab);
  }
  showToast("Data refreshed");
}

async function loadStudentsDropdown() {
  try {
    const list = await apiFetch("/api/students-list");
    state.students = list;
    document.querySelectorAll('select[name="student_id"]').forEach((select) => {
      const currentValue = select.value;
      select.innerHTML = `<option value="">Select a student...</option>`;
      list.forEach((s) => {
        const opt = document.createElement("option");
        opt.value = s.student_id;
        opt.textContent = `#${s.student_id} — ${s.name} (Class ${s.class || "-"}-${s.section || "-"})`;
        select.appendChild(opt);
      });
      if (currentValue) select.value = currentValue;
    });
  } catch (err) {
    console.error("Failed to load students dropdown:", err);
  }
}

async function refreshDashboard() {
  try {
    const data = await apiFetch("/api/dashboard");
    Object.entries(data.counts).forEach(([key, count]) => {
      const cardEl = document.getElementById(`count-${key}`);
      const badgeEl = document.getElementById(`badge-${key}`);
      if (cardEl) cardEl.textContent = count;
      if (badgeEl) badgeEl.textContent = count;
    });

    // Attendance breakdown
    const att = data.attendance;
    document.getElementById("attRatePill").textContent = `${att.rate}% Present/Late`;
    const attContainer = document.getElementById("attendanceBreakdown");
    if (att.total === 0) {
      attContainer.innerHTML = `<p class="muted">No attendance records yet.</p>`;
    } else {
      attContainer.innerHTML = ["Present", "Late", "Absent"]
        .map((status) => {
          const count = att.breakdown[status] || 0;
          const pct = Math.round((count / att.total) * 100);
          return `
            <div class="metric-row">
              <span>${status}</span>
              <strong>${count} (${pct}%)</strong>
            </div>
            <div class="progress-track">
              <div class="progress-fill fill-${status.toLowerCase()}" style="width:${pct}%"></div>
            </div>
          `;
        })
        .join("");
    }

    // Fee summary
    const fees = data.fees;
    document.getElementById("feeRatePill").textContent = `${fees.collected_rate}% Paid`;
    const feeContainer = document.getElementById("feeSummary");
    if (fees.total === 0) {
      feeContainer.innerHTML = `<p class="muted">No fee records yet.</p>`;
    } else {
      feeContainer.innerHTML = ["Paid", "Partial", "Pending"]
        .map((status) => {
          const entry = fees.breakdown[status] || { total: 0, count: 0 };
          const pct = Math.round((entry.total / fees.total) * 100);
          return `
            <div class="metric-row">
              <span>${status} (${entry.count})</span>
              <strong>${formatCurrency(entry.total)}</strong>
            </div>
            <div class="progress-track">
              <div class="progress-fill fill-${status.toLowerCase()}" style="width:${pct}%"></div>
            </div>
          `;
        })
        .join("");
    }

    // Recent exams
    document.getElementById("avgExamScore").textContent = `${data.examinations.average_pct}%`;
    const examsBody = document.getElementById("recentExamsBody");
    const recent = data.examinations.recent || [];
    if (recent.length === 0) {
      examsBody.innerHTML = `<tr><td colspan="6" class="empty-cell">No examination results recorded yet.</td></tr>`;
    } else {
      examsBody.innerHTML = recent
        .map((e) => {
          const pct = e.total_marks > 0 ? Math.round((e.marks_obtained / e.total_marks) * 100) : 0;
          const pillClass = pct >= 80 ? "pill-success" : pct >= 60 ? "pill-info" : "pill-warning";
          return `
            <tr onclick="switchTab('examinations')">
              <td><strong>${escapeHtml(e.student_name || `Student #${e.student_id}`)}</strong></td>
              <td>${escapeHtml(e.exam_name)}</td>
              <td>${escapeHtml(e.subject)}</td>
              <td>${escapeHtml(e.marks_obtained)} / ${escapeHtml(e.total_marks)}</td>
              <td><span class="pill ${pillClass}">${pct}%</span></td>
              <td>${escapeHtml(e.exam_date)}</td>
            </tr>
          `;
        })
        .join("");
    }
  } catch (err) {
    showToast(err.message, "error");
  }
}

function statusPill(value) {
  const v = String(value || "");
  const map = {
    Present: "pill-success",
    Paid: "pill-success",
    Late: "pill-warning",
    Partial: "pill-warning",
    Absent: "pill-danger",
    Pending: "pill-danger",
  };
  return `<span class="pill ${map[v] || "pill-info"}">${escapeHtml(v)}</span>`;
}

function formatCell(entity, field, row) {
  const val = row[field.name];
  if (field.type === "student_select") {
    const name = row.student_name || "Unknown";
    return `<strong>${escapeHtml(name)}</strong><span class="sub-id">ID #${escapeHtml(val)}</span>`;
  }
  if (field.name === "status" || field.name === "payment_status") {
    return statusPill(val);
  }
  if (entity === "fees" && field.name === "amount") {
    return `<strong>${formatCurrency(val)}</strong>`;
  }
  return escapeHtml(val);
}

async function loadRecords(entity) {
  const cfg = CONFIG[entity];
  const query = (document.getElementById(`search-${entity}`)?.value || "").trim();
  const tbody = document.getElementById(`tbody-${entity}`);
  try {
    const url = query
      ? `/api/records/${entity}?q=${encodeURIComponent(query)}`
      : `/api/records/${entity}`;
    const data = await apiFetch(url);
    state.records[entity] = data.records || [];

    const colSpan = cfg.fields.length + (READ_ONLY ? 1 : 2) + (entity === "examinations" ? 1 : 0);
    if (state.records[entity].length === 0) {
      tbody.innerHTML = `<tr><td colspan="${colSpan}" class="empty-cell">${
        query
          ? "No matching records found."
          : READ_ONLY
            ? "No records available."
            : "No records yet. Use the form above to add one."
      }</td></tr>`;
      return;
    }

    const selectedId = state.selectedIds[entity];
    tbody.innerHTML = state.records[entity]
      .map((row) => {
        const pk = row[cfg.pk];
        const cells = cfg.fields.map((f) => `<td>${formatCell(entity, f, row)}</td>`).join("");
        let extra = "";
        if (entity === "examinations") {
          const pct = row.total_marks > 0 ? Math.round((row.marks_obtained / row.total_marks) * 100) : 0;
          const pillClass = pct >= 80 ? "pill-success" : pct >= 60 ? "pill-info" : "pill-warning";
          extra = `<td><span class="pill ${pillClass}">${pct}%</span></td>`;
        }
        if (READ_ONLY) {
          return `
            <tr>
              <td><strong>#${escapeHtml(pk)}</strong></td>
              ${cells}
              ${extra}
            </tr>
          `;
        }
        return `
          <tr class="${selectedId == pk ? "selected" : ""}" onclick="selectRecord('${entity}', ${pk})">
            <td><strong>#${escapeHtml(pk)}</strong></td>
            ${cells}
            ${extra}
            <td class="actions-col" onclick="event.stopPropagation()">
              <div class="row-actions">
                <button class="icon-action edit" onclick="selectRecord('${entity}', ${pk})">Edit</button>
                <button class="icon-action delete" onclick="confirmDelete('${entity}', ${pk})">Delete</button>
              </div>
            </td>
          </tr>
        `;
      })
      .join("");
  } catch (err) {
    showToast(err.message, "error");
  }
}

function debouncedSearch(entity) {
  clearTimeout(state.searchTimers[entity]);
  state.searchTimers[entity] = setTimeout(() => loadRecords(entity), 220);
}

function showAll(entity) {
  const input = document.getElementById(`search-${entity}`);
  if (input) input.value = "";
  loadRecords(entity);
}

function selectRecord(entity, id) {
  if (READ_ONLY) return;
  const cfg = CONFIG[entity];
  const row = (state.records[entity] || []).find((r) => r[cfg.pk] == id);
  if (!row) return;

  state.selectedIds[entity] = id;
  cfg.fields.forEach((f) => {
    const el = document.getElementById(`${entity}-${f.name}`);
    if (el) el.value = row[f.name] ?? "";
  });

  document.getElementById(`form-title-${entity}`).textContent = `Edit ${cfg.singular}`;
  const badge = document.getElementById(`edit-badge-${entity}`);
  badge.textContent = `Editing ID #${id}`;
  badge.classList.remove("hidden");
  document.getElementById(`submit-btn-${entity}`).textContent = "Update Record";
  document.getElementById(`submit-btn-${entity}`).className = "btn btn-primary";
  document.getElementById(`delete-btn-${entity}`).classList.remove("hidden");

  document.querySelectorAll(`#tbody-${entity} tr`).forEach((tr) => tr.classList.remove("selected"));
  loadRecords(entity);

  const formCard = document.getElementById(`form-${entity}`);
  if (formCard) formCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function clearForm(entity) {
  const cfg = CONFIG[entity];
  const form = document.getElementById(`form-${entity}`);
  if (form) form.reset();
  state.selectedIds[entity] = null;

  document.getElementById(`form-title-${entity}`).textContent = `Add New ${cfg.singular}`;
  document.getElementById(`edit-badge-${entity}`).classList.add("hidden");
  const submitBtn = document.getElementById(`submit-btn-${entity}`);
  submitBtn.textContent = "Add Record";
  submitBtn.className = "btn btn-emerald";
  document.getElementById(`delete-btn-${entity}`).classList.add("hidden");

  document.querySelectorAll(`#tbody-${entity} tr`).forEach((tr) => tr.classList.remove("selected"));
}

async function handleSubmit(event, entity) {
  event.preventDefault();
  if (READ_ONLY) return;
  const cfg = CONFIG[entity];
  const payload = {};
  cfg.fields.forEach((f) => {
    const el = document.getElementById(`${entity}-${f.name}`);
    payload[f.name] = el ? el.value.trim() : "";
  });

  const selectedId = state.selectedIds[entity];
  try {
    let result;
    if (selectedId) {
      result = await apiFetch(`/api/records/${entity}/${selectedId}`, {
        method: "PUT",
        body: JSON.stringify(payload),
      });
    } else {
      result = await apiFetch(`/api/records/${entity}`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
    }
    showToast(result.message);
    clearForm(entity);
    await Promise.all([
      loadRecords(entity),
      refreshDashboard(),
      entity === "students" ? loadStudentsDropdown() : Promise.resolve(),
    ]);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function promptDeleteSelected(entity) {
  const id = state.selectedIds[entity];
  if (!id) return;
  confirmDelete(entity, id);
}

function confirmDelete(entity, id) {
  if (READ_ONLY) return;
  const cfg = CONFIG[entity];
  const extraNote =
    entity === "students"
      ? " Linked attendance, fee, and exam records for this student will also be removed."
      : "";
  openModal(
    `Delete ${cfg.singular} #${id}`,
    `Are you sure you want to delete this record?${extraNote}`,
    async () => {
      try {
        const result = await apiFetch(`/api/records/${entity}/${id}`, { method: "DELETE" });
        showToast(result.message);
        if (state.selectedIds[entity] == id) clearForm(entity);
        await Promise.all([
          loadRecords(entity),
          refreshDashboard(),
          entity === "students" ? loadStudentsDropdown() : Promise.resolve(),
        ]);
      } catch (err) {
        showToast(err.message, "error");
      }
    },
    "Delete"
  );
}

function confirmResetDemo() {
  if (READ_ONLY) return;
  openModal(
    "Reset Demo Data",
    "This replaces all current records with the original sample school dataset. Continue?",
    async () => {
      try {
        const result = await apiFetch("/api/reset-demo", { method: "POST" });
        showToast(result.message);
        Object.keys(CONFIG).forEach((entity) => clearForm(entity));
        await Promise.all([loadStudentsDropdown(), refreshDashboard()]);
        if (state.activeTab !== "dashboard") {
          loadRecords(state.activeTab);
        }
      } catch (err) {
        showToast(err.message, "error");
      }
    },
    "Reset Data"
  );
}

document.addEventListener("DOMContentLoaded", async () => {
  await Promise.all([loadStudentsDropdown(), refreshDashboard()]);
});
