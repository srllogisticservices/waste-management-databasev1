async function renderWasteTrendsPage(container) {
  container.innerHTML = `
    <header class="mb-4">
      <h1 class="h4 mb-1">Waste trend report</h1>
      <p class="text-muted small mb-0">Collection totals grouped by waste type for monitoring and national reporting.</p>
    </header>
    <div id="wasteTrendsContent">
      <p class="text-muted">Loading trends…</p>
    </div>
  `;

  const content = container.querySelector('#wasteTrendsContent');
  try {
    const trends = await apiFetch('/reports/waste-trends/');
    if (!trends.length) {
      content.innerHTML = '<div class="alert alert-info">No waste records found yet. Add waste records to populate this report.</div>';
      return;
    }

    const maxQty = Math.max(...trends.map((t) => Number(t.total_quantity) || 0), 1);
    content.innerHTML = `
      <div class="card shadow-sm mb-3">
        <div class="card-header">Summary by waste type</div>
        <div class="table-responsive">
          <table class="table table-sm table-hover mb-0">
            <thead>
              <tr>
                <th>Waste type</th>
                <th class="text-end">Total quantity</th>
                <th class="text-end">Records</th>
                <th style="min-width: 180px;">Share</th>
              </tr>
            </thead>
            <tbody>
              ${trends.map((row) => {
                const qty = Number(row.total_quantity) || 0;
                const pct = Math.round((qty / maxQty) * 100);
                return `
                  <tr>
                    <td>${row.waste_type__name || '—'}</td>
                    <td class="text-end">${qty.toLocaleString()}</td>
                    <td class="text-end">${row.record_count || 0}</td>
                    <td>
                      <div class="progress" style="height: 1.25rem;">
                        <div class="progress-bar bg-success" style="width: ${pct}%">${pct}%</div>
                      </div>
                    </td>
                  </tr>
                `;
              }).join('')}
            </tbody>
          </table>
        </div>
      </div>
      <p class="small text-muted mb-0">
        Source: <code>/api/reports/waste-trends/</code> — use the management dashboard for live KPIs and status drill-downs.
      </p>
    `;
  } catch (err) {
    content.innerHTML = `<div class="alert alert-danger">${err.message}</div>`;
  }
}

async function renderReportsExportPage(container) {
  const canExport = typeof userCanExportData === 'function' && userCanExportData();
  container.innerHTML = `
    <header class="mb-4">
      <h1 class="h4 mb-1">Export waste data</h1>
      <p class="text-muted small mb-0">Download waste records for analysis, compliance reporting, and external submissions.</p>
    </header>
    <div class="card shadow-sm">
      <div class="card-header">Waste records export</div>
      <div class="card-body">
        ${canExport ? `
          <p class="small text-muted">Exports include reference, waste type, quantity, source, disposal method, location, date, and province.</p>
          <div class="d-flex flex-wrap gap-2">
            <button type="button" class="btn btn-outline-success btn-sm" id="reportsExportCsv">Download CSV</button>
            <button type="button" class="btn btn-outline-success btn-sm" id="reportsExportXlsx">Download Excel</button>
            <button type="button" class="btn btn-outline-success btn-sm" id="reportsExportPdf">Download PDF</button>
          </div>
          <div id="reportsExportMsg" class="mt-3"></div>
        ` : `
          <div class="alert alert-warning mb-0">Your role does not have permission to export data. Contact an ECD officer or system administrator.</div>
        `}
      </div>
    </div>
  `;

  if (!canExport) return;

  async function downloadExport(format) {
    const msg = container.querySelector('#reportsExportMsg');
    msg.innerHTML = '<span class="text-muted small">Preparing download…</span>';
    try {
      const blob = await apiDownload(`/export/waste-records/?format=${format}`);
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `waste_records.${format === 'xlsx' ? 'xlsx' : format}`;
      a.click();
      msg.innerHTML = '<div class="alert alert-success py-2 mb-0">Download started.</div>';
    } catch (err) {
      msg.innerHTML = `<div class="alert alert-danger py-2 mb-0">${err.message}</div>`;
    }
  }

  container.querySelector('#reportsExportCsv').onclick = () => downloadExport('csv');
  container.querySelector('#reportsExportXlsx').onclick = () => downloadExport('xlsx');
  container.querySelector('#reportsExportPdf').onclick = () => downloadExport('pdf');
}
