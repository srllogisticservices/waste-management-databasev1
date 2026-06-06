/** Icons for the six key system modules (sidebar + module cards). */
const NAV_MODULE_ICONS = {
  site_administration: 'bi-building-gear',
  core_system: 'bi-cpu-fill',
  geography: 'bi-map-fill',
  waste_data: 'bi-recycle',
  stakeholder_data_collection: 'bi-people-fill',
  monitoring_reporting: 'bi-graph-up-arrow',
};

const NAV_MODULE_CODE_BY_NUMBER = {
  1: 'site_administration',
  2: 'core_system',
  3: 'geography',
  4: 'waste_data',
  5: 'stakeholder_data_collection',
  6: 'monitoring_reporting',
};

function resolveModuleCode(group) {
  return group.code || NAV_MODULE_CODE_BY_NUMBER[group.number] || '';
}

function moduleIconClass(group) {
  const code = resolveModuleCode(group);
  return NAV_MODULE_ICONS[code] || 'bi-folder2';
}

function renderModuleIconHtml(group, extraClass = '') {
  return `<span class="module-nav-icon ${extraClass}" aria-hidden="true"><i class="bi ${moduleIconClass(group)}"></i></span>`;
}

const ADMIN_ONLY_NAV_ROUTES = new Set([
  'users',
  'roles',
  'audit-logs',
  'activity-logs',
  'change-history',
]);

/** Fallback navigation when API is unavailable (matches seed_key_system_modules). */
const SIDEBAR_NAV_GROUPS = [
  {
    number: 1,
    code: 'site_administration',
    name: 'SITE ADMINISTRATOR',
    links: [
      { label: 'Users', route: 'users' },
      { label: 'Roles', route: 'roles' },
      { label: 'Audit logs', route: 'audit-logs' },
      { label: 'Change history', route: 'change-history' },
      { label: 'Activity logs', route: 'activity-logs' },
      { label: 'Backups', route: 'database-management' },
    ],
  },
  {
    number: 2,
    code: 'core_system',
    name: 'CORE SYSTEM',
    links: [
      { label: 'Key system modules', route: 'system-modules' },
      { label: 'Application layer (2.2)', route: 'application-layer' },
      { label: 'Database management (2.3)', route: 'database-management' },
      { label: 'Database domains', route: 'database-domains' },
      { label: 'Data import', route: 'import' },
    ],
  },
  {
    number: 3,
    code: 'geography',
    name: 'GEOGRAPHY',
    links: [
      { label: 'Provinces', route: 'provinces' },
      { label: 'Municipalities', route: 'municipalities' },
      { label: 'Wards', route: 'wards' },
      { label: 'Zones', route: 'zones' },
      { label: 'Communities', route: 'communities' },
      { label: 'Landfill / disposal destinations', route: 'disposal-sites' },
      { label: 'GIS map', route: 'maps' },
    ],
  },
  {
    number: 4,
    code: 'waste_data',
    name: 'WASTE DATA',
    links: [
      { label: 'Waste types', route: 'waste-types' },
      { label: 'Waste records', route: 'waste-records' },
      { label: 'Collection records', route: 'collection-records' },
      { label: 'Collection routes', route: 'collection-routes' },
      { label: 'Landfill deliveries', route: 'landfill-deliveries' },
      { label: 'Vehicles', route: 'vehicles' },
    ],
  },
  {
    number: 5,
    code: 'stakeholder_data_collection',
    name: 'STAKEHOLDER DATA COLLECTION',
    links: [
      { label: 'Projects & programs', route: 'projects' },
      { label: 'Contractors', route: 'contractors' },
      { label: 'Complaints', route: 'complaints' },
      { label: 'Enquiries', route: 'enquiries' },
      { label: 'Permits & licenses', route: 'permits' },
      { label: 'Enforcement / illegal dumping', route: 'illegal-dumping' },
      { label: 'Resources & publications', route: 'resources' },
      { label: 'Public complaint form', route: 'public-complaint' },
    ],
  },
  {
    number: 6,
    code: 'monitoring_reporting',
    name: 'MONITORING AND REPORTING',
    links: [
      { label: 'Waste trend report', route: 'waste-trends' },
      { label: 'Export waste data', route: 'reports-export' },
    ],
  },
];

/** Routes pinned to the top Dashboard link — omit from accordion submenus. */
const TOP_LEVEL_NAV_ROUTES = new Set(['dashboard']);

async function fetchKeySystemModules() {
  const data = await apiList('/key-system-modules/', 1);
  return data.results || [];
}

function filterAdminNavLinks(links) {
  if (typeof userIsSystemAdmin === 'function' && userIsSystemAdmin()) {
    return links;
  }
  return links.filter((l) => !ADMIN_ONLY_NAV_ROUTES.has(l.route));
}

function filterNavLinksByRole(links) {
  let filtered = filterAdminNavLinks(links);
  if (typeof userCanAccessRoute !== 'function') {
    return filtered;
  }
  const perms = typeof getRolePermissions === 'function' ? getRolePermissions() : {};
  if (perms.is_system_admin) {
    return filtered;
  }
  const allowed = new Set(perms.allowed_routes || ['dashboard']);
  return filtered.filter((l) => allowed.has(l.route));
}

function dedupeNavLinksAcrossGroups(groups) {
  const seen = new Set(TOP_LEVEL_NAV_ROUTES);
  return groups
    .map((group) => ({
      ...group,
      links: group.links.filter((link) => {
        if (!link.route || seen.has(link.route)) return false;
        seen.add(link.route);
        return true;
      }),
    }))
    .filter((group) => group.links.length > 0);
}

function normalizeNavGroups(modules) {
  const groups = modules.map((m) => ({
    number: m.number,
    code: m.code,
    name: (m.name || '').toUpperCase(),
    links: filterNavLinksByRole(
      (m.links || []).filter((l) => l.route && !TOP_LEVEL_NAV_ROUTES.has(l.route)),
    ),
  }));
  return dedupeNavLinksAcrossGroups(groups);
}

function buildSidebarNavHtml(groups) {
  let html = `
    <a class="nav-link nav-link-primary" data-nav data-nav-primary href="#/dashboard">
      <i class="bi bi-speedometer2 nav-link-icon" aria-hidden="true"></i>
      <span>Dashboard</span>
    </a>
    <div class="nav-primary-divider" aria-hidden="true"></div>
  `;
  groups.forEach((m) => {
    html += `
      <div class="nav-group" data-nav-group="${m.number}" data-nav-code="${resolveModuleCode(m)}">
        <button type="button" class="nav-group-header w-100 text-start border-0 bg-transparent" aria-expanded="false">
          ${renderModuleIconHtml(m, 'nav-group-icon')}
          <span class="nav-group-chevron" aria-hidden="true">▸</span>
          <span class="nav-group-title-text">${m.name}</span>
        </button>
        <div class="nav-group-submenu">
    `;
    m.links.forEach((l) => {
      html += `<a class="nav-link nav-sublink" data-nav href="#/${l.route}">${l.label}</a>`;
    });
    html += `</div></div>`;
  });
  return html;
}

function syncSidebarOpenForRoute(nav, route) {
  const groups = nav.querySelectorAll('.nav-group');
  const closeAll = () => {
    groups.forEach((g) => {
      g.classList.remove('open');
      g.querySelector('.nav-group-header')?.setAttribute('aria-expanded', 'false');
    });
  };
  const openGroup = (group) => {
    if (!group) return;
    closeAll();
    group.classList.add('open');
    group.querySelector('.nav-group-header')?.setAttribute('aria-expanded', 'true');
  };

  closeAll();
  if (TOP_LEVEL_NAV_ROUTES.has(route)) return;

  let activeGroup = null;
  for (const group of groups) {
    if (group.querySelector(`.nav-sublink[data-nav][href="#/${route}"]`)) {
      activeGroup = group;
      break;
    }
  }
  if (activeGroup) openGroup(activeGroup);
}

function bindSidebarAccordion(nav) {
  if (nav.dataset.accordionBound === '1') return;
  nav.dataset.accordionBound = '1';

  const groups = nav.querySelectorAll('.nav-group');
  const closeAll = () => {
    groups.forEach((g) => {
      g.classList.remove('open');
      g.querySelector('.nav-group-header')?.setAttribute('aria-expanded', 'false');
    });
  };
  const openGroup = (group) => {
    if (!group) return;
    closeAll();
    group.classList.add('open');
    group.querySelector('.nav-group-header')?.setAttribute('aria-expanded', 'true');
  };

  groups.forEach((group) => {
    const header = group.querySelector('.nav-group-header');
    if (!header) return;
    header.addEventListener('click', () => {
      if (group.classList.contains('open')) closeAll();
      else openGroup(group);
    });
  });
}

function initSidebarAccordion(nav, route) {
  bindSidebarAccordion(nav);
  syncSidebarOpenForRoute(nav, route);
}

function refreshSidebarForRoute(route) {
  const nav = document.getElementById('sideNav');
  if (!nav) return;
  syncSidebarOpenForRoute(nav, route);
}

async function renderSystemModulesPage(container) {
  container.innerHTML = '<p class="text-muted">Loading key system modules…</p>';
  try {
    const modules = await fetchKeySystemModules();
    container.innerHTML = `
      <div class="mb-4">
        <h2 class="h4">Key System Modules</h2>
        <p class="text-muted">ECD Waste Management Database is organized into six primary modules.</p>
      </div>
      <div class="row g-3">
        ${modules.map((m) => `
          <div class="col-12">
            <div class="card shadow-sm module-card">
              <div class="card-body">
                <div class="d-flex flex-wrap justify-content-between align-items-start gap-2">
                  <div class="d-flex gap-3 align-items-start">
                    ${renderModuleIconHtml(m, 'module-card-icon')}
                    <div>
                      <h3 class="h5 mb-1">${m.name}</h3>
                      <p class="text-muted small mb-2">${m.description}</p>
                    </div>
                  </div>
                  <span class="badge bg-success">${(m.links || []).length} features</span>
                </div>
                <div class="d-flex flex-wrap gap-2">
                  ${(m.links || []).map((l) =>
                    l.route
                      ? `<a href="#/${l.route}" class="btn btn-sm btn-outline-success">${l.label}</a>`
                      : `<span class="btn btn-sm btn-outline-secondary disabled">${l.label}</span>`
                  ).join('')}
                </div>
              </div>
            </div>
          </div>
        `).join('')}
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="alert alert-danger">${err.message}</div>`;
  }
}

async function buildNavFromKeySystem() {
  const nav = document.getElementById('sideNav');
  if (!nav) return;

  const route = typeof getRoute === 'function' ? getRoute() : 'dashboard';

  try {
    const modules = await fetchKeySystemModules();
    const groups = normalizeNavGroups(modules);
    nav.innerHTML = buildSidebarNavHtml(groups);
  } catch {
    nav.innerHTML = buildSidebarNavHtml(SIDEBAR_NAV_GROUPS);
  }

  delete nav.dataset.accordionBound;
  initSidebarAccordion(nav, route);
}
