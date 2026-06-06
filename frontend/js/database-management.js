async function fetchDatabaseOverview() {
  return apiFetch('/database-management/overview/');
}

async function runDatabaseBackup() {
  return apiFetch('/database-management/backup/', { method: 'POST' });
}

function formatBytes(n) {
  if (!n) return '—';
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(2)} MB`;
}

function formatDate(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleString();
}

async function renderDatabaseManagementPage(container) {
  container.innerHTML = '<p class="text-muted">Loading database management…</p>';
  try {
    const data = await fetchDatabaseOverview();
    const { engine, summary, domains, backups, layer } = data;

    container.innerHTML = `
      <div class="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-4">
        <div>
          <h2 class="h4 mb-1">Database Management</h2>
          <p class="text-muted mb-0 small">${layer.section} ${layer.title} — ${layer.description}</p>
        </div>
        <div class="d-flex gap-2 flex-wrap">
          <button class="btn btn-outline-success btn-sm" id="dbRefresh">Refresh</button>
          ${userIsSystemAdmin() ? `
            <button class="btn btn-success btn-sm" id="dbRunBackup">Run backup</button>
            <a href="#/audit-logs" class="btn btn-outline-secondary btn-sm">Audit logs</a>
            <a href="#/change-history" class="btn btn-outline-secondary btn-sm">Change history</a>
          ` : ''}
          <a href="#/database-domains" class="btn btn-outline-primary btn-sm">Edit domains</a>
        </div>
      </div>

      <div class="row g-3 mb-4">
        <div class="col-md-3">
          <div class="card kpi-card h-100"><div class="card-body">
            <div class="text-muted small">Database engine</div>
            <div class="fw-semibold">${engine.engine_label}</div>
            <div class="small text-muted">${engine.name}</div>
          </div></div>
        </div>
        <div class="col-md-3">
          <div class="card kpi-card h-100"><div class="card-body">
            <div class="text-muted small">Total records</div>
            <div class="fs-4 fw-semibold">${summary.total_records}</div>
          </div></div>
        </div>
        <div class="col-md-3">
          <div class="card kpi-card h-100"><div class="card-body">
            <div class="text-muted small">Storage domains</div>
            <div class="fs-4 fw-semibold">${summary.domain_count}</div>
            <div class="small text-muted">${summary.active_domains} with data</div>
          </div></div>
        </div>
        <div class="col-md-3">
          <div class="card kpi-card h-100"><div class="card-body">
            <div class="text-muted small">Latest backup</div>
            <div class="fw-semibold">${backups.latest ? backups.latest.status : 'None'}</div>
            <div class="small text-muted">${backups.latest ? formatDate(backups.latest.created_at) : 'Run a backup'}</div>
          </div></div>
        </div>
      </div>

      <ul class="nav nav-tabs mb-3" role="tablist">
        <li class="nav-item"><button class="nav-link active" data-bs-toggle="tab" data-bs-target="#tabDomains">Data domains</button></li>
        <li class="nav-item"><button class="nav-link" data-bs-toggle="tab" data-bs-target="#tabBackups">Backups</button></li>
        <li class="nav-item"><button class="nav-link" data-bs-toggle="tab" data-bs-target="#tabModels">Model counts</button></li>
      </ul>

      <div class="tab-content">
        <div class="tab-pane fade show active" id="tabDomains">
          <div class="row g-3">
            ${domains.map((d) => `
              <div class="col-md-6 col-lg-4">
                <div class="card h-100 shadow-sm module-card">
                  <div class="card-body d-flex flex-column">
                    <div class="d-flex justify-content-between align-items-start">
                      <h3 class="h6 card-title">${d.name}</h3>
                      <span class="badge bg-success">${d.record_count} records</span>
                    </div>
                    <p class="card-text small text-muted flex-grow-1">${d.stores || d.description}</p>
                    <p class="small mb-2"><code>${d.django_apps}</code></p>
                    <div class="d-flex gap-2 flex-wrap">
                      ${d.frontend_route && d.frontend_route !== 'database-management'
                        ? `<a href="#/${d.frontend_route}" class="btn btn-sm btn-success">Manage data</a>` : ''}
                      <button class="btn btn-sm btn-outline-secondary" data-domain-detail="${d.code}">Details</button>
                    </div>
                  </div>
                </div>
              </div>
            `).join('')}
          </div>
        </div>

        <div class="tab-pane fade" id="tabBackups">
          <div class="table-responsive">
            <table class="table table-sm bg-white shadow-sm">
              <thead class="table-light"><tr>
                <th>Date</th><th>Type</th><th>Status</th><th>Size</th><th>Path</th>
              </tr></thead>
              <tbody>
                ${(backups.recent || []).length ? backups.recent.map((b) => `
                  <tr>
                    <td>${formatDate(b.created_at)}</td>
                    <td>${b.backup_type}</td>
                    <td><span class="badge ${b.status === 'completed' ? 'bg-success' : 'bg-warning'}">${b.status}</span></td>
                    <td>${formatBytes(b.file_size_bytes)}</td>
                    <td class="small text-muted">${b.file_path || '—'}</td>
                  </tr>
                `).join('') : '<tr><td colspan="5" class="text-muted">No backups yet</td></tr>'}
              </tbody>
            </table>
          </div>
        </div>

        <div class="tab-pane fade" id="tabModels">
          <div class="accordion" id="modelAccordion">
            ${domains.map((d, i) => `
              <div class="accordion-item">
                <h2 class="accordion-header">
                  <button class="accordion-button ${i ? 'collapsed' : ''}" type="button" data-bs-toggle="collapse" data-bs-target="#acc${i}">
                    ${d.name} (${d.record_count})
                  </button>
                </h2>
                <div id="acc${i}" class="accordion-collapse collapse ${i ? '' : 'show'}" data-bs-parent="#modelAccordion">
                  <div class="accordion-body p-0">
                    <table class="table table-sm mb-0">
                      <tbody>
                        ${(d.model_counts || []).map((m) => `
                          <tr><td><code>${m.model}</code></td><td class="text-end">${m.count}</td></tr>
                        `).join('') || '<tr><td class="text-muted">No models mapped</td></tr>'}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            `).join('')}
          </div>
        </div>
      </div>

      <div id="dbMgmtMsg" class="mt-3"></div>
    `;

    container.querySelector('#dbRefresh').onclick = () => renderDatabaseManagementPage(container);
    container.querySelector('#dbRunBackup')?.addEventListener('click', async () => {
      const msg = container.querySelector('#dbMgmtMsg');
      msg.innerHTML = '<span class="text-muted">Running backup…</span>';
      try {
        await runDatabaseBackup();
        msg.innerHTML = '<div class="alert alert-success py-2">Backup completed.</div>';
        await renderDatabaseManagementPage(container);
      } catch (err) {
        msg.innerHTML = `<div class="alert alert-danger py-2">${err.message}</div>`;
      }
    });

    container.querySelectorAll('[data-domain-detail]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const domain = domains.find((d) => d.code === btn.dataset.domainDetail);
        if (!domain) return;
        alert(
          `${domain.name}\n\nModels: ${domain.example_models}\n\n` +
          (domain.model_counts || []).map((m) => `${m.model}: ${m.count}`).join('\n')
        );
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="alert alert-danger">${err.message}</div>`;
  }
}
