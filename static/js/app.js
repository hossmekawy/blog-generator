/* ============================================================
   ContentAgent — global JS utilities
   ============================================================ */

// ------------------------------------------------------------------
// Toast notifications
// ------------------------------------------------------------------
(function () {
  const container = document.createElement('div');
  container.id = 'toast-container';
  document.body.appendChild(container);
})();

function showToast(type, message, duration = 4000) {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transition = 'opacity .3s';
    setTimeout(() => toast.remove(), 350);
  }, duration);
}

// ------------------------------------------------------------------
// Auto-dismiss flash messages after 5 s
// ------------------------------------------------------------------
document.querySelectorAll('.flash').forEach(el => {
  setTimeout(() => {
    el.style.opacity = '0';
    el.style.transition = 'opacity .4s';
    setTimeout(() => el.remove(), 450);
  }, 5000);
});

// ------------------------------------------------------------------
// Close modal on overlay click
// ------------------------------------------------------------------
document.querySelectorAll('.modal-overlay').forEach(overlay => {
  overlay.addEventListener('click', e => {
    if (e.target === overlay) overlay.style.display = 'none';
  });
});

// ------------------------------------------------------------------
// Close modal on Escape key
// ------------------------------------------------------------------
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    document.querySelectorAll('.modal-overlay').forEach(m => {
      m.style.display = 'none';
    });
  }
});

// ------------------------------------------------------------------
// Live activity feed refresh (dashboard only)
// ------------------------------------------------------------------
if (document.getElementById('activity-feed')) {
  setInterval(async () => {
    try {
      const r = await fetch('/logs/api?limit=15');
      const logs = await r.json();
      const feed = document.getElementById('activity-feed');
      if (!logs.length) return;

      feed.innerHTML = logs.map(log => `
        <div class="activity-item activity-${log.status}">
          <div class="activity-dot"></div>
          <div class="activity-body">
            <div class="activity-msg">${escapeHtml(log.message.substring(0, 90))}</div>
            <div class="activity-meta">
              <span class="badge badge-${log.status} badge-sm">${log.action}</span>
              <span class="text-muted">${new Date(log.timestamp).toLocaleTimeString()}</span>
            </div>
          </div>
        </div>
      `).join('');
    } catch (_) { /* silent */ }
  }, 15000);
}

// ------------------------------------------------------------------
// Helpers
// ------------------------------------------------------------------
function escapeHtml(str) {
  const el = document.createElement('div');
  el.appendChild(document.createTextNode(str));
  return el.innerHTML;
}
