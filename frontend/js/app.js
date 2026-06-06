function formatStatusLabel(status) {
  if (!status) return '—';
  return String(status).replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

function getDashboardStatusTooltip() {
  let el = document.getElementById('dashboardStatusTooltip');
  if (!el) {
    el = document.createElement('div');
    el.id = 'dashboardStatusTooltip';
    el.className = 'dashboard-status-tooltip';
    el.setAttribute('role', 'tooltip');
    document.body.appendChild(el);
  }
  return el;
}

function showStatusTooltip(target, html) {
  const tip = getDashboardStatusTooltip();
  tip.innerHTML = html;
  tip.classList.add('visible');
  const rect = target.getBoundingClientRect();
  tip.style.left = `${Math.min(rect.left, window.innerWidth - 340)}px`;
  tip.style.top = `${rect.bottom + 8}px`;
}

function hideStatusTooltip() {
  document.getElementById('dashboardStatusTooltip')?.classList.remove('visible');
}

async function fetchStatusDetail(kind, status, publicView) {
  const base = publicView ? '/dashboard/public' : '/dashboard';
  const path =
    kind === 'complaint'
      ? `${base}/complaints-by-status/?status=${encodeURIComponent(status)}`
      : `${base}/projects-by-status/?status=${encodeURIComponent(status)}`;
  return apiFetch(path);
}

function renderComplaintDetailRows(records, publicView) {
  if (!records.length) {
    return '<p class="small text-muted mb-0 p-2">No records for this status.</p>';
  }
  const cols = publicView
    ? ['reference_number', 'category', 'complainant_name', 'province', 'created_at']
    : ['reference_number', 'category', 'complainant_name', 'province', 'assigned_officer', 'created_at'];
  const headers = {
    reference_number: 'Reference',
    category: 'Category',
    complainant_name: 'Complainant',
    province: 'Province',
    assigned_officer: 'Officer',
    created_at: 'Submitted',
  };
  return `
    <table class="table table-sm detail-table">
      <thead><tr>${cols.map((c) => `<th>${headers[c]}</th>`).join('')}</tr></thead>
      <tbody>
        ${records.map((r) => `
          <tr>
            ${cols.map((c) => {
              let v = r[c];
              if (c === 'created_at' && v) v = new Date(v).toLocaleDateString();
              return `<td>${v ?? '—'}</td>`;
            }).join('')}
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

function renderProjectDetailRows(records, publicView) {
  if (!records.length) {
    return '<p class="small text-muted mb-0 p-2">No records for this status.</p>';
  }
  const cols = publicView
    ? ['project_code', 'name', 'province', 'progress_percent', 'end_date']
    : ['project_code', 'name', 'province', 'progress_percent', 'budget_amount', 'lead_officer'];
  const headers = {
    project_code: 'Code',
    name: 'Project',
    province: 'Province',
    progress_percent: 'Progress',
    end_date: 'End date',
    budget_amount: 'Budget',
    lead_officer: 'Lead officer',
  };
  return `
    <table class="table table-sm detail-table">
      <thead><tr>${cols.map((c) => `<th>${headers[c]}</th>`).join('')}</tr></thead>
      <tbody>
        ${records.map((r) => `
          <tr>
            ${cols.map((c) => {
              let v = r[c];
              if (c === 'progress_percent' && v != null) v = `${v}%`;
              if (c === 'budget_amount' && v != null) v = Number(v).toLocaleString();
              return `<td>${v ?? '—'}</td>`;
            }).join('')}
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

function setupDashboardStatusList(listEl, rows, kind, publicView) {
  const cache = {};
  let openKey = null;
  let hoverTimer = null;

  const renderRows = () => {
    if (!rows?.length) {
      listEl.innerHTML = '<li class="list-group-item text-muted">No data</li>';
      return;
    }
    listEl.innerHTML = rows
      .map((r) => {
        const status = r.status;
        const label = r.status_display || formatStatusLabel(status);
        const key = `${kind}:${status}`;
        return `
          <li class="list-group-item dashboard-status-row p-0" data-status-key="${key}" data-status="${status}" data-kind="${kind}" tabindex="0">
            <div class="d-flex justify-content-between align-items-center px-3 py-2">
              <span>
                ${label}
                <span class="status-hint d-block d-md-inline ms-md-2">Click for details</span>
              </span>
              <span class="badge bg-secondary">${r.count}</span>
            </div>
          </li>
          <li class="list-group-item p-0 d-none dashboard-status-detail-wrap" data-detail-key="${key}">
            <div class="dashboard-status-detail-panel p-2">
              <div class="small text-muted detail-loading">Loading…</div>
            </div>
          </li>
        `;
      })
      .join('');

    const toggleDetail = async (rowEl) => {
      const status = rowEl.dataset.status;
      const kindAttr = rowEl.dataset.kind;
      const key = rowEl.dataset.statusKey;
      const detailWrap = listEl.querySelector(`[data-detail-key="${key}"]`);
      const panel = detailWrap?.querySelector('.dashboard-status-detail-panel');

      if (openKey === key) {
        openKey = null;
        rowEl.classList.remove('active');
        detailWrap?.classList.add('d-none');
        return;
      }

      listEl.querySelectorAll('.dashboard-status-row.active').forEach((el) => el.classList.remove('active'));
      listEl.querySelectorAll('.dashboard-status-detail-wrap').forEach((el) => el.classList.add('d-none'));

      openKey = key;
      rowEl.classList.add('active');
      detailWrap?.classList.remove('d-none');
      panel.innerHTML = '<div class="small text-muted">Loading…</div>';

      try {
        if (!cache[key]) {
          cache[key] = await fetchStatusDetail(kindAttr, status, publicView);
        }
        const data = cache[key];
        const more =
          !publicView && data.total > data.showing
            ? `<p class="small text-muted mb-2">Showing ${data.showing} of ${data.total}. Open <a href="#/${kindAttr === 'complaint' ? 'complaints' : 'projects'}">module</a> for full list.</p>`
            : publicView && data.total > data.showing
              ? `<p class="small text-muted mb-2">Showing ${data.showing} of ${data.total} (public summary).</p>`
              : '';
        const table =
          kindAttr === 'complaint'
            ? renderComplaintDetailRows(data.records, publicView)
            : renderProjectDetailRows(data.records, publicView);
        panel.innerHTML = `
          <div class="d-flex justify-content-between align-items-center mb-2">
            <strong class="small">${data.status_display || formatStatusLabel(status)}</strong>
            <span class="badge bg-success">${data.total} total</span>
          </div>
          ${more}
          ${table}
        `;
      } catch (err) {
        panel.innerHTML = `<div class="alert alert-warning alert-sm py-1 mb-0 small">${err.message}</div>`;
      }
    };

    const showHoverPreview = async (rowEl) => {
      const status = rowEl.dataset.status;
      const kindAttr = rowEl.dataset.kind;
      const key = rowEl.dataset.statusKey;
      const count = rowEl.querySelector('.badge')?.textContent || '';
      try {
        if (!cache[key]) {
          cache[key] = await fetchStatusDetail(kindAttr, status, publicView);
        }
        const data = cache[key];
        const preview = (data.records || [])
          .slice(0, 4)
          .map((rec) =>
            kindAttr === 'complaint'
              ? `• ${rec.reference_number} — ${rec.category || '—'}`
              : `• ${rec.project_code} — ${rec.name}`,
          )
          .join('<br>');
        showStatusTooltip(
          rowEl,
          `<strong>${data.status_display || formatStatusLabel(status)}</strong> (${count})<br>
           ${preview || 'No records'}<br>
           <em class="text-white-50">Click to expand</em>`,
        );
      } catch {
        showStatusTooltip(
          rowEl,
          `<strong>${formatStatusLabel(status)}</strong>: ${count} records<br><em>Click for details</em>`,
        );
      }
    };

    listEl.querySelectorAll('.dashboard-status-row').forEach((rowEl) => {
      rowEl.addEventListener('click', () => toggleDetail(rowEl));
      rowEl.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          toggleDetail(rowEl);
        }
      });
      rowEl.addEventListener('mouseenter', () => {
        hoverTimer = setTimeout(() => showHoverPreview(rowEl), 450);
      });
      rowEl.addEventListener('mouseleave', () => {
        clearTimeout(hoverTimer);
        hideStatusTooltip();
      });
      rowEl.addEventListener('focus', () => {
        hoverTimer = setTimeout(() => showHoverPreview(rowEl), 450);
      });
      rowEl.addEventListener('blur', () => {
        clearTimeout(hoverTimer);
        hideStatusTooltip();
      });
    });
  };

  renderRows();
}

const DASHBOARD_SLIDE_IMAGES = {
  intro: 'images/slides/ecd-waste-banner.jpg',
  wasteData: 'images/slides/waste-data.jpg',
  complaints: 'images/slides/complaints.jpg',
  projects: 'images/slides/projects.jpg',
  staff: 'images/slides/staff-access.jpg',
};

const DASHBOARD_SLIDES_PUBLIC = [
  {
    title: 'ECD Waste Management Database',
    subtitle: 'Environment and Conservation Division',
    body: 'This is the Waste Management Database platform for Environment and Conservation Division with Other stakeholders Waste Management Records, Permits, Enforcement, and Public reporting in Solomon Islands.',
    accent: 'slide-accent-green',
    backgroundImage: DASHBOARD_SLIDE_IMAGES.intro,
    cta: null,
  },
  {
    title: 'Waste Data & Collection',
    subtitle: 'Track quantities, types & disposal',
    body: 'Monitor waste records, collection routes, landfill deliveries, and provincial trends to support evidence-based decisions.',
    accent: 'slide-accent-teal',
    backgroundImage: DASHBOARD_SLIDE_IMAGES.wasteData,
    cta: null,
  },
  {
    title: 'Complaints & Enforcement',
    subtitle: 'Public transparency',
    body: 'View complaint volumes by status, illegal dumping cases, and enforcement activity. Anyone may submit a complaint without logging in.',
    accent: 'slide-accent-amber',
    backgroundImage: DASHBOARD_SLIDE_IMAGES.complaints,
    cta: { label: 'Submit a complaint', href: '#/public-complaint' },
  },
  {
    title: 'Projects & Programs',
    subtitle: 'Stakeholder collaboration',
    body: 'Follow active waste management projects, contractor activity, permits, and provincial programs funded by ECD and partners.',
    accent: 'slide-accent-blue',
    backgroundImage: DASHBOARD_SLIDE_IMAGES.projects,
    cta: null,
  },
  {
    title: 'Staff & Management Access',
    subtitle: 'Full dashboard for authorised users',
    body: 'Sign in to export data, run backups, manage records, approve imports, and access all key system modules from the navigation menu.',
    accent: 'slide-accent-dark',
    backgroundImage: DASHBOARD_SLIDE_IMAGES.staff,
    cta: { label: 'Staff login', href: '#/login' },
  },
];

const DASHBOARD_SLIDE_STAFF = {
  title: 'Management dashboard active',
  subtitle: 'Signed in · full access',
  body: 'Exports, backups, record management, GIS maps, data import, and all key system modules are available from the sidebar and management tools below.',
  accent: 'slide-accent-dark',
  backgroundImage: DASHBOARD_SLIDE_IMAGES.staff,
  cta: null,
};

function getDashboardSlides(publicView) {
  if (publicView) return DASHBOARD_SLIDES_PUBLIC;
  return [...DASHBOARD_SLIDES_PUBLIC.slice(0, 4), DASHBOARD_SLIDE_STAFF];
}

function renderDashboardCarousel(publicView) {
  const slideList = getDashboardSlides(publicView);
  const slides = slideList.map((slide, i) => {
    const ctaHtml = slide.cta
      ? `<a href="${slide.cta.href}" class="btn btn-light btn-sm mt-3">${slide.cta.label}</a>`
      : '';
    const bgClass = slide.backgroundImage ? ' has-bg-image' : '';
    const bgStyle = slide.backgroundImage
      ? ` style="background-image: url('${slide.backgroundImage}')"`
      : '';
    return `
      <div class="carousel-item ${i === 0 ? 'active' : ''}" data-slide-index="${i + 1}">
        <div class="dashboard-slide ${slide.accent}${bgClass}"${bgStyle}>
          <div class="dashboard-slide-content">
            <p class="dashboard-slide-tag mb-1">${slide.subtitle}</p>
            <h2 class="h4 fw-bold mb-2">${slide.title}</h2>
            <p class="mb-0 opacity-90">${slide.body}</p>
            ${ctaHtml}
          </div>
        </div>
      </div>
    `;
  }).join('');

  const indicators = slideList.map((_, i) => `
    <button type="button" data-bs-target="#dashboardCarousel" data-bs-slide-to="${i}"
      ${i === 0 ? 'class="active" aria-current="true"' : ''}
      aria-label="Go to slide ${i + 1} of ${slideList.length}"></button>
  `).join('');

  return `
    <section class="dashboard-carousel-section mb-4" aria-label="Dashboard information slides">
      <div id="dashboardCarousel" class="carousel slide dashboard-carousel shadow-sm" data-bs-ride="carousel" data-bs-interval="7000" data-bs-pause="hover" data-bs-touch="true">
        <div class="carousel-inner rounded-3 overflow-hidden">
          ${slides}
        </div>
        <button class="carousel-control-prev dashboard-carousel-control" type="button" data-bs-target="#dashboardCarousel" data-bs-slide="prev">
          <span class="carousel-control-prev-icon" aria-hidden="true"></span>
          <span class="visually-hidden">Previous slide</span>
        </button>
        <button class="carousel-control-next dashboard-carousel-control" type="button" data-bs-target="#dashboardCarousel" data-bs-slide="next">
          <span class="carousel-control-next-icon" aria-hidden="true"></span>
          <span class="visually-hidden">Next slide</span>
        </button>
        <div class="carousel-indicators dashboard-carousel-indicators" aria-label="Carousel indicators">
          ${indicators}
        </div>
      </div>
    </section>
  `;
}

function initDashboardCarousel() {
  const el = document.getElementById('dashboardCarousel');
  if (!el || !window.bootstrap?.Carousel) return;
  const existing = window.bootstrap.Carousel.getInstance(el);
  if (existing) existing.dispose();
  window.bootstrap.Carousel.getOrCreateInstance(el, {
    interval: 7000,
    pause: 'hover',
    ride: 'carousel',
    touch: true,
    wrap: true,
  });
}

function renderStaffQuickActions() {
  const tools = [
    { route: 'import', label: 'Data import', className: 'btn-outline-success' },
    { route: 'maps', label: 'GIS map', className: 'btn-outline-success' },
    { route: 'waste-records', label: 'Waste records', className: 'btn-outline-success' },
    { route: 'collection-routes', label: 'Collection routes', className: 'btn-outline-success' },
    { route: 'collection-records', label: 'Collection records', className: 'btn-outline-success' },
    { route: 'complaints', label: 'Complaints', className: 'btn-outline-success' },
    { route: 'projects', label: 'Projects', className: 'btn-outline-success' },
    { route: 'database-management', label: 'Database management', className: 'btn-outline-primary' },
  ].filter((t) => typeof userCanAccessRoute !== 'function' || userCanAccessRoute(t.route));

  if (!tools.length) return '';

  return `
    <section class="dashboard-staff-tools mb-4" aria-label="Management tools">
      <div class="card shadow-sm border-success border-opacity-25">
        <div class="card-header py-2 bg-success bg-opacity-10">
          <strong class="small">Management tools</strong>
          <span class="text-muted small ms-2">— based on your role</span>
        </div>
        <div class="card-body d-flex flex-wrap gap-2 py-2">
          ${tools.map((t) => `<a href="#/${t.route}" class="btn ${t.className} btn-sm">${t.label}</a>`).join('')}
        </div>
      </div>
    </section>
  `;
}

function renderQuickSummaryHeader(publicView) {
  return `
    <section class="dashboard-quick-summary mb-3" aria-label="Quick summary management dashboard">
      <div class="card border-0 dashboard-summary-banner shadow-sm">
        <div class="card-body py-2 px-3 d-flex flex-wrap align-items-center justify-content-between gap-2">
          <h2 class="h6 mb-0 text-success fw-semibold">Quick Summary — Management Dashboard</h2>
          ${publicView
            ? '<span class="badge bg-secondary">Public view</span>'
            : `<span class="badge bg-success">${window.currentUserProfile?.role_name || 'Staff'}</span>`}
        </div>
      </div>
    </section>
  `;
}

async function renderDashboard(container, options = {}) {
  const publicView = options.publicView === true;
  const isLoggedIn = !!getToken();

  container.classList.toggle('dashboard-public', publicView);
  container.classList.toggle('dashboard-staff', !publicView);

  const pageTitle = publicView ? 'Dashboard Management' : 'Management Dashboard';
  const pageIntro = publicView
    ? `<p class="text-muted mb-0 small">You are viewing the <strong>public dashboard</strong>. KPI summary and slides are available below. Sign in to unlock exports, backups, sidebar modules, and full record management.</p>`
    : `<p class="text-muted mb-0 small">Signed in as <strong>${window.currentUserProfile?.role_name || 'Staff'}</strong> — ${getRolePermissions().role_description || 'use the sidebar and tools allowed for your role.'}</p>`;

  const exportButtons = publicView || !userCanExportData() ? '' : `
    <button class="btn btn-outline-success btn-sm" id="exportCsv">Export waste CSV</button>
    <button class="btn btn-outline-success btn-sm" id="exportXlsx">Export waste Excel</button>
    <button class="btn btn-outline-success btn-sm" id="exportPdf">Export waste PDF</button>
  `;
  const backupButton = publicView || !userIsSystemAdmin() ? '' : `
    <button class="btn btn-outline-primary btn-sm" id="runBackup">Run backup</button>
  `;
  const exportsBlock = (!exportButtons && !backupButton) ? '' : `
    <section class="dashboard-exports mt-4" aria-label="Exports and backup">
      <div class="card shadow-sm">
        <div class="card-header">Exports &amp; backup</div>
        <div class="card-body d-flex flex-wrap gap-2">
          ${exportButtons}
          ${backupButton}
        </div>
      </div>
    </section>
  `;

  const publicCta = publicView ? `
    <section class="dashboard-public-cta mt-4">
      <div class="card border-success shadow-sm">
        <div class="card-body d-flex flex-column flex-sm-row align-items-sm-center justify-content-between gap-3">
          <div>
            <strong>Need full management access?</strong>
            <p class="small text-muted mb-0">Staff and authorised officers can sign in to manage records, imports, and reports.</p>
          </div>
          <div class="d-flex flex-wrap gap-2">
            <a href="#/login" class="btn btn-success btn-sm">Staff login</a>
            <a href="#/public-complaint" class="btn btn-outline-success btn-sm">Submit complaint</a>
          </div>
        </div>
      </div>
    </section>
  ` : '';

  container.innerHTML = `
    ${renderDashboardCarousel(publicView)}
    <header class="dashboard-page-header mb-3">
      <h1 class="h4 mb-1">${pageTitle}</h1>
      ${pageIntro}
    </header>
    ${publicView ? '' : renderStaffQuickActions()}
    ${renderQuickSummaryHeader(publicView)}
    <div class="row g-3" id="kpiCards"></div>
    <div class="row g-3 mt-2">
      <div class="col-lg-6">
        <div class="card h-100 shadow-sm">
          <div class="card-header">Complaints by status
            <span class="small fw-normal text-muted d-none d-md-inline">— hover or click a status</span>
          </div>
          <ul class="list-group list-group-flush" id="complaintsList"></ul>
        </div>
      </div>
      <div class="col-lg-6">
        <div class="card h-100 shadow-sm">
          <div class="card-header">Projects by status
            <span class="small fw-normal text-muted d-none d-md-inline">— hover or click a status</span>
          </div>
          <ul class="list-group list-group-flush" id="projectsList"></ul>
        </div>
      </div>
    </div>
    ${exportsBlock}
    ${publicCta}
  `;

  initDashboardCarousel();

  try {
    const data = await fetchDashboard();
    const items = [
      ['Waste records', data.waste_records_total],
      ['Quantity (30 days)', data.waste_quantity_last_30_days],
      ['Active projects', data.active_projects],
      ['Open complaints', data.open_complaints],
      ['Open enquiries', data.open_enquiries],
      ['Active contractors', data.active_contractors],
      ['Permits expiring (90d)', data.permits_expiring_soon],
      ['Illegal dumping (open)', data.illegal_dumping_open],
    ];
    container.querySelector('#kpiCards').innerHTML = items.map(([label, value]) => `
      <div class="col-6 col-md-3">
        <div class="card kpi-card shadow-sm h-100">
          <div class="card-body">
            <div class="text-muted small">${label}</div>
            <div class="fs-4 fw-semibold">${value}</div>
          </div>
        </div>
      </div>
    `).join('');

    setupDashboardStatusList(
      container.querySelector('#complaintsList'),
      data.complaints_by_status,
      'complaint',
      publicView,
    );
    setupDashboardStatusList(
      container.querySelector('#projectsList'),
      data.projects_by_status,
      'project',
      publicView,
    );
  } catch (err) {
    container.querySelector('#kpiCards').innerHTML =
      `<div class="col-12 alert alert-warning">${err.message}</div>`;
  }

  if (!publicView && isLoggedIn) {
    async function downloadExport(format) {
      const blob = await apiDownload(`/export/waste-records/?format=${format}`);
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `waste_records.${format === 'xlsx' ? 'xlsx' : format}`;
      a.click();
    }
    container.querySelector('#exportCsv').onclick = () => downloadExport('csv').catch(alert);
    container.querySelector('#exportXlsx').onclick = () => downloadExport('xlsx').catch(alert);
    container.querySelector('#exportPdf').onclick = () => downloadExport('pdf').catch(alert);
    container.querySelector('#runBackup').onclick = async () => {
      try {
        await apiFetch('/backups/run/', { method: 'POST' });
        alert('Backup completed. Check backup records under Database Management.');
      } catch (err) {
        alert(err.message);
      }
    };
  }
}

document.getElementById('loginForm')?.addEventListener('submit', async (e) => {
  e.preventDefault();
  const errEl = document.getElementById('loginError');
  errEl.classList.add('d-none');
  try {
    await login(
      document.getElementById('username').value,
      document.getElementById('password').value,
    );
    await loadCurrentUserProfile();
    document.getElementById('userBadge').textContent =
      document.getElementById('username').value;
    document.getElementById('userBadge').classList.remove('d-none');
    window.location.hash = '#/dashboard';
    navigate();
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove('d-none');
  }
});

document.getElementById('logoutBtn')?.addEventListener('click', async () => {
  await logout();
  document.getElementById('userBadge').classList.add('d-none');
  window.location.hash = '#/dashboard';
  navigate();
});

document.addEventListener('DOMContentLoaded', () => {
  initRouter();
});
