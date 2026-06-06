/**
 * Responsive layout: orientation changes, mobile viewport, map resize.
 */

function setMobileViewportHeight() {
  document.documentElement.style.setProperty(
    '--app-vh',
    `${window.innerHeight * 0.01}px`,
  );
}

function closeMobileSidebar() {
  const sidebar = document.getElementById('sidebarCol');
  if (!sidebar || window.matchMedia('(min-width: 992px)').matches) return;
  const instance = window.bootstrap?.Offcanvas?.getInstance(sidebar);
  instance?.hide();
}

function invalidateMapsOnResize() {
  if (typeof mainMap !== 'undefined' && mainMap) {
    setTimeout(() => mainMap.invalidateSize(), 150);
  }
  document.querySelectorAll('.crud-mini-map').forEach((el) => {
    if (el._leaflet_map) {
      setTimeout(() => el._leaflet_map.invalidateSize(), 150);
    }
  });
}

function onLayoutChange() {
  setMobileViewportHeight();
  document.body.classList.toggle(
    'is-landscape',
    window.matchMedia('(orientation: landscape)').matches,
  );
  document.body.classList.toggle(
    'is-portrait',
    window.matchMedia('(orientation: portrait)').matches,
  );
  invalidateMapsOnResize();
}

function bindSidebarNavDismiss() {
  const sideNav = document.getElementById('sideNav');
  if (!sideNav || sideNav.dataset.dismissBound === '1') return;
  sideNav.dataset.dismissBound = '1';
  sideNav.addEventListener('click', (e) => {
    if (e.target.closest('[data-nav]')) closeMobileSidebar();
  });
}

function initResponsiveLayout() {
  setMobileViewportHeight();
  onLayoutChange();

  window.addEventListener('resize', onLayoutChange, { passive: true });
  window.addEventListener('orientationchange', () => {
    setTimeout(onLayoutChange, 100);
  });

  bindSidebarNavDismiss();

  const observer = new MutationObserver(() => bindSidebarNavDismiss());
  const sideNav = document.getElementById('sideNav');
  if (sideNav) {
    observer.observe(sideNav, { childList: true, subtree: true });
  }
}

document.addEventListener('DOMContentLoaded', initResponsiveLayout);
