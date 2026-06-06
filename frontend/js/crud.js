class CrudPage {
  constructor(moduleId, container) {
    this.moduleId = moduleId;
    this.config = MODULES[moduleId];
    this.container = container;
    this.page = 1;
    this.editingId = null;
    this.formMap = null;
  }

  async render() {
    if (!this.config) {
      this.container.innerHTML = '<p class="text-danger">Unknown module.</p>';
      return;
    }
    const readOnly = this.config.readOnly;
    this.container.innerHTML = `
      <div class="d-flex justify-content-between align-items-center mb-3">
        <h2 class="h4 mb-0">${this.config.title}</h2>
        ${readOnly ? '' : '<button class="btn btn-success btn-sm" data-action="create">+ New record</button>'}
      </div>
      <div class="table-responsive">
        <table class="table table-sm table-hover bg-white">
          <thead><tr id="crudHead"></tr></thead>
          <tbody id="crudBody"></tbody>
        </table>
      </div>
      <nav class="d-flex justify-content-between align-items-center mt-2">
        <button class="btn btn-outline-secondary btn-sm" data-action="prev" disabled>Previous</button>
        <span id="crudPageInfo" class="text-muted small"></span>
        <button class="btn btn-outline-secondary btn-sm" data-action="next" disabled>Next</button>
      </nav>
      <div class="modal fade" id="crudModal" tabindex="-1">
        <div class="modal-dialog modal-lg modal-dialog-scrollable">
          <div class="modal-content">
            <div class="modal-header">
              <h5 class="modal-title" id="crudModalTitle">Record</h5>
              <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <form id="crudForm" class="modal-body row g-2"></form>
            <div class="modal-footer">
              <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
              <button type="submit" form="crudForm" class="btn btn-success">Save</button>
            </div>
          </div>
        </div>
      </div>
    `;
    this.bindEvents();
    await this.loadList();
  }

  bindEvents() {
    const createBtn = this.container.querySelector('[data-action="create"]');
    if (createBtn) createBtn.addEventListener('click', () => this.openForm());
    this.container.querySelector('[data-action="prev"]').addEventListener('click', () => {
      if (this.page > 1) { this.page -= 1; this.loadList(); }
    });
    this.container.querySelector('[data-action="next"]').addEventListener('click', () => {
      this.page += 1; this.loadList();
    });
    this.container.querySelector('#crudForm').addEventListener('submit', (e) => {
      e.preventDefault();
      this.save();
    });
  }

  async loadList() {
    const body = this.container.querySelector('#crudBody');
    const head = this.container.querySelector('#crudHead');
    body.innerHTML = '<tr><td colspan="10" class="text-muted">Loading…</td></tr>';
    try {
      const data = await apiList(this.config.endpoint, this.page);
      const rows = data.results || [];
      head.innerHTML = [
        ...this.config.listColumns.map((c) => `<th>${c.label}</th>`),
        '<th></th>',
      ].join('');
      const readOnly = this.config.readOnly;
      body.innerHTML = rows.length ? rows.map((row) => `
        <tr>
          ${this.config.listColumns.map((c) => `<td>${this.formatCell(row[c.key], c.key, row)}</td>`).join('')}
          <td class="text-nowrap">
            ${this.renderRowActions(row, readOnly)}
          </td>
        </tr>
      `).join('') : '<tr><td colspan="10" class="text-muted">No records</td></tr>';

      body.querySelectorAll('[data-edit]').forEach((btn) => {
        btn.addEventListener('click', () => this.openForm(btn.dataset.edit));
      });
      body.querySelectorAll('[data-del]').forEach((btn) => {
        btn.addEventListener('click', () => this.remove(btn.dataset.del));
      });
      body.querySelectorAll('[data-approve]').forEach((btn) => {
        btn.addEventListener('click', () => this.reviewRecord(btn.dataset.approve, 'approve'));
      });
      body.querySelectorAll('[data-reject]').forEach((btn) => {
        btn.addEventListener('click', () => this.reviewRecord(btn.dataset.reject, 'reject'));
      });
      body.querySelectorAll('[data-revision]').forEach((btn) => {
        btn.addEventListener('click', () => this.reviewRecord(btn.dataset.revision, 'request-revision'));
      });

      this.container.querySelector('[data-action="prev"]').disabled = !data.previous;
      this.container.querySelector('[data-action="next"]').disabled = !data.next;
      this.container.querySelector('#crudPageInfo').textContent =
        `Page ${this.page} · ${data.count ?? rows.length} total`;
    } catch (err) {
      body.innerHTML = `<tr><td colspan="10" class="text-danger">${err.message}</td></tr>`;
    }
  }

  formatCell(v, key, row) {
    if (key === 'images' && Array.isArray(v)) {
      return v.length ? `${v.length} image(s)` : '—';
    }
    if (v === null || v === undefined) return '—';
    if (typeof v === 'boolean') return v ? 'Yes' : 'No';
    if (key === 'approval_status') {
      const labels = {
        pending_review: 'Pending Review',
        approved: 'Approved',
        rejected: 'Rejected',
        revision_requested: 'Revision Requested',
      };
      const cls = {
        pending_review: 'warning',
        approved: 'success',
        rejected: 'danger',
        revision_requested: 'info',
      };
      const label = labels[v] || v;
      const badge = cls[v] || 'secondary';
      return `<span class="badge bg-${badge}">${label}</span>`;
    }
    return String(v);
  }

  renderRowActions(row, readOnly) {
    const canDelete = !readOnly && userCanDeleteData();
    const editBtn = readOnly
      ? `<button class="btn btn-link btn-sm p-0" data-edit="${row.id}">View</button>`
      : `<button class="btn btn-link btn-sm p-0 me-2" data-edit="${row.id}">Edit</button>${
          canDelete
            ? `<button class="btn btn-link btn-sm p-0 text-danger me-2" data-del="${row.id}">Delete</button>`
            : ''
        }`;
    if (!this.config.approvalWorkflow || readOnly || !userCanApproveData()) return editBtn;
    const canReview = ['pending_review', 'revision_requested'].includes(row.approval_status);
    const reviewBtns = canReview
      ? `<button class="btn btn-success btn-sm py-0 px-1 me-1" data-approve="${row.id}">Approve</button>
         <button class="btn btn-outline-danger btn-sm py-0 px-1 me-1" data-reject="${row.id}">Reject</button>
         <button class="btn btn-outline-secondary btn-sm py-0 px-1" data-revision="${row.id}">Revision</button>`
      : '';
    return `${editBtn}${reviewBtns}`;
  }

  async reviewRecord(id, action) {
    const notes = window.prompt('Review notes (optional):', '') ?? '';
    try {
      await apiFetch(`${this.config.endpoint}${id}/${action}/`, {
        method: 'POST',
        body: JSON.stringify({ review_notes: notes }),
      });
      await this.loadList();
    } catch (err) {
      alert(err.message);
    }
  }

  async openForm(id = null) {
    this.editingId = id;
    const form = this.container.querySelector('#crudForm');
    const title = this.container.querySelector('#crudModalTitle');
    title.textContent = id ? 'Edit record' : 'New record';
    form.innerHTML = '';

    let record = {};
    if (id) {
      record = await apiFetch(`${this.config.endpoint}${id}/`);
    }

    const hasMap = this.config.fields.some((f) => f.map);
    if (hasMap) {
      form.innerHTML += '<div class="col-12"><div id="crudFormMap" class="crud-mini-map mb-2"></div></div>';
    }

    for (const field of this.config.fields) {
      const col = document.createElement('div');
      col.className = field.type === 'textarea' ? 'col-12' : 'col-md-6';
      const label = document.createElement('label');
      label.className = 'form-label small';
      label.textContent = field.label + (field.required ? ' *' : '');
      col.appendChild(label);

      let input;
      const val = record[field.name] ?? field.default ?? '';

      if (field.type === 'select') {
        input = document.createElement('select');
        input.className = 'form-select form-select-sm';
        input.name = field.name;
        input.innerHTML = '<option value="">—</option>';
        const opts = await optionsForField(field);
        opts.forEach((o) => {
          const opt = document.createElement('option');
          opt.value = o.value;
          opt.textContent = o.label;
          if (String(o.value) === String(val)) opt.selected = true;
          input.appendChild(opt);
        });
      } else if (field.type === 'template-select') {
        if (id) continue;
        input = document.createElement('select');
        input.className = 'form-select form-select-sm';
        input.name = field.name;
        input.innerHTML = '<option value="">— Select template —</option>';
        try {
          const templates = await apiFetch(field.templateSource);
          templates.forEach((t, idx) => {
            const opt = document.createElement('option');
            opt.value = String(idx);
            opt.textContent = `${t.name} (${t.category})`;
            opt.dataset.name = t.name;
            opt.dataset.category = t.category;
            input.appendChild(opt);
          });
        } catch {
          input.innerHTML = '<option value="">Templates unavailable</option>';
        }
      } else if (field.type === 'textarea') {
        input = document.createElement('textarea');
        input.className = 'form-control form-control-sm';
        input.rows = 3;
        input.value = val;
      } else if (field.type === 'checkbox') {
        input = document.createElement('input');
        input.type = 'checkbox';
        input.className = 'form-check-input';
        input.checked = val === true || val === 'true';
      } else if (field.type === 'file') {
        input = document.createElement('input');
        input.type = 'file';
        input.className = 'form-control form-control-sm';
      } else {
        input = document.createElement('input');
        input.type = field.type || 'text';
        input.className = 'form-control form-control-sm';
        if (field.step) input.step = field.step;
        if (field.min != null) input.min = field.min;
        if (field.max != null) input.max = field.max;
        input.value = val;
      }
      input.name = field.name;
      if (field.required) input.required = true;
      if (field.readOnly) {
        input.readOnly = true;
        input.classList.add('bg-light');
      }
      if (field.autoAssign && !id) {
        input.value = '';
        input.placeholder = field.autoAssignPlaceholder || 'Auto-numbered on save';
        input.disabled = true;
      } else if (field.autoAssign && id) {
        input.value = val;
        input.readOnly = true;
      }
      col.appendChild(input);
      if (field.autoAssignHint && (!id || field.name === 'code')) {
        const hint = document.createElement('div');
        hint.className = 'form-text text-muted';
        hint.textContent = id && val
          ? 'Code was auto-assigned when this record was created.'
          : field.autoAssignHint;
        col.appendChild(hint);
      }
      form.appendChild(col);

      if (field.autoCode && !id && !field.autoAssign) {
        try {
          const preview = await apiFetch(field.autoCode);
          input.value = preview.code || preview.reference_number || '';
        } catch {
          input.placeholder = 'Auto-generated on save';
        }
      }
    }

    this.wireAutoCodeFromFields(form, id);
    this.wireTemplateSelect(form, id);
    this.wireCategoryHazardous(form);

    const modal = bootstrap.Modal.getOrCreateInstance(this.container.querySelector('#crudModal'));
    modal.show();

    if (hasMap) {
      setTimeout(() => this.initFormMap(record), 300);
    }
  }

  wireAutoCodeFromFields(form, isEdit) {
    if (isEdit) return;
    this.config.fields
      .filter((f) => f.autoCodeFrom)
      .forEach((field) => {
        const target = form.querySelector(`[name="${field.name}"]`);
        const source = form.querySelector(`[name="${field.autoCodeFrom.sourceField}"]`);
        if (!target || !source) return;
        const refresh = async () => {
          if (!source.value) {
            target.value = '';
            target.placeholder = `Select ${field.autoCodeFrom.sourceField.replace('_', ' ')} first`;
            return;
          }
          try {
            const data = await apiFetch(
              `${field.autoCodeFrom.url}?${field.autoCodeFrom.sourceField}=${source.value}`,
            );
            target.value = data[field.autoCodeFrom.key || 'reference_number'] || '';
            target.placeholder = '';
          } catch {
            target.placeholder = 'Auto-generated on save';
          }
        };
        source.addEventListener('change', refresh);
        if (source.value) refresh();
      });
  }

  wireTemplateSelect(form, isEdit) {
    if (isEdit) return;
    const templateSelect = form.querySelector('[name="_template"]');
    if (!templateSelect) return;
    templateSelect.addEventListener('change', () => {
      const opt = templateSelect.options[templateSelect.selectedIndex];
      if (!opt?.dataset?.name) return;
      const nameInput = form.querySelector('[name="name"]');
      const categoryInput = form.querySelector('[name="category"]');
      if (nameInput) nameInput.value = opt.dataset.name;
      if (categoryInput) {
        categoryInput.value = opt.dataset.category;
        categoryInput.dispatchEvent(new Event('change'));
      }
    });
  }

  wireCategoryHazardous(form) {
    const categoryField = this.config.fields.find((f) => f.autoHazardous);
    if (!categoryField) return;
    const categoryInput = form.querySelector(`[name="${categoryField.name}"]`);
    const hazardousInput = form.querySelector('[name="is_hazardous"]');
    if (!categoryInput || !hazardousInput) return;
    const hazardousValues = new Set(['Hazardous Waste', 'Healthcare Waste']);
    const update = () => {
      hazardousInput.checked = hazardousValues.has(categoryInput.value);
    };
    categoryInput.addEventListener('change', update);
    update();
  }

  initFormMap(record) {
    const el = this.container.querySelector('#crudFormMap');
    if (!el || typeof L === 'undefined') return;
    if (this.formMap) { this.formMap.remove(); this.formMap = null; }
    const latInput = this.container.querySelector('[name="latitude"]');
    const lngInput = this.container.querySelector('[name="longitude"]');
    const lat = parseFloat(latInput?.value) || -19.0154;
    const lng = parseFloat(lngInput?.value) || 29.1549;
    this.formMap = L.map(el).setView([lat, lng], latInput?.value ? 14 : 6);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '© OpenStreetMap',
    }).addTo(this.formMap);
    let marker = L.marker([lat, lng], { draggable: true }).addTo(this.formMap);
    marker.on('dragend', () => {
      const p = marker.getLatLng();
      if (latInput) latInput.value = p.lat.toFixed(7);
      if (lngInput) lngInput.value = p.lng.toFixed(7);
    });
    this.formMap.on('click', (e) => {
      marker.setLatLng(e.latlng);
      if (latInput) latInput.value = e.latlng.lat.toFixed(7);
      if (lngInput) lngInput.value = e.latlng.lng.toFixed(7);
    });
    setTimeout(() => this.formMap.invalidateSize(), 200);
  }

  collectPayload() {
    const form = this.container.querySelector('#crudForm');
    const payload = {};
    this.config.fields.forEach((field) => {
      const el = form.querySelector(`[name="${field.name}"]`);
      if (!el) return;
      if (field.name.startsWith('_') || field.type === 'template-select') return;
      if (field.readOnly || field.autoCode || field.autoCodeFrom || field.autoAssign) return;
      if (field.type === 'checkbox') {
        payload[field.name] = el.checked;
      } else if (field.type === 'number') {
        payload[field.name] = el.value === '' ? null : Number(el.value);
      } else if (field.type === 'select' && field.source) {
        payload[field.name] = el.value === '' ? null : Number(el.value);
      } else {
        payload[field.name] = el.value;
      }
    });
    return payload;
  }

  async save() {
    const form = this.container.querySelector('#crudForm');
    const uploadFiles = this.config.fields
      .filter((field) => field.type === 'file')
      .map((field) => {
        const el = form.querySelector(`[name="${field.name}"]`);
        return el?.files?.[0] ? { field, file: el.files[0] } : null;
      })
      .filter(Boolean);

    try {
      const payload = this.collectPayload();
      let recordId = this.editingId;
      let saved;

      if (recordId) {
        saved = await apiFetch(`${this.config.endpoint}${recordId}/`, {
          method: 'PATCH',
          body: JSON.stringify(payload),
        });
      } else {
        saved = await apiFetch(this.config.endpoint, {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        recordId = saved?.id;
      }

      if (uploadFiles.length && recordId && this.config.imageUploadPath) {
        for (const { file } of uploadFiles) {
          const fd = new FormData();
          fd.append('image', file);
          await apiUpload(
            `${this.config.endpoint}${recordId}/${this.config.imageUploadPath}/`,
            fd,
          );
        }
      } else if (uploadFiles.length && recordId && !this.config.imageUploadPath) {
        const fd = new FormData();
        this.config.fields.forEach((field) => {
          const el = form.querySelector(`[name="${field.name}"]`);
          if (!el || field.type === 'file') return;
          if (field.type === 'checkbox') fd.append(field.name, el.checked);
          else if (el.value !== '') fd.append(field.name, el.value);
        });
        fd.append('file', uploadFiles[0].file);
        await apiUpload(`${this.config.endpoint}${recordId}/`, fd);
      }

      bootstrap.Modal.getInstance(this.container.querySelector('#crudModal')).hide();
      await this.loadList();
    } catch (err) {
      alert(err.message);
    }
  }

  async remove(id) {
    if (!confirm('Delete this record?')) return;
    try {
      await apiFetch(`${this.config.endpoint}${id}/`, { method: 'DELETE' });
      await this.loadList();
    } catch (err) {
      alert(err.message);
    }
  }
}
