/**
 * MediLens AI - Global Application Helper Scripts
 */

document.addEventListener('DOMContentLoaded', () => {
  // Initialize Bootstrap Tooltips if available
  const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
  if (typeof bootstrap !== 'undefined' && bootstrap.Tooltip) {
    tooltipTriggerList.map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));
  }

  // Auto-hide alert toasts if any
  const alerts = document.querySelectorAll('.alert-dismissible');
  alerts.forEach(alert => {
    setTimeout(() => {
      if (typeof bootstrap !== 'undefined' && bootstrap.Alert) {
        const bsAlert = new bootstrap.Alert(alert);
        bsAlert.close();
      }
    }, 6000);
  });
});

/**
 * Show a floating toast notification
 */
function showToast(message, type = 'info') {
  const toastContainer = document.getElementById('toast-container');
  if (!toastContainer) {
    const cont = document.createElement('div');
    cont.id = 'toast-container';
    cont.style.position = 'fixed';
    cont.style.bottom = '20px';
    cont.style.right = '20px';
    cont.style.zIndex = '9999';
    document.body.appendChild(cont);
  }

  const toastEl = document.createElement('div');
  const bgClass = type === 'success' ? 'bg-success' : type === 'error' ? 'bg-danger' : 'bg-dark';
  toastEl.className = `toast align-items-center text-white ${bgClass} border-0 show mb-2 shadow`;
  toastEl.setAttribute('role', 'alert');
  toastEl.innerHTML = `
    <div class="d-flex">
      <div class="toast-body d-flex align-items-center gap-2">
        <i class="bi ${type === 'success' ? 'bi-check-circle-fill' : type === 'error' ? 'bi-exclamation-octagon-fill' : 'bi-info-circle-fill'}"></i>
        <span>${message}</span>
      </div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
    </div>
  `;

  document.getElementById('toast-container').appendChild(toastEl);
  setTimeout(() => {
    toastEl.remove();
  }, 4500);
}
