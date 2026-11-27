/**
 * SmartResume AI — Main JavaScript
 */

document.addEventListener('DOMContentLoaded', () => {

  // ── Mobile sidebar toggle ──────────────────────────────────────────
  const toggleBtn = document.getElementById('sidebarToggle');
  const sidebar   = document.getElementById('sidebar');

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => {
      sidebar.classList.toggle('show');
    });

    // Close on outside click
    document.addEventListener('click', (e) => {
      if (window.innerWidth < 992
          && sidebar.classList.contains('show')
          && !sidebar.contains(e.target)
          && e.target !== toggleBtn) {
        sidebar.classList.remove('show');
      }
    });
  }

  // ── Auto-dismiss alerts ───────────────────────────────────────────
  document.querySelectorAll('.alert:not(.alert-info):not(.alert-warning)').forEach(alert => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      if (bsAlert) bsAlert.close();
    }, 5000);
  });

  // ── Animate progress bars on page load ───────────────────────────
  const progressBars = document.querySelectorAll('.progress-bar[style*="width"]');
  progressBars.forEach(bar => {
    const target = bar.style.width;
    bar.style.width = '0%';
    requestAnimationFrame(() => {
      bar.style.transition = 'width 1s ease';
      bar.style.width = target;
    });
  });

  // ── Tooltips ─────────────────────────────────────────────────────
  document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(el => {
    new bootstrap.Tooltip(el);
  });

  // ── Confirm on delete buttons ─────────────────────────────────────
  document.querySelectorAll('[data-confirm]').forEach(btn => {
    btn.addEventListener('click', (e) => {
      if (!confirm(btn.dataset.confirm || 'Are you sure?')) {
        e.preventDefault();
      }
    });
  });

  // ── Chart.js global defaults ──────────────────────────────────────
  if (typeof Chart !== 'undefined') {
    Chart.defaults.font.family = "'Inter', sans-serif";
    Chart.defaults.font.size = 12;
    Chart.defaults.color = '#6b7280';
  }

});
