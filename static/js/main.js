/**
 * SEO Analyzer Pro — Main JavaScript
 * Handles theme, animations, charts, exports, and analysis flow.
 */

/* --- Theme Toggle --- */
(function initTheme() {
    const saved = localStorage.getItem('seo-theme') || 'dark';
    document.documentElement.setAttribute('data-theme', saved);
    updateThemeIcon(saved);
})();

document.getElementById('themeToggle')?.addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme');
    const next = current === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('seo-theme', next);
    updateThemeIcon(next);
    showToast('Theme Changed', `Switched to ${next} mode`, 'info');
});

function updateThemeIcon(theme) {
    const icon = document.getElementById('themeIcon');
    if (icon) {
        icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
    }
}

/* --- Navbar Scroll Effect --- */
window.addEventListener('scroll', () => {
    const nav = document.getElementById('mainNav');
    if (nav) {
        nav.classList.toggle('scrolled', window.scrollY > 50);
    }
});

/* --- AOS Init --- */
document.addEventListener('DOMContentLoaded', () => {
    if (typeof AOS !== 'undefined') {
        AOS.init({ duration: 700, once: true, offset: 80 });
    }
});

/* --- Toast Notifications --- */
function showToast(title, message, type = 'success') {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const icons = { success: 'check-circle', error: 'x-circle', info: 'info-circle', warning: 'exclamation-triangle' };
    const id = 'toast-' + Date.now();

    const html = `
        <div class="toast toast-custom show" id="${id}" role="alert">
            <div class="toast-header">
                <i class="bi bi-${icons[type] || icons.info} me-2 text-${type === 'error' ? 'danger' : type}"></i>
                <strong class="me-auto">${title}</strong>
                <button type="button" class="btn-close btn-close-white" data-bs-dismiss="toast"></button>
            </div>
            <div class="toast-body">${message}</div>
        </div>`;

    container.insertAdjacentHTML('beforeend', html);
    setTimeout(() => document.getElementById(id)?.remove(), 5000);
}

/* --- Animated Counters --- */
function initAnimatedCounters() {
    const counters = document.querySelectorAll('[data-count]');
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                animateCounter(entry.target);
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.5 });

    counters.forEach(c => observer.observe(c));
}

function animateCounter(el) {
    const target = parseInt(el.getAttribute('data-count'), 10);
    const duration = 1500;
    const start = performance.now();

    function update(now) {
        const progress = Math.min((now - start) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = Math.floor(eased * target);
        if (progress < 1) requestAnimationFrame(update);
    }
    requestAnimationFrame(update);
}

/* --- Search Suggestions --- */
function initSearchSuggestions(inputId, containerId) {
    const input = document.getElementById(inputId);
    const container = document.getElementById(containerId);
    if (!input || !container) return;

    const suggestions = [
        'https://example.com',
        'https://google.com',
        'https://github.com',
        'https://wikipedia.org',
    ];

    container.innerHTML = suggestions.map(s =>
        `<span class="suggestion-chip" data-url="${s}">${s.replace('https://', '')}</span>`
    ).join('');

    container.addEventListener('click', (e) => {
        if (e.target.classList.contains('suggestion-chip')) {
            input.value = e.target.getAttribute('data-url');
            input.focus();
        }
    });
}

/* --- Analyze Form with Loading --- */
function initAnalyzeForm(formId, inputId, btnId) {
    const form = document.getElementById(formId);
    if (!form) return;

    form.addEventListener('submit', (e) => {
        const url = document.getElementById(inputId)?.value?.trim();
        if (!url) {
            e.preventDefault();
            showToast('Validation Error', 'Please enter a valid website URL', 'error');
            return;
        }

        if (!isValidUrl(url)) {
            e.preventDefault();
            showToast('Invalid URL', 'Please enter a valid URL (e.g., https://example.com)', 'error');
            return;
        }

        showLoadingOverlay();
    });
}

function isValidUrl(string) {
    try {
        const url = string.startsWith('http') ? string : 'https://' + string;
        new URL(url);
        return true;
    } catch {
        return false;
    }
}

/* --- Loading Overlay --- */
function showLoadingOverlay() {
    const overlay = document.getElementById('loadingOverlay');
    if (!overlay) return;

    overlay.classList.add('active');
    document.body.style.overflow = 'hidden';

    const steps = [
        { text: 'Checking website...', progress: 15, step: 1 },
        { text: 'Analyzing metadata...', progress: 30, step: 2 },
        { text: 'Checking images...', progress: 45, step: 3 },
        { text: 'Checking links...', progress: 60, step: 4 },
        { text: 'Analyzing performance...', progress: 80, step: 5 },
        { text: 'Generating report...', progress: 95, step: 6 },
    ];

    let i = 0;
    const stepEl = document.getElementById('loadingStep');
    const progressEl = document.getElementById('loadingProgress');

    function nextStep() {
        if (i >= steps.length) return;
        const s = steps[i];

        if (stepEl) stepEl.textContent = s.text;
        if (progressEl) progressEl.style.width = s.progress + '%';

        document.querySelectorAll('.step-item').forEach(el => {
            const num = parseInt(el.getAttribute('data-step'), 10);
            el.classList.remove('active', 'done');
            if (num < s.step) el.classList.add('done');
            else if (num === s.step) el.classList.add('active');
        });

        i++;
        if (i < steps.length) {
            setTimeout(nextStep, 800 + Math.random() * 400);
        }
    }

    nextStep();
}

/* --- Chart Defaults --- */
const chartColors = {
    primary: '#6366f1',
    secondary: '#06b6d4',
    success: '#10b981',
    warning: '#f59e0b',
    danger: '#ef4444',
    purple: '#8b5cf6',
    pink: '#ec4899',
};

const chartDefaults = {
    color: '#9898a8',
    borderColor: 'rgba(255,255,255,0.08)',
};

function getChartTheme() {
    const isDark = document.documentElement.getAttribute('data-theme') !== 'light';
    return {
        text: isDark ? '#9898a8' : '#4a4a5a',
        grid: isDark ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.06)',
    };
}

/* --- Score Gauge --- */
function initScoreGauge(score) {
    const canvas = document.getElementById('scoreGauge');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const theme = getChartTheme();
    const percentage = score / 100;

    new Chart(ctx, {
        type: 'doughnut',
        data: {
            datasets: [{
                data: [score, 100 - score],
                backgroundColor: [
                    score >= 80 ? chartColors.success :
                    score >= 60 ? chartColors.warning : chartColors.danger,
                    'rgba(255,255,255,0.06)',
                ],
                borderWidth: 0,
                circumference: 180,
                rotation: 270,
            }],
        },
        options: {
            responsive: false,
            cutout: '78%',
            plugins: { legend: { display: false }, tooltip: { enabled: false } },
            animation: { animateRotate: true, duration: 1500 },
        },
    });
}

/* --- Report Charts --- */
function initReportCharts(data, score) {
    if (typeof Chart === 'undefined' || !data) return;
    const theme = getChartTheme();

    // Radar Chart
    const radarEl = document.getElementById('radarChart');
    if (radarEl && data.radar) {
        new Chart(radarEl, {
            type: 'radar',
            data: {
                labels: data.radar.labels,
                datasets: [{
                    label: 'Score',
                    data: data.radar.scores,
                    backgroundColor: 'rgba(99, 102, 241, 0.2)',
                    borderColor: chartColors.primary,
                    borderWidth: 2,
                    pointBackgroundColor: chartColors.primary,
                    pointRadius: 4,
                }, {
                    label: 'Max',
                    data: data.radar.maxes,
                    backgroundColor: 'rgba(6, 182, 212, 0.05)',
                    borderColor: 'rgba(6, 182, 212, 0.3)',
                    borderWidth: 1,
                    borderDash: [5, 5],
                    pointRadius: 0,
                }],
            },
            options: {
                responsive: true,
                scales: {
                    r: {
                        beginAtZero: true,
                        ticks: { display: false, stepSize: 5 },
                        grid: { color: theme.grid },
                        angleLines: { color: theme.grid },
                        pointLabels: { color: theme.text, font: { size: 11 } },
                    },
                },
                plugins: { legend: { labels: { color: theme.text } } },
            },
        });
    }

    // Doughnut Chart
    const doughnutEl = document.getElementById('doughnutChart');
    if (doughnutEl && data.doughnut) {
        new Chart(doughnutEl, {
            type: 'doughnut',
            data: {
                labels: ['Pass', 'Fail'],
                datasets: [{
                    data: [data.doughnut.pass, data.doughnut.fail],
                    backgroundColor: [chartColors.success, chartColors.danger],
                    borderWidth: 0,
                }],
            },
            options: {
                responsive: true,
                cutout: '65%',
                plugins: {
                    legend: { position: 'bottom', labels: { color: theme.text, padding: 15 } },
                },
            },
        });
    }

    // Bar Chart
    const barEl = document.getElementById('barChart');
    if (barEl && data.bar) {
        new Chart(barEl, {
            type: 'bar',
            data: {
                labels: data.bar.labels,
                datasets: [{
                    data: data.bar.values,
                    backgroundColor: data.bar.values.map(v =>
                        v ? chartColors.success : chartColors.danger
                    ),
                    borderRadius: 4,
                    barThickness: 12,
                }],
            },
            options: {
                responsive: true,
                indexAxis: 'y',
                scales: {
                    x: { display: false, max: 1 },
                    y: { ticks: { color: theme.text, font: { size: 10 } }, grid: { display: false } },
                },
                plugins: { legend: { display: false } },
            },
        });
    }

    // Line Chart
    const lineEl = document.getElementById('lineChart');
    if (lineEl && data.performance_history) {
        new Chart(lineEl, {
            type: 'line',
            data: {
                labels: data.performance_history.labels,
                datasets: [{
                    label: 'Performance',
                    data: data.performance_history.values,
                    borderColor: chartColors.primary,
                    backgroundColor: 'rgba(99, 102, 241, 0.1)',
                    fill: true,
                    tension: 0.4,
                    pointBackgroundColor: chartColors.primary,
                    pointRadius: 5,
                }],
            },
            options: {
                responsive: true,
                scales: {
                    y: { beginAtZero: true, max: 100, ticks: { color: theme.text }, grid: { color: theme.grid } },
                    x: { ticks: { color: theme.text }, grid: { display: false } },
                },
                plugins: { legend: { display: false } },
            },
        });
    }

    // Keyword Chart
    const kwEl = document.getElementById('keywordChart');
    if (kwEl && data.keywords) {
        new Chart(kwEl, {
            type: 'bar',
            data: {
                labels: data.keywords.labels,
                datasets: [{
                    label: 'Frequency',
                    data: data.keywords.values,
                    backgroundColor: chartColors.primary,
                    borderRadius: 6,
                }],
            },
            options: {
                responsive: true,
                scales: {
                    y: { beginAtZero: true, ticks: { color: theme.text }, grid: { color: theme.grid } },
                    x: { ticks: { color: theme.text }, grid: { display: false } },
                },
                plugins: { legend: { display: false } },
            },
        });
    }
}

/* --- Dashboard Charts (Legacy) --- */
function initDashboardCharts(scores, urls, grades) {
    if (typeof Chart === 'undefined') return;
    initDashboardAdvancedCharts({
        scoreTrend: { labels: urls.map(u => { try { return new URL(u).hostname; } catch { return u.substring(0, 20); }}).reverse(), values: [...scores].reverse() },
        gradeChart: { labels: (() => { const g = {}; grades.forEach(v => g[v] = (g[v]||0)+1); return Object.keys(g); })(), values: (() => { const g = {}; grades.forEach(v => g[v] = (g[v]||0)+1); return Object.values(g); })() },
    });
}

/* --- Advanced Dashboard Charts --- */
function initDashboardAdvancedCharts(data) {
    if (typeof Chart === 'undefined' || !data) return;
    const theme = getChartTheme();

    /* Score Trend */
    const scoreEl = document.getElementById('dashScoreTrend');
    if (scoreEl && data.scoreTrend) {
        new Chart(scoreEl, {
            type: 'line',
            data: {
                labels: data.scoreTrend.labels,
                datasets: [{
                    label: 'SEO Score',
                    data: data.scoreTrend.values,
                    borderColor: chartColors.primary,
                    backgroundColor: 'rgba(99, 102, 241, 0.1)',
                    fill: true, tension: 0.3,
                    pointRadius: 5, pointBackgroundColor: chartColors.primary,
                }],
            },
            options: {
                responsive: true,
                scales: {
                    y: { beginAtZero: true, max: 100, ticks: { color: theme.text }, grid: { color: theme.grid } },
                    x: { ticks: { color: theme.text, maxRotation: 45 }, grid: { display: false } },
                },
                plugins: { legend: { display: false } },
            },
        });
    }

    /* Grade Distribution */
    const gradeEl = document.getElementById('dashGradeChart');
    if (gradeEl && data.gradeChart) {
        new Chart(gradeEl, {
            type: 'doughnut',
            data: {
                labels: data.gradeChart.labels,
                datasets: [{ data: data.gradeChart.values, backgroundColor: [chartColors.success, chartColors.primary, chartColors.warning, chartColors.danger, chartColors.purple, '#64748b'], borderWidth: 0 }],
            },
            options: { responsive: true, cutout: '60%', plugins: { legend: { position: 'bottom', labels: { color: theme.text, padding: 10 } } } },
        });
    }

    /* Category Averages */
    const catEl = document.getElementById('dashCatChart');
    if (catEl && data.catChart) {
        new Chart(catEl, {
            type: 'radar',
            data: {
                labels: data.catChart.labels,
                datasets: [{
                    label: 'Avg Score %',
                    data: data.catChart.values,
                    backgroundColor: 'rgba(99, 102, 241, 0.2)',
                    borderColor: chartColors.primary,
                    borderWidth: 2,
                    pointBackgroundColor: chartColors.primary,
                }],
            },
            options: {
                responsive: true,
                scales: { r: { beginAtZero: true, max: 100, ticks: { display: false }, grid: { color: theme.grid }, angleLines: { color: theme.grid }, pointLabels: { color: theme.text, font: { size: 11 } } } },
                plugins: { legend: { display: false } },
            },
        });
    }

    /* Common Issues */
    const issuesEl = document.getElementById('dashIssuesChart');
    if (issuesEl && data.issuesChart) {
        new Chart(issuesEl, {
            type: 'bar',
            data: {
                labels: data.issuesChart.labels,
                datasets: [{ label: 'Reports Affected', data: data.issuesChart.values, backgroundColor: chartColors.danger, borderRadius: 4 }],
            },
            options: {
                responsive: true, indexAxis: 'y',
                scales: { x: { ticks: { color: theme.text }, grid: { color: theme.grid } }, y: { ticks: { color: theme.text, font: { size: 10 } }, grid: { display: false } } },
                plugins: { legend: { display: false } },
            },
        });
    }

    /* Top Keywords */
    const kwEl = document.getElementById('dashKwChart');
    if (kwEl && data.kwDist) {
        new Chart(kwEl, {
            type: 'bar',
            data: {
                labels: data.kwDist.labels,
                datasets: [{ label: 'Frequency', data: data.kwDist.values, backgroundColor: chartColors.primary, borderRadius: 4 }],
            },
            options: {
                responsive: true,
                scales: { y: { beginAtZero: true, ticks: { color: theme.text }, grid: { color: theme.grid } }, x: { ticks: { color: theme.text, maxRotation: 45 }, grid: { display: false } } },
                plugins: { legend: { display: false } },
            },
        });
    }

    /* Daily Reports */
    const dailyEl = document.getElementById('dashDailyChart');
    if (dailyEl && data.dailyChart) {
        new Chart(dailyEl, {
            type: 'bar',
            data: {
                labels: data.dailyChart.labels,
                datasets: [{ label: 'Reports', data: data.dailyChart.values, backgroundColor: chartColors.secondary, borderRadius: 3 }],
            },
            options: {
                responsive: true,
                scales: { y: { beginAtZero: true, ticks: { color: theme.text, stepSize: 1 }, grid: { color: theme.grid } }, x: { ticks: { color: theme.text, maxRotation: 45, font: { size: 9 } }, grid: { display: false } } },
                plugins: { legend: { display: false } },
            },
        });
    }

    /* Performance Trend */
    const perfEl = document.getElementById('dashPerfTrend');
    if (perfEl && data.perfTrend) {
        new Chart(perfEl, {
            type: 'line',
            data: {
                labels: data.perfTrend.labels,
                datasets: [{
                    label: 'Speed Score',
                    data: data.perfTrend.values,
                    borderColor: chartColors.warning,
                    backgroundColor: 'rgba(245, 158, 11, 0.1)',
                    fill: true, tension: 0.3,
                    pointRadius: 4, pointBackgroundColor: chartColors.warning,
                }],
            },
            options: {
                responsive: true,
                scales: {
                    y: { beginAtZero: true, max: 100, ticks: { color: theme.text }, grid: { color: theme.grid } },
                    x: { ticks: { color: theme.text }, grid: { display: false } },
                },
                plugins: { legend: { display: false } },
            },
        });
    }
}

/* --- Dashboard Filters --- */
function getDashFilters() {
    return {
        date_range: document.getElementById('dashDateRange')?.value || '',
        domain: document.getElementById('dashSearch')?.value || '',
        grade: document.getElementById('dashGrade')?.value || '',
        min_score: document.getElementById('dashMinScore')?.value || null,
        max_score: document.getElementById('dashMaxScore')?.value || null,
        sort_by: document.getElementById('dashSortBy')?.value || 'newest',
    };
}

function applyDashFilters(page) {
    page = page || 1;
    const perPage = parseInt(document.getElementById('dashPerPage')?.value || '10');
    const search = document.getElementById('dashSearch')?.value || '';
    const filters = getDashFilters();

    fetch('/api/dashboard/data', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filters, search, page, per_page: perPage }),
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            updateDashTable(data.reports);
            initDashboardPagination(data.pagination);
            updateDashShowingText(data.pagination);
        }
    })
    .catch(err => showToast('Error', 'Failed to load data', 'error'));
}

function clearDashFilters() {
    ['dashSearch', 'dashDateRange', 'dashGrade', 'dashMinScore', 'dashMaxScore'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = '';
    });
    document.getElementById('dashSortBy').value = 'newest';
    document.getElementById('dashPerPage').value = '10';
    applyDashFilters(1);
}

function updateDashTable(reports) {
    const tbody = document.getElementById('dashTableBody');
    if (!tbody) return;
    if (!reports.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center py-4 text-muted">No reports found matching your filters.</td></tr>';
        return;
    }
    tbody.innerHTML = reports.map(r => {
        const gradeClass = 'grade-' + (r.grade || 'f').toLowerCase().replace('+', 'plus');
        return '<tr data-id="' + r.id + '">' +
            '<td>#' + r.id + '</td>' +
            '<td class="text-truncate" style="max-width:300px;"><a href="/report/' + r.id + '" class="text-decoration-none">' + escapeHtml(r.url) + '</a></td>' +
            '<td><div class="score-mini"><div class="score-mini-bar" style="width:' + r.score + '%"></div><span>' + r.score + '</span></div></td>' +
            '<td><span class="badge grade-badge ' + gradeClass + '">' + (r.grade || '') + '</span></td>' +
            '<td><small class="text-muted">' + r.analyzed_at + '</small></td>' +
            '<td><div class="d-flex gap-1">' +
            '<a href="/report/' + r.id + '" class="btn btn-glass btn-sm py-0 px-1" title="View"><i class="bi bi-eye"></i></a>' +
            '<button class="btn btn-glass btn-sm py-0 px-1" onclick="deleteDashReport(' + r.id + ')" title="Delete"><i class="bi bi-trash"></i></button>' +
            '</div></td></tr>';
    }).join('');
}

function updateDashShowingText(p) {
    const el = document.getElementById('dashShowingText');
    if (el) el.textContent = 'Showing ' + p.showing_from + '-' + p.showing_to + ' of ' + p.total + ' reports';
    const info = document.getElementById('dashPaginationInfo');
    if (info) info.textContent = p.total + ' total reports';
}

/* --- Dashboard Pagination --- */
function initDashboardPagination(p) {
    const ul = document.getElementById('dashPagination');
    if (!ul || !p) return;
    let html = '';
    html += '<li class="page-item ' + (p.page <= 1 ? 'disabled' : '') + '"><a class="page-link" href="#" onclick="event.preventDefault();applyDashFilters(' + (p.page - 1) + ')">&laquo;</a></li>';

    const start = Math.max(1, p.page - 2);
    const end = Math.min(p.total_pages, p.page + 2);
    for (let i = start; i <= end; i++) {
        html += '<li class="page-item ' + (i === p.page ? 'active' : '') + '"><a class="page-link" href="#" onclick="event.preventDefault();applyDashFilters(' + i + ')">' + i + '</a></li>';
    }

    html += '<li class="page-item ' + (p.page >= p.total_pages ? 'disabled' : '') + '"><a class="page-link" href="#" onclick="event.preventDefault();applyDashFilters(' + (p.page + 1) + ')">&raquo;</a></li>';
    ul.innerHTML = html;
}

function initDashFilterListeners() {
    ['dashSearch', 'dashDateRange', 'dashGrade', 'dashSortBy', 'dashPerPage'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.addEventListener('change', () => applyDashFilters(1));
    });
}

function deleteDashReport(id) {
    if (!confirm('Delete this report?')) return;
    fetch('/api/dashboard/delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ report_id: id }),
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            showToast('Deleted', 'Report deleted', 'success');
            applyDashFilters(1);
        } else {
            showToast('Error', data.error || 'Delete failed', 'error');
        }
    })
    .catch(() => showToast('Error', 'Delete failed', 'error'));
}

function refreshDashboard() {
    location.reload();
}

/* --- Export Functions --- */
function getReportId(id) {
    return id || (typeof reportId !== 'undefined' ? reportId : '');
}

function downloadPDF(id) {
    const rid = getReportId(id);
    if (!rid) {
        showToast('Error', 'Invalid Report ID', 'error');
        return;
    }
    window.location.href = `/api/export/${rid}/pdf`;
}

function exportExcel(id) {
    const rid = getReportId(id);
    if (!rid) {
        showToast('Error', 'Invalid Report ID', 'error');
        return;
    }
    window.location.href = `/api/export/${rid}/excel`;
}

function exportCSV(id) {
    const rid = getReportId(id);
    if (!rid) {
        showToast('Error', 'Invalid Report ID', 'error');
        return;
    }
    window.location.href = `/api/export/${rid}/csv`;
}

function exportJSON(id) {
    const rid = getReportId(id);
    if (!rid) {
        showToast('Error', 'Invalid Report ID', 'error');
        return;
    }
    window.location.href = `/api/export/${rid}/json`;
}

function printReport() {
    var container = document.getElementById('printReportContainer');
    var original = document.querySelector('.report-section');
    if (!container || !original) return;

    // 1. Convert all chart canvases to <img> (capture rendered state)
    var canvasMap = [];
    original.querySelectorAll('canvas').forEach(function (canvas, i) {
        canvas.dataset.printIdx = i;
        try {
            var dataUrl = canvas.toDataURL('image/png');
            var img = document.createElement('img');
            img.src = dataUrl;
            img.className = 'print-chart-img';
            img.alt = canvas.getAttribute('aria-label') || 'Chart';
            canvasMap[i] = img;
        } catch (e) {
            canvasMap[i] = null;
        }
    });

    // 2. Clone the report section
    var clone = original.cloneNode(true);

    // 3. Replace canvases with images in clone
    clone.querySelectorAll('canvas').forEach(function (canvas) {
        var idx = parseInt(canvas.dataset.printIdx, 10);
        if (!isNaN(idx) && canvasMap[idx]) {
            canvas.parentNode.replaceChild(canvasMap[idx].cloneNode(true), canvas);
        }
    });

    // 4. Strip animation attributes
    clone.querySelectorAll('[data-aos]').forEach(function (el) {
        el.removeAttribute('data-aos');
        el.removeAttribute('data-aos-delay');
        el.removeAttribute('data-aos-duration');
        el.removeAttribute('data-aos-easing');
    });

    // 5. Remove export buttons from clone
    clone.querySelectorAll('.export-actions').forEach(function (el) { el.remove(); });

    // 6. Remove recent scans section from clone
    var recentSection = clone.querySelector('.recent-scan-card');
    if (recentSection) {
        var parent = recentSection.closest('.row.g-4');
        if (parent) parent.remove();
    }

    // 7. Remove the container class that may interfere with print layout
    clone.querySelectorAll('.container').forEach(function (el) {
        el.style.maxWidth = '100%';
        el.style.padding = '0';
    });

    // 8. Build the print header with report metadata
    var gradeEl = original.querySelector('.grade-display');
    var gradeText = gradeEl ? gradeEl.textContent.replace('Grade:', '').trim() : 'N/A';
    var titleEl = original.querySelector('.report-title-text');
    var titleText = titleEl ? titleEl.textContent.trim() : '';
    var now = new Date();
    var dateStr = now.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
    var timeStr = now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });

    container.innerHTML =
        '<div class="print-report-header">' +
            '<div class="print-brand">SEO Analyzer Pro</div>' +
            '<div class="print-brand-sub">Professional SEO Audit Report</div>' +
            '<div class="print-meta-table">' +
                '<div class="print-meta-row"><span class="print-meta-label">Website</span><span class="print-meta-value">' + (reportUrl || '') + '</span></div>' +
                '<div class="print-meta-row"><span class="print-meta-label">Page Title</span><span class="print-meta-value">' + titleText + '</span></div>' +
                '<div class="print-meta-row"><span class="print-meta-label">Date</span><span class="print-meta-value">' + dateStr + ' at ' + timeStr + '</span></div>' +
            '</div>' +
            '<div class="print-score-bar">' +
                '<span class="print-score-item">Overall Score: <strong>' + (reportScore || 'N/A') + ' / 100</strong></span>' +
                '<span class="print-score-divider"></span>' +
                '<span class="print-score-item">Grade: <strong class="print-grade">' + gradeText + '</strong></span>' +
            '</div>' +
        '</div>' +
        '<div class="print-report-body"></div>' +
        '<div class="print-report-footer">Generated by SEO Analyzer Pro &mdash; ' + dateStr + '</div>';

    // 9. Insert cloned report content into the body wrapper
    container.querySelector('.print-report-body').appendChild(clone);

    // 10. Hide original page, show print container
    document.body.classList.add('printing');

    // 11. Trigger browser print
    window.print();

    // 12. Restore everything after print dialog closes
    var cleanup = function () {
        document.body.classList.remove('printing');
        container.innerHTML = '';
    };

    window.addEventListener('afterprint', cleanup, { once: true });
    setTimeout(cleanup, 5000);
}

function shareReport() {
    const url = window.location.href;
    if (navigator.share) {
        navigator.share({
            title: 'SEO Analysis Report',
            text: `Check out this SEO report (Score: ${typeof reportScore !== 'undefined' ? reportScore : 'N/A'}/100)`,
            url: url,
        }).catch(() => {});
    } else {
        navigator.clipboard.writeText(url).then(() => {
            showToast('Link Copied!', 'Report URL copied to clipboard', 'success');
        });
    }
}

function copyReport() {
    const url = typeof reportUrl !== 'undefined' ? reportUrl : window.location.href;
    const score = typeof reportScore !== 'undefined' ? reportScore : '';
    const text = `SEO Report\nURL: ${url}\nScore: ${score}/100\nGenerated by SEO Analyzer Pro`;

    navigator.clipboard.writeText(text).then(() => {
        showToast('Copied!', 'Report summary copied to clipboard', 'success');
    }).catch(() => {
        showToast('Error', 'Failed to copy to clipboard', 'error');
    });
}

/* --- Smooth Scroll for Anchor Links --- */
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', (e) => {
        const target = document.querySelector(anchor.getAttribute('href'));
        if (target) {
            e.preventDefault();
            target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    });
});

/* --- Input URL Auto-prefix --- */
document.querySelectorAll('.search-input').forEach(input => {
    input.addEventListener('blur', () => {
        let val = input.value.trim();
        if (val && !val.startsWith('http://') && !val.startsWith('https://')) {
            input.value = 'https://' + val;
        }
    });
});

/* ===========================
   AI Panel Functions
   =========================== */

function initAIPanel() {
    document.querySelectorAll('.ai-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('.ai-tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.ai-tab-content').forEach(c => c.classList.remove('active'));
            tab.classList.add('active');
            const target = document.getElementById(tab.dataset.tab);
            if (target) target.classList.add('active');
        });
    });
}

function aiPost(endpoint, body) {
    return fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
    }).then(r => r.json());
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/* --- AI Chat --- */
function sendAIChat() {
    const input = document.getElementById('aiChatInput');
    const msg = input.value.trim();
    if (!msg) return;
    input.value = '';
    appendChatMessage(msg, 'user');
    appendChatMessage('Thinking...', 'ai thinking');
    aiPost('/api/ai/chat', { report_id: reportId, question: msg })
        .then(data => {
            removeThinking();
            if (data.success) {
                appendChatMessage(data.answer, 'ai');
            } else {
                appendChatMessage('Sorry, I could not process that question.', 'ai');
            }
        })
        .catch(() => {
            removeThinking();
            appendChatMessage('Error connecting to AI service.', 'ai');
        });
}

function askAI(question) {
    document.getElementById('aiChatInput').value = question;
    sendAIChat();
}

function appendChatMessage(text, type) {
    const container = document.getElementById('aiChatMessages');
    const isUser = type === 'user';
    const isThinking = type === 'thinking';
    const msg = document.createElement('div');
    msg.className = 'ai-chat-msg ' + (isUser ? 'user-msg' : 'ai-msg');
    if (isThinking) msg.classList.add('thinking');
    const avatar = isUser ? '<i class="bi bi-person"></i>' : '<i class="bi bi-robot"></i>';
    const body = isThinking
        ? '<div class="ai-typing"><span></span><span></span><span></span></div>'
        : '<div class="ai-msg-body" style="white-space:pre-wrap">' + escapeHtml(text) + '</div>';
    msg.innerHTML = '<div class="ai-msg-avatar">' + avatar + '</div>' + body;
    container.appendChild(msg);
    container.scrollTop = container.scrollHeight;
}

function removeThinking() {
    const el = document.querySelector('.ai-chat-msg.thinking');
    if (el) el.remove();
}

/* --- Title Generator --- */
function generateTitles() {
    const loading = document.getElementById('titleLoading');
    const results = document.getElementById('titleResults');
    loading.style.display = 'block';
    results.innerHTML = '';
    aiPost('/api/ai/title', { report_id: reportId })
        .then(data => {
            loading.style.display = 'none';
            if (data.success && data.suggestions) {
                results.innerHTML = data.suggestions.map((s, i) => `
                    <div class="ai-gen-card">
                        <div class="ai-gen-header">
                            <span class="ai-gen-num">Option ${i + 1}</span>
                            <span class="ai-gen-score">SEO Score: ${s.score}</span>
                        </div>
                        <div class="ai-gen-title">${escapeHtml(s.title)}</div>
                        <div class="ai-gen-meta">
                            <span><i class="bi bi-fonts me-1"></i>${s.length} characters</span>
                            <span><i class="bi bi-rulers me-1"></i>${s.pixel_width}px</span>
                        </div>
                        <div class="ai-gen-reason"><i class="bi bi-info-circle me-1"></i>${escapeHtml(s.reason)}</div>
                        <div class="ai-gen-actions">
                            <button class="btn btn-sm btn-glass" onclick="copyText('${escapeHtml(s.title).replace(/'/g, "\\'")}')"><i class="bi bi-clipboard me-1"></i>Copy</button>
                        </div>
                    </div>
                `).join('');
            }
        })
        .catch(() => { loading.style.display = 'none'; results.innerHTML = '<p class="text-danger">Error generating titles.</p>'; });
}

/* --- Meta Description Generator --- */
function generateMetas() {
    const loading = document.getElementById('metaLoading');
    const results = document.getElementById('metaResults');
    loading.style.display = 'block';
    results.innerHTML = '';
    aiPost('/api/ai/meta', { report_id: reportId })
        .then(data => {
            loading.style.display = 'none';
            if (data.success && data.suggestions) {
                results.innerHTML = data.suggestions.map((s, i) => `
                    <div class="ai-gen-card">
                        <div class="ai-gen-header">
                            <span class="ai-gen-num">${escapeHtml(s.style)} Style</span>
                            <span class="ai-gen-score">SEO Score: ${s.score}</span>
                        </div>
                        <div class="ai-gen-title">${escapeHtml(s.description)}</div>
                        <div class="ai-gen-meta">
                            <span><i class="bi bi-fonts me-1"></i>${s.length} characters</span>
                            <span><i class="bi bi-rulers me-1"></i>${s.pixel_width}px</span>
                        </div>
                        <div class="ai-gen-reason"><i class="bi bi-info-circle me-1"></i>${escapeHtml(s.reason)}</div>
                        <div class="ai-gen-actions">
                            <button class="btn btn-sm btn-glass" onclick="copyText('${escapeHtml(s.description).replace(/'/g, "\\'")}')"><i class="bi bi-clipboard me-1"></i>Copy</button>
                        </div>
                    </div>
                `).join('');
            }
        })
        .catch(() => { loading.style.display = 'none'; results.innerHTML = '<p class="text-danger">Error generating descriptions.</p>'; });
}

/* --- Content Suggestions --- */
function generateContent() {
    const loading = document.getElementById('contentLoading');
    const results = document.getElementById('contentResults');
    loading.style.display = 'block';
    results.innerHTML = '';
    aiPost('/api/ai/content', { report_id: reportId })
        .then(data => {
            loading.style.display = 'none';
            if (data.success && data.suggestions) {
                const s = data.suggestions;
                let html = '';
                const sections = [
                    { key: 'content_quality', title: 'Content Quality', icon: 'bi-file-text' },
                    { key: 'suggested_h2', title: 'Suggested H2 Headings', icon: 'bi-type-h2' },
                    { key: 'suggested_h3', title: 'Suggested H3 Headings', icon: 'bi-type-h3' },
                    { key: 'suggested_faqs', title: 'Suggested FAQs', icon: 'bi-question-circle' },
                    { key: 'internal_links', title: 'Internal Link Ideas', icon: 'bi-link-45deg' },
                    { key: 'external_links', title: 'External Link Ideas', icon: 'bi-box-arrow-up-right' },
                    { key: 'call_to_action', title: 'Call to Action Ideas', icon: 'bi-megaphone' },
                    { key: 'content_expansion', title: 'Content Expansion', icon: 'bi-arrows-expand' },
                    { key: 'image_suggestions', title: 'Image Suggestions', icon: 'bi-image' },
                ];
                sections.forEach(sec => {
                    const items = s[sec.key] || [];
                    if (items.length > 0) {
                        html += `<div class="ai-content-section">
                            <h6><i class="bi ${sec.icon} me-2"></i>${sec.title}</h6>
                            <ul>${items.map(item => '<li>' + escapeHtml(item) + '</li>').join('')}</ul>
                        </div>`;
                    }
                });
                results.innerHTML = html || '<p class="text-muted">No content suggestions available.</p>';
            }
        })
        .catch(() => { loading.style.display = 'none'; results.innerHTML = '<p class="text-danger">Error generating content suggestions.</p>'; });
}

/* --- Keyword Recommendations --- */
function generateKeywords() {
    const loading = document.getElementById('keywordsLoading');
    const results = document.getElementById('keywordsResults');
    loading.style.display = 'block';
    results.innerHTML = '';
    aiPost('/api/ai/keywords', { report_id: reportId })
        .then(data => {
            loading.style.display = 'none';
            if (data.success && data.recommendations) {
                const kw = data.recommendations;
                const groups = [
                    { key: 'primary', title: 'Primary Keywords', color: 'danger', icon: 'bi-star-fill' },
                    { key: 'secondary', title: 'Secondary Keywords', color: 'warning', icon: 'bi-star' },
                    { key: 'long_tail', title: 'Long-Tail Keywords', color: 'info', icon: 'bi-text-paragraph' },
                    { key: 'lsi', title: 'LSI / Related Terms', color: 'success', icon: 'bi-diagram-3' },
                    { key: 'opportunities', title: 'Keyword Opportunities', color: 'primary', icon: 'bi-lightbulb' },
                ];
                let html = '';
                groups.forEach(g => {
                    const items = kw[g.key] || [];
                    if (items.length > 0) {
                        html += `<div class="ai-kw-group">
                            <h6><i class="bi ${g.icon} me-2 text-${g.color}"></i>${g.title}</h6>
                            <div class="ai-kw-table">
                                <div class="ai-kw-row ai-kw-header">
                                    <span>Keyword</span><span>Intent</span><span>Competition</span><span>Importance</span>
                                </div>
                                ${items.map(k => `
                                    <div class="ai-kw-row">
                                        <span class="ai-kw-word">${escapeHtml(k.keyword)}</span>
                                        <span class="badge bg-glass">${k.intent}</span>
                                        <span class="badge bg-glass">${k.competition}</span>
                                        <span class="badge bg-glass">${k.importance}</span>
                                    </div>
                                `).join('')}
                            </div>
                        </div>`;
                    }
                });
                results.innerHTML = html || '<p class="text-muted">No keyword data available.</p>';
            }
        })
        .catch(() => { loading.style.display = 'none'; results.innerHTML = '<p class="text-danger">Error generating keywords.</p>'; });
}

/* --- Enhanced Recommendations --- */
function generateRecs() {
    const loading = document.getElementById('recsLoading');
    const results = document.getElementById('recsResults');
    loading.style.display = 'block';
    results.innerHTML = '';
    aiPost('/api/ai/recommendations', { report_id: reportId })
        .then(data => {
            loading.style.display = 'none';
            if (data.success && data.recommendations) {
                results.innerHTML = data.recommendations.map(r => {
                    const pClass = r.priority === 'HIGH' ? 'priority-high' : r.priority === 'MEDIUM' ? 'priority-medium' : 'priority-low';
                    const pIcon = r.priority === 'HIGH' ? 'exclamation-triangle-fill' : r.priority === 'MEDIUM' ? 'exclamation-circle-fill' : 'info-circle-fill';
                    return `
                        <div class="ai-rec-card ${pClass}">
                            <div class="ai-rec-header">
                                <span class="ai-rec-priority"><i class="bi bi-${pIcon} me-1"></i>${r.priority}</span>
                                <span class="ai-rec-gain">${r.estimated_gain} pts</span>
                            </div>
                            <div class="ai-rec-title">${escapeHtml(r.title)}</div>
                            <div class="ai-rec-reason">${escapeHtml(r.reason)}</div>
                            <div class="ai-rec-meta">
                                <span class="badge bg-glass"><i class="bi bi-speedometer me-1"></i>Impact: ${r.impact}</span>
                                <span class="badge bg-glass"><i class="bi bi-tools me-1"></i>Difficulty: ${r.difficulty}</span>
                            </div>
                        </div>
                    `;
                }).join('');
            }
        })
        .catch(() => { loading.style.display = 'none'; results.innerHTML = '<p class="text-danger">Error generating recommendations.</p>'; });
}

/* --- Copy Helper --- */
function copyText(text) {
    navigator.clipboard.writeText(text).then(() => {
        showToast('Copied!', 'Text copied to clipboard', 'success');
    }).catch(() => {
        showToast('Error', 'Failed to copy', 'error');
    });
}
