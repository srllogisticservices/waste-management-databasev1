const PUBLIC_ROUTES = ['dashboard', 'public-complaint', 'login'];

const ADMIN_ONLY_ROUTES = new Set([
  'users',
  'roles',
  'audit-logs',
  'activity-logs',
  'change-history',
]);

function getRoute() {
  const hash = window.location.hash || '#/dashboard';
  const path = hash.replace('#/', '').split('?')[0];
  return path || 'dashboard';
}

function isPublicRoute(route = getRoute()) {
  return PUBLIC_ROUTES.includes(route);
}

function setPublicLayout(isPublic, isLoggedIn = false) {
  const appLayout = document.getElementById('appLayout');
  const headerStaffLogin = document.getElementById('headerStaffLogin');
  const headerComplaint = document.getElementById('headerComplaint');
  const logoutBtn = document.getElementById('logoutBtn');
  const userBadge = document.getElementById('userBadge');
  const sidebarCol = document.getElementById('sidebarCol');
  const sidebarMenuToggle = document.getElementById('sidebarMenuToggle');
  const mainCol = document.getElementById('mainCol');

  appLayout?.classList.toggle('public-mode', isPublic);
  const showStaffSidebar = isLoggedIn && !isPublic;
  sidebarCol?.classList.toggle('d-none', !showStaffSidebar);
  sidebarMenuToggle?.classList.toggle('d-none', !showStaffSidebar);
  sidebarMenuToggle?.classList.toggle('d-lg-none', showStaffSidebar);
  mainCol?.classList.toggle('col-lg-10', showStaffSidebar);

  if (isLoggedIn) {
    headerStaffLogin?.classList.add('d-none');
    headerComplaint?.classList.add('d-none');
    logoutBtn?.classList.remove('d-none');
    userBadge?.classList.remove('d-none');
  } else {
    headerStaffLogin?.classList.remove('d-none');
    headerComplaint?.classList.toggle('d-none', !isPublic);
    logoutBtn?.classList.add('d-none');
    userBadge?.classList.add('d-none');
  }
}

async function navigate() {
  const route = getRoute();
  const loginSection = document.getElementById('loginSection');
  const appLayout = document.getElementById('appLayout');
  const isLoggedIn = !!getToken();

  if (route === 'login' && !isLoggedIn) {
    setPublicLayout(false, false);
    loginSection?.classList.remove('d-none');
    appLayout?.classList.add('d-none');
    return;
  }

  if (!isLoggedIn && !isPublicRoute(route)) {
    window.location.hash = '#/dashboard';
    return;
  }

  loginSection?.classList.add('d-none');
  appLayout?.classList.remove('d-none');

  if (isLoggedIn) {
    await loadCurrentUserProfile();
  }

  const staffPortal = isLoggedIn && userCanAccessStaffPortal();
  const usePublicLayout = !isLoggedIn || route === 'public-complaint' || !staffPortal;
  setPublicLayout(usePublicLayout, isLoggedIn);

  if (isLoggedIn && !staffPortal && route !== 'dashboard' && route !== 'public-complaint') {
    window.location.hash = '#/public-complaint';
    return;
  }

  if (staffPortal && !usePublicLayout) {
    await buildNavFromKeySystem();
  }

  setActiveNav(route);

  const main = document.getElementById('mainContent');
  main.innerHTML = '';

  if (route === 'dashboard') {
    const staffDashboard = isLoggedIn && userCanAccessStaffPortal();
    await renderDashboard(main, { publicView: !staffDashboard });
    document.body.classList.toggle('portal-logged-in', staffDashboard);
    return;
  }
  if (route === 'public-complaint') {
    renderPublicComplaint(main);
    return;
  }

  if (!isLoggedIn) {
    return;
  }

  if (ADMIN_ONLY_ROUTES.has(route) && !userIsSystemAdmin()) {
    main.innerHTML = `
      <div class="alert alert-warning">
        Only system administrators can access this section for security reasons.
      </div>
    `;
    return;
  }

  if (!userCanAccessRoute(route)) {
    main.innerHTML = `
      <div class="alert alert-warning">
        Your role does not have permission to access this section.
        <span class="d-block small mt-1 text-muted">${window.currentUserProfile?.role_name || 'Current role'}: ${getRolePermissions().role_description || 'Limited access'}</span>
      </div>
    `;
    return;
  }

  if (route === 'system-modules') {
    await renderSystemModulesPage(main);
    return;
  }
  if (route === 'application-layer') {
    await renderApplicationLayerPage(main);
    return;
  }
  if (route === 'database-layer' || route === 'database-management') {
    await renderDatabaseManagementPage(main);
    return;
  }
  if (route === 'audit-logs') {
    activeCrud = new CrudPage('audit-logs', main);
    await activeCrud.render();
    return;
  }
  if (route === 'database-domains') {
    activeCrud = new CrudPage('database-domains', main);
    await activeCrud.render();
    return;
  }
  if (route === 'maps') {
    await renderMapsPage(main);
    return;
  }
  if (route === 'waste-trends') {
    await renderWasteTrendsPage(main);
    return;
  }
  if (route === 'reports-export') {
    await renderReportsExportPage(main);
    return;
  }
  if (route === 'import') {
    await renderImportPage(main);
    return;
  }
  if (MODULES[route]) {
    activeCrud = new CrudPage(route, main);
    await activeCrud.render();
    return;
  }
  main.innerHTML = '<p class="text-muted">Page not found.</p>';
}

function setActiveNav(route) {
  document.querySelectorAll('[data-nav]').forEach((el) => {
    const href = el.getAttribute('href');
    const matchesRoute = href === `#/${route}`;
    if (route === 'dashboard' && href === '#/dashboard') {
      el.classList.toggle('active', el.hasAttribute('data-nav-primary'));
      return;
    }
    el.classList.toggle('active', matchesRoute);
  });
  document.querySelectorAll('[data-header-nav]').forEach((el) => {
    const href = el.getAttribute('href');
    el.classList.toggle('active', href === `#/${route}` || (route === 'dashboard' && href === '#/dashboard'));
  });
  const headerComplaint = document.getElementById('headerComplaint');
  if (headerComplaint && !getToken()) {
    headerComplaint.classList.toggle('d-none', route === 'public-complaint');
  }
  if (typeof refreshSidebarForRoute === 'function') {
    refreshSidebarForRoute(route);
  }
}

function initRouter() {
  window.addEventListener('hashchange', navigate);
  navigate();
}

function renderPublicComplaint(container) {
  const el = container || document.getElementById('mainContent');
  el.innerHTML = `
    <div class="public-page-header mb-4">
      <h1 class="h3 mb-1">Submit a Complaint</h1>
      <p class="text-muted mb-0">Report a waste management issue to ECD. No login required.</p>
    </div>
    <div class="card shadow-sm"><div class="card-body">
      <form id="publicComplaintForm" class="row g-3">
        <div class="col-md-6">
          <label class="form-label small">Your name</label>
          <input class="form-control" name="complainant_name" required />
        </div>
        <div class="col-md-6">
          <label class="form-label small">Phone (optional)</label>
          <input class="form-control" name="complainant_phone" />
        </div>
        <div class="col-12">
          <label class="form-label small">Location</label>
          <input class="form-control" name="location_description" required />
        </div>
        <div class="col-12">
          <label class="form-label small">Description</label>
          <textarea class="form-control" name="description" rows="4" required></textarea>
        </div>
        <div class="col-md-3">
          <label class="form-label small">Latitude (optional)</label>
          <input class="form-control" name="latitude" />
        </div>
        <div class="col-md-3">
          <label class="form-label small">Longitude (optional)</label>
          <input class="form-control" name="longitude" />
        </div>
        <div class="col-12">
          <button type="submit" class="btn btn-warning">Submit complaint</button>
        </div>
      </form>
      <div id="publicComplaintMsg" class="mt-3"></div>
    </div></div>
  `;
  el.querySelector('#publicComplaintForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.target));
    body.category = 1;
    body.status = 'submitted';
    try {
      const res = await fetch(`${API_BASE}/complaints/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      if (!res.ok) throw new Error();
      const created = await res.json();
      const ref = created.reference_number || 'your complaint';
      el.querySelector('#publicComplaintMsg').innerHTML =
        `<div class="alert alert-success py-2">Your complaint was submitted successfully. Reference: <strong>${ref}</strong>. It is pending staff review.</div>`;
      e.target.reset();
    } catch {
      el.querySelector('#publicComplaintMsg').innerHTML =
        '<div class="alert alert-danger py-2">Submission failed. Please try again.</div>';
    }
  });
}
