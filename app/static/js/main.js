/**
 * SmartResume AI — Main JavaScript
 */

document.addEventListener('DOMContentLoaded', () => {

  // ── Mobile sidebar toggle + overlay ───────────────────────────────
  const toggleBtn = document.getElementById('sidebarToggle');
  const sidebar   = document.getElementById('sidebar');
  const overlay   = document.getElementById('sidebarOverlay');

  function openSidebar() {
    sidebar.classList.add('show');
    if (overlay) overlay.classList.add('show');
    document.body.style.overflow = 'hidden';
  }

  function closeSidebar() {
    sidebar.classList.remove('show');
    if (overlay) overlay.classList.remove('show');
    document.body.style.overflow = '';
  }

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => {
      sidebar.classList.contains('show') ? closeSidebar() : openSidebar();
    });
  }

  if (overlay) {
    overlay.addEventListener('click', closeSidebar);
  }

  // Close sidebar on Escape key
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && sidebar && sidebar.classList.contains('show')) {
      closeSidebar();
    }
  });

  // Close sidebar when navigating on mobile (link click inside sidebar)
  if (sidebar) {
    sidebar.querySelectorAll('.sidebar-link').forEach(link => {
      link.addEventListener('click', () => {
        if (window.innerWidth < 992) closeSidebar();
      });
    });
  }

  // ── Auto-dismiss alerts after 5 s (not info/warning) ─────────────
  document.querySelectorAll('.alert:not(.alert-info):not(.alert-warning)').forEach(alert => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      if (bsAlert) bsAlert.close();
    }, 5000);
  });

  // ── Animate progress bars on page load ───────────────────────────
  document.querySelectorAll('.progress-bar[style*="width"]').forEach(bar => {
    const target = bar.style.width;
    bar.style.width = '0%';
    requestAnimationFrame(() => {
      bar.style.transition = 'width 1s ease';
      bar.style.width = target;
    });
  });

  // ── Bootstrap tooltips ───────────────────────────────────────────
  document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(el => {
    new bootstrap.Tooltip(el, { trigger: 'hover focus' });
  });

  // ── Confirm on data-confirm buttons ──────────────────────────────
  document.querySelectorAll('[data-confirm]').forEach(btn => {
    btn.addEventListener('click', (e) => {
      if (!confirm(btn.dataset.confirm || 'Are you sure?')) {
        e.preventDefault();
      }
    });
  });

  // ── Chart.js global defaults ──────────────────────────────────────
  if (typeof Chart !== 'undefined') {
    Chart.defaults.font.family = "'Plus Jakarta Sans', 'Inter', sans-serif";
    Chart.defaults.font.size = 12;
    Chart.defaults.color = '#78716c';
  }

  // ── Loading overlay helpers (exposed globally) ────────────────────
  window.SmartResume = {
    showLoading(msg = 'Analysing your resume with AI…') {
      const overlay = document.getElementById('loadingOverlay');
      const msgEl   = document.getElementById('loadingMsg');
      if (overlay) {
        if (msgEl) msgEl.textContent = msg;
        overlay.classList.add('show');
      }
    },
    hideLoading() {
      const overlay = document.getElementById('loadingOverlay');
      if (overlay) overlay.classList.remove('show');
    }
  };

  // ── Upload form: show loading overlay on submit ───────────────────
  const uploadForm = document.getElementById('uploadForm');
  if (uploadForm) {
    uploadForm.addEventListener('submit', (e) => {
      const fileInput = document.getElementById('resumeFile');
      if (!fileInput || !fileInput.files.length) {
        e.preventDefault();
        showFieldError(fileInput || uploadForm, 'Please select a file before uploading.');
        return;
      }
      const file = fileInput.files[0];

      // Client-side file type check
      const allowed = ['.pdf', '.docx', '.doc', '.txt', '.rtf'];
      const ext = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();
      if (!allowed.includes(ext)) {
        e.preventDefault();
        showFieldError(fileInput, `Unsupported file type "${ext}". Please upload PDF, DOCX, DOC, TXT, or RTF.`);
        return;
      }

      // Client-side size check (10 MB)
      if (file.size > 10 * 1024 * 1024) {
        e.preventDefault();
        showFieldError(fileInput, 'File is too large. Maximum size is 10 MB.');
        return;
      }

      window.SmartResume.showLoading('Uploading and analysing your resume…');
      const btn = uploadForm.querySelector('#uploadBtn');
      if (btn) {
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>Analysing…';
        btn.disabled = true;
      }
    });
  }

  // ── Analysis forms: show loading on submit ────────────────────────
  document.querySelectorAll('form[data-loading]').forEach(form => {
    form.addEventListener('submit', () => {
      window.SmartResume.showLoading(form.dataset.loading);
    });
  });

  // ── Inline field error helper ─────────────────────────────────────
  function showFieldError(field, message) {
    // Remove any existing error
    const existing = field.parentElement.querySelector('.field-error-msg');
    if (existing) existing.remove();
    field.classList.add('is-invalid');
    const msg = document.createElement('div');
    msg.className = 'invalid-feedback field-error-msg d-block';
    msg.textContent = message;
    field.parentElement.appendChild(msg);
    field.focus();
    field.addEventListener('input', () => {
      field.classList.remove('is-invalid');
      msg.remove();
    }, { once: true });
  }

  // ── Password strength meter (register page) ───────────────────────
  const pwField = document.getElementById('password');
  if (pwField && document.querySelector('[name="confirm_password"]')) {
    const meter = document.createElement('div');
    meter.className = 'password-strength mt-1';
    meter.innerHTML = `
      <div class="progress" style="height:4px;border-radius:2px;">
        <div class="progress-bar" id="pwStrengthBar" style="width:0%;transition:width .3s,background .3s;"></div>
      </div>
      <div id="pwStrengthLabel" class="text-muted" style="font-size:11px;margin-top:3px;"></div>`;
    pwField.parentElement.after(meter);

    pwField.addEventListener('input', () => {
      const val = pwField.value;
      let score = 0;
      if (val.length >= 8)              score++;
      if (/[A-Z]/.test(val))            score++;
      if (/[0-9]/.test(val))            score++;
      if (/[^A-Za-z0-9]/.test(val))     score++;

      const bar   = document.getElementById('pwStrengthBar');
      const label = document.getElementById('pwStrengthLabel');
      const levels = [
        { pct: '0%',   bg: '',            text: '' },
        { pct: '25%',  bg: '#dc2626',     text: 'Weak' },
        { pct: '50%',  bg: '#d97706',     text: 'Fair' },
        { pct: '75%',  bg: '#2563eb',     text: 'Good' },
        { pct: '100%', bg: '#16a34a',     text: 'Strong' },
      ];
      bar.style.width      = levels[score].pct;
      bar.style.background = levels[score].bg;
      label.textContent    = levels[score].text;
      label.style.color    = levels[score].bg;
    });

    // Confirm password match check
    const confirmField = document.querySelector('[name="confirm_password"]');
    confirmField.addEventListener('input', () => {
      if (confirmField.value && confirmField.value !== pwField.value) {
        confirmField.classList.add('is-invalid');
        let msg = confirmField.parentElement.querySelector('.pw-match-msg');
        if (!msg) {
          msg = document.createElement('div');
          msg.className = 'invalid-feedback pw-match-msg d-block';
          msg.textContent = 'Passwords do not match.';
          confirmField.parentElement.appendChild(msg);
        }
      } else {
        confirmField.classList.remove('is-invalid');
        const msg = confirmField.parentElement.querySelector('.pw-match-msg');
        if (msg) msg.remove();
      }
    });
  }

  // ── Skill tag input preview (edit_parsed.html) ────────────────────
  document.querySelectorAll('input[data-tags-preview]').forEach(input => {
    const targetId = input.dataset.tagsPreview;
    const preview  = document.getElementById(targetId);
    if (!preview) return;

    function renderTags() {
      const tags = input.value.split(',').map(t => t.trim()).filter(Boolean);
      preview.innerHTML = tags.map(t =>
        `<span class="skill-tag skill-tag-blue me-1 mb-1">${t}</span>`
      ).join('');
    }

    renderTags();
    input.addEventListener('input', renderTags);
  });

});
