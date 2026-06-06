let mainMap = null;
let markersLayer = null;

async function renderMapsPage(container) {
  container.innerHTML = `
    <div class="d-flex flex-column flex-sm-row justify-content-between align-items-stretch align-items-sm-center gap-2 mb-3">
      <h2 class="h4 mb-0">GIS Map</h2>
      <select id="mapLayerFilter" class="form-select form-select-sm w-100 w-sm-auto">
        <option value="all">All layers</option>
        <option value="complaints">Complaints</option>
        <option value="illegal-dumping">Illegal dumping</option>
        <option value="disposal-sites">Landfill / disposal destinations</option>
      </select>
    </div>
    <div id="mainMap" class="map-container rounded shadow-sm"></div>
    <p class="text-muted small mt-2">Click markers for details. Data from GPS fields on complaints, enforcement, and disposal sites.</p>
  `;
  const filter = container.querySelector('#mapLayerFilter');
  filter.addEventListener('change', () => loadMapMarkers(container, filter.value));

  if (mainMap) {
    mainMap.remove();
    mainMap = null;
  }
  mainMap = L.map('mainMap').setView([-19.0154, 29.1549], 6);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap contributors',
    maxZoom: 19,
  }).addTo(mainMap);
  markersLayer = L.layerGroup().addTo(mainMap);
  await loadMapMarkers(container, 'all');
  scheduleMapResize(mainMap);
}

function scheduleMapResize(map) {
  if (!map) return;
  [100, 350, 700].forEach((ms) => {
    setTimeout(() => map.invalidateSize(), ms);
  });
}

async function loadMapMarkers(container, layer) {
  const status = container.querySelector('.map-status') || document.createElement('p');
  status.className = 'map-status text-muted small mt-1';
  status.textContent = 'Loading markers…';
  if (!container.querySelector('.map-status')) {
    container.appendChild(status);
  }
  try {
    const data = await fetchMapMarkers(layer);
    markersLayer.clearLayers();
    const colors = {
      complaint: '#dc3545',
      illegal_dumping: '#fd7e14',
      disposal_site: '#198754',
    };
    data.markers.forEach((m) => {
      const icon = L.divIcon({
        className: 'map-dot',
        html: `<span style="background:${colors[m.type] || '#0d6efd'}"></span>`,
        iconSize: [14, 14],
      });
      L.marker([m.lat, m.lng], { icon })
        .bindPopup(m.popup)
        .addTo(markersLayer);
    });
    status.textContent = `${data.count} marker(s) on map`;
    if (data.markers.length) {
      const bounds = L.latLngBounds(data.markers.map((m) => [m.lat, m.lng]));
      mainMap.fitBounds(bounds.pad(0.2));
    }
  } catch (err) {
    status.textContent = err.message;
  }
}
