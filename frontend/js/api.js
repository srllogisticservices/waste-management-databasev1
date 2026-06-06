const TOKEN_KEY = 'ecd_wmdb_token';

function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
  window.currentUserProfile = null;
}

function userCanDeleteData() {
  return window.currentUserProfile?.can_delete_data === true;
}

function userIsSystemAdmin() {
  return window.currentUserProfile?.is_system_admin === true;
}

function getRolePermissions() {
  return window.currentUserProfile?.role_permissions || {};
}

function userCanAccessRoute(route) {
  const perms = getRolePermissions();
  if (perms.is_system_admin) return true;
  if (!perms.allowed_routes) return true;
  return perms.allowed_routes.includes(route);
}

function userCanAccessStaffPortal() {
  return getRolePermissions().can_access_staff_portal !== false;
}

function userCanExportData() {
  return getRolePermissions().can_export_data === true;
}

function userCanViewReports() {
  return getRolePermissions().can_view_reports === true;
}

function userCanImportData() {
  return getRolePermissions().can_import_data === true;
}

function userCanApproveData() {
  return getRolePermissions().can_approve_data === true;
}

async function loadCurrentUserProfile() {
  if (!getToken()) {
    window.currentUserProfile = null;
    return null;
  }
  try {
    window.currentUserProfile = await apiFetch('/users/me/');
  } catch {
    window.currentUserProfile = null;
  }
  return window.currentUserProfile;
}

function authHeaders(extra = {}, json = true) {
  const headers = { ...extra };
  if (json) headers['Content-Type'] = 'application/json';
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  return headers;
}

async function apiFetch(path, options = {}) {
  const json = options.body && typeof options.body === 'string';
  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: authHeaders(options.headers || {}, json),
    });
  } catch {
    throw new Error(
      'Cannot reach the server. Start the backend from the backend folder '
      + '(python manage.py runserver) and open http://127.0.0.1:8000/'
    );
  }
  if (res.status === 401) {
    clearToken();
    const route = (window.location.hash || '#/dashboard').replace('#/', '').split('?')[0] || 'dashboard';
    if (!['dashboard', 'public-complaint', 'login'].includes(route)) {
      window.location.hash = '#/login';
    }
    throw new Error('Session expired. Please log in again.');
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    const msg = err.detail || err.error || JSON.stringify(err) || res.statusText;
    throw new Error(typeof msg === 'string' ? msg : 'Request failed');
  }
  if (res.status === 204) return null;
  const ct = res.headers.get('content-type') || '';
  if (ct.includes('application/json')) return res.json();
  return res;
}

async function apiList(endpoint, page = 1) {
  const join = endpoint.includes('?') ? '&' : '?';
  const data = await apiFetch(`${endpoint}${join}page=${page}`);
  if (Array.isArray(data)) return { results: data, count: data.length, next: null, previous: null };
  return data;
}

async function apiUpload(path, formData) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: authHeaders({}, false),
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

async function apiDownload(path) {
  const res = await fetch(`${API_BASE}${path}`, { headers: authHeaders({}, false) });
  if (!res.ok) throw new Error('Download failed');
  return res.blob();
}

async function login(username, password) {
  const data = await apiFetch('/auth/login/', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  });
  setToken(data.access);
  return data;
}

async function logout() {
  if (getToken()) {
    try {
      await apiFetch('/auth/logout/', { method: 'POST' });
    } catch {
      /* still clear local session */
    }
  }
  clearToken();
}

async function fetchDashboard() {
  const path = getToken() ? '/dashboard/summary/' : '/dashboard/public/';
  return apiFetch(path);
}

async function fetchMapMarkers(layer = 'all') {
  return apiFetch(`/maps/markers/?layer=${layer}`);
}

async function fetchImportModules() {
  return apiFetch('/import/modules/');
}

function exportUrl(format) {
  return `${API_BASE}/export/waste-records/?format=${format}`;
}
