async function fetchApplicationLayers() {
  const data = await apiList('/system-layers/', 1);
  return data.results || [];
}

async function renderApplicationLayerPage(container) {
  container.innerHTML = '<p class="text-muted">Loading application layer…</p>';
  try {
    const layers = await fetchApplicationLayers();
    const layer = layers.find((l) => l.code === 'application') || layers[0];
    if (!layer) {
      container.innerHTML = `
        <div class="alert alert-warning">
          Application layer not seeded. Run:
          <code>python manage.py seed_application_modules</code>
        </div>`;
      return;
    }
    const modules = layer.modules || [];
    container.innerHTML = `
      <div class="mb-4">
        <h2 class="h4">${layer.section_number} ${layer.title}</h2>
        <p class="text-muted">${layer.description}</p>
      </div>
      <div class="row g-3">
        ${modules.map((m) => `
          <div class="col-md-6 col-lg-4">
            <div class="card h-100 shadow-sm module-card">
              <div class="card-body">
                <h3 class="h6 card-title">${m.name}</h3>
                <p class="card-text small text-muted">${m.description}</p>
                ${m.responsibilities ? `<p class="small mb-2"><strong>Functions:</strong> ${m.responsibilities}</p>` : ''}
                ${m.frontend_route ? `<a href="#/${m.frontend_route}" class="btn btn-sm btn-outline-success">Open module</a>` : ''}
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

async function renderDatabaseLayerPage(container) {
  container.innerHTML = '<p class="text-muted">Loading database layer…</p>';
  try {
    const layers = await fetchApplicationLayers();
    const layer = layers.find((l) => l.code === 'database');
    if (!layer) {
      container.innerHTML = `
        <div class="alert alert-warning">
          Database layer not seeded. Run:
          <code>python manage.py seed_database_layer</code>
        </div>`;
      return;
    }
    const domains = layer.storage_domains || [];
    container.innerHTML = `
      <div class="mb-4">
        <h2 class="h4">${layer.section_number} ${layer.title}</h2>
        <p class="text-muted">${layer.description}</p>
        <span class="badge bg-primary">MySQL (production) / SQLite (development)</span>
      </div>
      <div class="table-responsive">
        <table class="table table-sm table-hover bg-white shadow-sm">
          <thead class="table-light">
            <tr>
              <th>Data domain</th>
              <th>Stores</th>
              <th>Django apps</th>
              <th>Models</th>
            </tr>
          </thead>
          <tbody>
            ${domains.map((d) => `
              <tr>
                <td><strong>${d.name}</strong><br><span class="small text-muted">${d.description || ''}</span></td>
                <td class="small">${d.stores || '—'}</td>
                <td class="small"><code>${d.django_apps || '—'}</code></td>
                <td class="small"><code>${d.example_models || '—'}</code></td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="alert alert-danger">${err.message}</div>`;
  }
}

async function buildNavFromModules() {
  const nav = document.getElementById('sideNav');
  if (!nav) return;
  const staticItems = [
    { hash: '#/dashboard', label: 'Dashboard' },
    { hash: '#/application-layer', label: 'Application Layer (2.2)' },
    { hash: '#/database-management', label: 'Database Management (2.3)' },
    { hash: '#/maps', label: 'GIS Map' },
    { hash: '#/import', label: 'Import Data' },
    { hash: '#/public-complaint', label: 'Public Complaint' },
  ];
  try {
    const layers = await fetchApplicationLayers();
    const layer = layers.find((l) => l.code === 'application');
    const moduleLinks = (layer?.modules || [])
      .filter((m) => m.frontend_route)
      .map((m) => ({
        hash: `#/${m.frontend_route}`,
        label: m.name,
      }));
    const extraRoutes = [
      { hash: '#/enquiries', label: 'Enquiries' },
      { hash: '#/collection-records', label: 'Collection Records' },
      { hash: '#/municipalities', label: 'Municipalities' },
      { hash: '#/disposal-sites', label: 'Landfill / Disposal Destinations' },
    ];
    const seen = new Set(moduleLinks.map((l) => l.hash));
    extraRoutes.forEach((r) => {
      if (!seen.has(r.hash)) moduleLinks.push(r);
    });
    const all = [
      staticItems[0],
      staticItems[1],
      staticItems[2],
      ...moduleLinks.sort((a, b) => a.label.localeCompare(b.label)),
      ...staticItems.slice(3),
    ];
    nav.innerHTML = all.map((item) =>
      `<a class="nav-link" data-nav href="${item.hash}">${item.label}</a>`
    ).join('');
  } catch {
    nav.innerHTML = NAV_ITEMS.map((item) =>
      `<a class="nav-link" data-nav href="${item.hash}">${item.label}</a>`
    ).join('');
  }
}
