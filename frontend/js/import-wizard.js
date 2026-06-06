const WASTE_CSV_COLUMNS = [
  'id', 'created_at', 'updated_at', 'is_deleted', 'deleted_at',
  'reference_number', 'waste_type', 'quantity', 'unit', 'waste_source',
  'disposal_method', 'collection_location', 'collection_date', 'province',
  'municipality', 'ward', 'disposal_site', 'recorded_by', 'notes',
];

const PENDING_STATUS_BADGES = {
  awaiting_approval: 'warning',
  validation_failed: 'danger',
  approved_for_import: 'info',
  rejected: 'secondary',
  imported_successfully: 'success',
  imported: 'success',
  import_failed: 'danger',
};

function statusBadge(status, label) {
  const cls = PENDING_STATUS_BADGES[status] || 'light';
  return `<span class="badge bg-${cls}">${label || status}</span>`;
}

async function fetchPendingImports(status = '') {
  const q = status ? `?status=${status}` : '';
  return apiFetch(`/import/pending/${q}`);
}

async function fetchPendingPreview(id, page = 1) {
  return apiFetch(`/import/pending/${id}/preview/?page=${page}&page_size=50`);
}

async function approvePendingImport(id, approvalRemarks = '') {
  return apiFetch(`/import/pending/${id}/approve/`, {
    method: 'POST',
    body: JSON.stringify({ approval_remarks: approvalRemarks }),
  });
}

async function executePendingImport(id, importRemarks = '') {
  return apiFetch(`/import/pending/${id}/execute/`, {
    method: 'POST',
    body: JSON.stringify({ import_remarks: importRemarks }),
  });
}

async function rejectPendingImport(id, rejectionRemarks = '') {
  return apiFetch(`/import/pending/${id}/reject/`, {
    method: 'POST',
    body: JSON.stringify({ rejection_remarks: rejectionRemarks }),
  });
}

function issueBadge(issue) {
  const map = { error: 'danger', warning: 'warning', info: 'info' };
  return `<span class="badge bg-${map[issue.severity] || 'secondary'} me-1">${issue.message}</span>`;
}

function renderPreviewModal(preview, pendingId, onClose) {
  const existing = document.getElementById('csvPreviewModal');
  if (existing) existing.remove();

  const summary = preview.summary || {};
  const rows = preview.rows || [];
  const modal = document.createElement('div');
  modal.id = 'csvPreviewModal';
  modal.className = 'modal fade show d-block';
  modal.style.background = 'rgba(0,0,0,0.5)';
  modal.innerHTML = `
    <div class="modal-dialog modal-xl modal-dialog-scrollable">
      <div class="modal-content">
        <div class="modal-header">
          <h5 class="modal-title">Preview: ${preview.filename || 'CSV'}</h5>
          <button type="button" class="btn-close" data-close-preview></button>
        </div>
        <div class="modal-body">
          ${!preview.valid ? `
            <div class="alert alert-danger">Structure validation failed.
              ${preview.missing_columns?.length ? `Missing: ${preview.missing_columns.join(', ')}` : ''}
            </div>
          ` : `
            <div class="row g-2 mb-3">
              <div class="col-md-3"><div class="border rounded p-2 small"><strong>Rows</strong><br>${summary.total_rows ?? 0}</div></div>
              <div class="col-md-3"><div class="border rounded p-2 small"><strong>Insert</strong><br>${summary.insert_count ?? 0}</div></div>
              <div class="col-md-3"><div class="border rounded p-2 small"><strong>Update</strong><br>${summary.update_count ?? 0}</div></div>
              <div class="col-md-3"><div class="border rounded p-2 small"><strong>Errors / Warnings</strong><br>${summary.rows_with_errors ?? 0} / ${summary.rows_with_warnings ?? 0}</div></div>
            </div>
            <p class="small text-muted mb-2">
              Review checks: duplicate reference numbers, province/municipality/ward, waste type,
              disposal method, collection date, incomplete or suspicious records.
              ${summary.can_approve === false ? '<span class="text-danger fw-semibold">Blocking errors must be fixed before approval.</span>' : ''}
            </p>
            <div class="table-responsive" style="max-height: 400px;">
              <table class="table table-sm table-bordered">
                <thead class="table-light sticky-top">
                  <tr>
                    <th>#</th><th>Action</th><th>Ref</th><th>Waste type</th><th>Qty</th>
                    <th>Province</th><th>Collection</th><th>Review</th>
                  </tr>
                </thead>
                <tbody>
                  ${rows.map((r) => `
                    <tr class="${r.has_errors ? 'table-danger' : r.is_suspicious ? 'table-warning' : ''}">
                      <td>${r.row_number}</td>
                      <td><span class="badge bg-secondary">${r.action}</span></td>
                      <td>${r.data?.reference_number || '—'}</td>
                      <td>${r.data?.waste_type || '—'}</td>
                      <td>${r.data?.quantity || '—'}</td>
                      <td>${r.data?.province || '—'}</td>
                      <td>${r.data?.collection_date || '—'}</td>
                      <td class="small">${(r.issues || []).map(issueBadge).join('') || '—'}</td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
            ${preview.total_pages > 1 ? `
              <div class="d-flex justify-content-between align-items-center mt-2">
                <button class="btn btn-sm btn-outline-secondary" data-preview-page="${Math.max(1, preview.page - 1)}" ${preview.page <= 1 ? 'disabled' : ''}>Previous</button>
                <span class="small">Page ${preview.page} of ${preview.total_pages}</span>
                <button class="btn btn-sm btn-outline-secondary" data-preview-page="${Math.min(preview.total_pages, preview.page + 1)}" ${preview.page >= preview.total_pages ? 'disabled' : ''}>Next</button>
              </div>
            ` : ''}
          `}
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" data-close-preview>Close</button>
        </div>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  const close = () => {
    modal.remove();
    if (onClose) onClose();
  };
  modal.querySelectorAll('[data-close-preview]').forEach((b) => b.addEventListener('click', close));
  modal.addEventListener('click', (e) => { if (e.target === modal) close(); });

  modal.querySelectorAll('[data-preview-page]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const page = parseInt(btn.dataset.previewPage, 10);
      const next = await fetchPendingPreview(pendingId, page);
      close();
      renderPreviewModal({ ...next, filename: preview.filename }, pendingId, onClose);
    });
  });
}

function renderCompletionDetail(p) {
  if (p.status !== 'imported_successfully' && p.status !== 'imported') return '';
  return `
    <tr class="pending-detail-${p.id}">
      <td colspan="6" class="small bg-light">
        <strong>Import completed</strong><br>
        Approved by: ${p.approved_by_name || '—'} on ${p.approved_at ? new Date(p.approved_at).toLocaleString() : '—'}<br>
        Imported: ${p.records_imported ?? 0} new, ${p.records_updated ?? 0} updated,
        ${p.records_skipped ?? 0} skipped, ${p.records_failed ?? 0} failed<br>
        ${p.approval_remarks ? `Approval remarks: ${p.approval_remarks}<br>` : ''}
        ${p.import_remarks ? `Import remarks: ${p.import_remarks}` : ''}
      </td>
    </tr>
  `;
}

async function renderImportPage(container) {
  let modules = [];
  try {
    modules = await fetchImportModules();
  } catch {
    modules = [
      { id: 'waste-records', formats: ['csv', 'xlsx'], approval_required: true },
      { id: 'permits', formats: ['csv', 'xlsx'] },
      { id: 'complaints', formats: ['csv', 'xlsx'] },
      { id: 'illegal-dumping', formats: ['csv', 'xlsx'] },
      { id: 'projects', formats: ['csv', 'xlsx'] },
      { id: 'contractors', formats: ['csv', 'xlsx'] },
    ];
  }

  container.innerHTML = `
    <h2 class="h4 mb-3">Data Import Wizard</h2>
    <div class="card shadow-sm mb-4">
      <div class="card-body">
        <p class="text-muted mb-0">
          <strong>Waste records:</strong> Upload → validate → preview &amp; review → approve →
          import into database → <em>Imported Successfully</em>.
          Records match on <code>reference_number</code> (insert or update).
        </p>
      </div>
    </div>
    <div class="card shadow-sm mb-4">
      <div class="card-body">
        <h3 class="h6">Steps 1–3: Upload file</h3>
        <div class="row g-3">
          <div class="col-md-4">
            <label class="form-label">Module</label>
            <select id="importModule" class="form-select">
              ${modules.map((m) => `<option value="${m.id}">${m.id}</option>`).join('')}
            </select>
          </div>
          <div class="col-md-4">
            <label class="form-label">Template format</label>
            <select id="importFormat" class="form-select">
              <option value="csv">CSV</option>
              <option value="xlsx">Excel</option>
            </select>
          </div>
          <div class="col-md-4 d-flex align-items-end">
            <button id="downloadTemplate" class="btn btn-outline-success w-100">Download template</button>
          </div>
          <div class="col-12">
            <label class="form-label">Upload file</label>
            <input type="file" id="importFile" class="form-control" accept=".csv,.xlsx" />
          </div>
          <div class="col-12" id="wasteColumnsHint" class="d-none">
            <div class="alert alert-info small mb-0">
              <strong>Required CSV columns:</strong> ${WASTE_CSV_COLUMNS.join(', ')}
            </div>
          </div>
          <div class="col-12">
            <button id="runImport" class="btn btn-success">Submit CSV for approval</button>
          </div>
        </div>
        <pre id="importResult" class="mt-3 p-3 bg-light rounded small d-none"></pre>
      </div>
    </div>
    <div class="card shadow-sm" id="pendingImportsCard">
      <div class="card-header d-flex justify-content-between align-items-center flex-wrap gap-2">
        <span class="fw-semibold">Steps 4–8: Review &amp; approve waste record imports</span>
        <select id="pendingFilter" class="form-select form-select-sm w-auto">
          <option value="">All statuses</option>
          <option value="awaiting_approval">Awaiting Approval</option>
          <option value="approved_for_import">Approved for Import</option>
          <option value="validation_failed">Validation Failed</option>
          <option value="imported_successfully">Imported Successfully</option>
          <option value="import_failed">Import Failed</option>
          <option value="rejected">Rejected</option>
        </select>
      </div>
      <div class="card-body p-0">
        <div id="pendingImportsList" class="p-3 text-muted small">Loading…</div>
      </div>
    </div>
  `;

  const moduleSelect = container.querySelector('#importModule');
  const wasteHint = container.querySelector('#wasteColumnsHint');
  const formatSelect = container.querySelector('#importFormat');

  function syncModuleUi() {
    const isWaste = moduleSelect.value === 'waste-records';
    wasteHint?.classList.toggle('d-none', !isWaste);
    formatSelect.querySelector('option[value="xlsx"]').disabled = isWaste;
    if (isWaste && formatSelect.value === 'xlsx') formatSelect.value = 'csv';
    container.querySelector('#importFile').accept = isWaste ? '.csv' : '.csv,.xlsx';
    container.querySelector('#runImport').textContent = isWaste
      ? 'Submit CSV for approval'
      : 'Import data';
  }

  moduleSelect.addEventListener('change', syncModuleUi);
  syncModuleUi();

  async function openPreview(id, filename) {
    try {
      const preview = await fetchPendingPreview(id, 1);
      renderPreviewModal({ ...preview, filename }, id);
    } catch (err) {
      alert(err.message);
    }
  }

  async function loadPendingList() {
    const listEl = container.querySelector('#pendingImportsList');
    const status = container.querySelector('#pendingFilter').value;
    listEl.innerHTML = '<span class="text-muted">Loading…</span>';
    try {
      const items = await fetchPendingImports(status);
      if (!items.length) {
        listEl.innerHTML = '<p class="text-muted mb-0">No imports found.</p>';
        return;
      }
      listEl.innerHTML = `
        <div class="table-responsive">
          <table class="table table-sm table-hover mb-0">
            <thead class="table-light">
              <tr>
                <th>File</th><th>Status</th><th>Rows</th><th>Uploaded</th><th>By</th><th></th>
              </tr>
            </thead>
            <tbody>
              ${items.map((p) => `
                <tr>
                  <td>${p.original_filename}</td>
                  <td>${statusBadge(p.status, p.status_display)}</td>
                  <td>${p.row_count}</td>
                  <td class="small">${new Date(p.created_at).toLocaleString()}</td>
                  <td class="small">${p.uploaded_by_name || '—'}</td>
                  <td class="text-end text-nowrap">
                    ${['awaiting_approval', 'approved_for_import'].includes(p.status) ? `
                      <button class="btn btn-sm btn-outline-primary me-1 btn-preview-pending" data-id="${p.id}" data-name="${p.original_filename}">Preview</button>
                    ` : ''}
                    ${p.status === 'awaiting_approval' ? `
                      <button class="btn btn-sm btn-success me-1 btn-approve-pending" data-id="${p.id}">Approve</button>
                      <button class="btn btn-sm btn-outline-danger btn-reject-pending" data-id="${p.id}">Reject</button>
                    ` : ''}
                    ${p.status === 'approved_for_import' ? `
                      <button class="btn btn-sm btn-primary me-1 btn-execute-pending" data-id="${p.id}">Run import</button>
                      <button class="btn btn-sm btn-outline-danger btn-reject-pending" data-id="${p.id}">Reject</button>
                    ` : ''}
                    ${p.missing_columns?.length ? `<button class="btn btn-sm btn-link btn-show-errors" data-id="${p.id}">Details</button>` : ''}
                  </td>
                </tr>
                ${p.missing_columns?.length ? `
                  <tr class="d-none pending-detail-${p.id}"><td colspan="6" class="small text-danger">
                    Missing columns: ${p.missing_columns.join(', ')}
                  </td></tr>` : ''}
                ${p.rejection_remarks ? `
                  <tr class="d-none pending-detail-${p.id}"><td colspan="6" class="small">
                    Rejection remarks: ${p.rejection_remarks}
                  </td></tr>` : ''}
                ${renderCompletionDetail(p)}
              `).join('')}
            </tbody>
          </table>
        </div>
      `;

      listEl.querySelectorAll('.btn-show-errors').forEach((btn) => {
        btn.addEventListener('click', () => {
          listEl.querySelectorAll(`.pending-detail-${btn.dataset.id}`).forEach((row) => {
            row.classList.toggle('d-none');
          });
        });
      });

      listEl.querySelectorAll('.btn-preview-pending').forEach((btn) => {
        btn.addEventListener('click', () => openPreview(btn.dataset.id, btn.dataset.name));
      });

      listEl.querySelectorAll('.btn-approve-pending').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const id = btn.dataset.id;
          const remarks = prompt('Approval remarks (optional):') || '';
          if (!confirm('Approve this CSV for import? Data is not written until you click Run import.')) return;
          btn.disabled = true;
          try {
            await approvePendingImport(id, remarks);
            await loadPendingList();
          } catch (err) {
            alert(err.message);
            btn.disabled = false;
          }
        });
      });

      listEl.querySelectorAll('.btn-execute-pending').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const remarks = prompt('Import remarks (optional):') || '';
          if (!confirm('Import approved records into the database now?')) return;
          btn.disabled = true;
          try {
            await executePendingImport(btn.dataset.id, remarks);
            clearLookupCache();
            await loadPendingList();
          } catch (err) {
            alert(err.message);
            btn.disabled = false;
          }
        });
      });

      listEl.querySelectorAll('.btn-reject-pending').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const remarks = prompt('Rejection remarks (required for audit):') || '';
          if (!confirm('Reject this import? The CSV file is kept but no data will be imported.')) return;
          btn.disabled = true;
          try {
            await rejectPendingImport(btn.dataset.id, remarks);
            await loadPendingList();
          } catch (err) {
            alert(err.message);
            btn.disabled = false;
          }
        });
      });
    } catch (err) {
      listEl.innerHTML = `<div class="alert alert-warning mb-0">${err.message}</div>`;
    }
  }

  container.querySelector('#pendingFilter').addEventListener('change', loadPendingList);
  await loadPendingList();

  container.querySelector('#downloadTemplate').addEventListener('click', async () => {
    const mod = moduleSelect.value;
    const fmt = formatSelect.value;
    try {
      const blob = await apiDownload(`/import/${mod}/template/?format=${fmt}`);
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `${mod}_template.${fmt}`;
      a.click();
    } catch (err) {
      alert(err.message);
    }
  });

  container.querySelector('#runImport').addEventListener('click', async () => {
    const file = container.querySelector('#importFile').files[0];
    const mod = moduleSelect.value;
    const resultEl = container.querySelector('#importResult');
    if (!file) {
      alert('Select a file first.');
      return;
    }
    const fd = new FormData();
    fd.append('file', file);
    resultEl.classList.remove('d-none', 'text-danger');
    resultEl.textContent = mod === 'waste-records' ? 'Validating and submitting…' : 'Importing…';
    try {
      if (mod === 'waste-records') {
        const result = await apiUpload('/import/waste-records/submit/', fd);
        resultEl.textContent = JSON.stringify(result, null, 2);
        if (result.status === 'validation_failed') resultEl.classList.add('text-danger');
        await loadPendingList();
      } else {
        const result = await apiUpload(`/import/${mod}/upload/`, fd);
        resultEl.textContent = JSON.stringify(result, null, 2);
        clearLookupCache();
      }
    } catch (err) {
      resultEl.textContent = err.message;
      resultEl.classList.add('text-danger');
    }
  });
}
