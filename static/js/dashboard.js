/**
 * MediLens AI - Dashboard Visualizations, Gauges, Filters & Multilingual Toggle
 */

document.addEventListener('DOMContentLoaded', () => {
  // 1. Initialize Chart.js Status Chart
  initStatusChart();

  // 2. Render Reference Range Gauges
  renderRangeGauges();

  // 3. Search & Filter Handlers
  initTestFilters();

  // 4. Multilingual Language Switcher Handler
  initLanguageSwitcher();
});

/**
 * Chart.js Status Breakdown Chart
 */
function initStatusChart() {
  const chartCanvas = document.getElementById('reportStatusChart');
  if (!chartCanvas || typeof Chart === 'undefined') return;

  const normal = parseInt(chartCanvas.dataset.normal || 0);
  const low = parseInt(chartCanvas.dataset.low || 0);
  const high = parseInt(chartCanvas.dataset.high || 0);
  const borderline = parseInt(chartCanvas.dataset.borderline || 0);
  const unknown = parseInt(chartCanvas.dataset.unknown || 0);

  const dataValues = [normal, low, high, borderline, unknown];
  const labels = ['Normal', 'Low', 'High', 'Borderline', 'Uncategorized'];
  const bgColors = ['#10b981', '#3b82f6', '#ef4444', '#f59e0b', '#94a3b8'];

  new Chart(chartCanvas, {
    type: 'doughnut',
    data: {
      labels: labels,
      datasets: [{
        data: dataValues,
        backgroundColor: bgColors,
        borderWidth: 2,
        borderColor: '#ffffff',
        hoverOffset: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: {
            font: { family: "'Plus Jakarta Sans', sans-serif", size: 12 },
            boxWidth: 12,
            padding: 15
          }
        },
        tooltip: {
          callbacks: {
            label: function(context) {
              const total = dataValues.reduce((a, b) => a + b, 0);
              const val = context.raw || 0;
              const pct = total > 0 ? ((val / total) * 100).toFixed(0) : 0;
              return ` ${context.label}: ${val} (${pct}%)`;
            }
          }
        }
      },
      cutout: '70%'
    }
  });
}

/**
 * Reference Range Visual Bar Indicator
 * Maps [ref_min, ref_max] to the middle 50% (25% to 75%) of the track.
 * Values below ref_min map into 0%-25%. Values above ref_max map into 75%-100%.
 */
function renderRangeGauges() {
  const gaugePointers = document.querySelectorAll('.gauge-pointer');

  gaugePointers.forEach(pointer => {
    const val = parseFloat(pointer.dataset.val);
    const min = parseFloat(pointer.dataset.min);
    const max = parseFloat(pointer.dataset.max);

    if (isNaN(val) || isNaN(min) || isNaN(max) || min >= max) {
      pointer.style.display = 'none';
      return;
    }

    let percent = 50;
    const rangeSpan = max - min;

    if (val < min) {
      // 0% to 25% zone
      const lowExtent = rangeSpan * 0.5;
      const distBelow = min - val;
      const ratio = Math.min(distBelow / (lowExtent || 1), 1);
      percent = 25 - (ratio * 20); // between 5% and 25%
    } else if (val > max) {
      // 75% to 100% zone
      const highExtent = rangeSpan * 0.5;
      const distAbove = val - max;
      const ratio = Math.min(distAbove / (highExtent || 1), 1);
      percent = 75 + (ratio * 20); // between 75% and 95%
    } else {
      // Inside normal zone 25% to 75%
      const normRatio = (val - min) / rangeSpan;
      percent = 25 + (normRatio * 50);
    }

    // Clamp between 4% and 96%
    percent = Math.max(4, Math.min(96, percent));
    pointer.style.left = `${percent}%`;
  });
}

/**
 * Filter test cards by status and search query
 */
function initTestFilters() {
  const searchInput = document.getElementById('testSearchInput');
  const statusFilter = document.getElementById('statusFilterSelect');
  const testCards = document.querySelectorAll('.test-result-card');
  const noMatchesAlert = document.getElementById('noMatchesAlert');

  function applyFilters() {
    const query = searchInput ? searchInput.value.toLowerCase().trim() : '';
    const selectedStatus = statusFilter ? statusFilter.value : 'ALL';
    let visibleCount = 0;

    testCards.forEach(card => {
      const name = (card.dataset.name || '').toLowerCase();
      const status = card.dataset.status || '';
      const category = (card.dataset.category || '').toLowerCase();

      const matchesQuery = !query || name.includes(query) || category.includes(query);
      const matchesStatus = selectedStatus === 'ALL' || status === selectedStatus;

      if (matchesQuery && matchesStatus) {
        card.style.display = '';
        visibleCount++;
      } else {
        card.style.display = 'none';
      }
    });

    if (noMatchesAlert) {
      if (visibleCount === 0) {
        noMatchesAlert.classList.remove('d-none');
      } else {
        noMatchesAlert.classList.add('d-none');
      }
    }
  }

  if (searchInput) searchInput.addEventListener('input', applyFilters);
  if (statusFilter) statusFilter.addEventListener('change', applyFilters);
}

/**
 * Dynamic Language Switcher (English, Hindi, Kannada)
 */
function initLanguageSwitcher() {
  const langButtons = document.querySelectorAll('.lang-select-btn');
  if (!langButtons.length) return;

  langButtons.forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const targetLang = btn.dataset.lang; // 'en', 'hi', 'kn'
      const langName = btn.textContent.trim();

      // Update active button indicator
      langButtons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');

      const currentLangLabel = document.getElementById('currentLangLabel');
      if (currentLangLabel) currentLangLabel.textContent = langName;

      // Update all test explanation texts
      const explanationNodes = document.querySelectorAll('.test-explanation-text');
      explanationNodes.forEach(node => {
        if (targetLang === 'en') {
          node.textContent = node.dataset.en || node.textContent;
        } else if (targetLang === 'hi') {
          node.textContent = node.dataset.hi || node.dataset.en || node.textContent;
        } else if (targetLang === 'kn') {
          node.textContent = node.dataset.kn || node.dataset.en || node.textContent;
        }
      });

      showToast(`Explanations updated to ${langName}. Numerical values & test names remain standard.`, 'info');
    });
  });
}
