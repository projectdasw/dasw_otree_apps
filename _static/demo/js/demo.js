document.addEventListener('DOMContentLoaded', function () {
    let activeCategory = 'all';
    const searchInput = document.getElementById('search-input');
    const categoryFilter = document.getElementById('category-filter');
    const activeFilterSummary = document.getElementById('active-filter-summary');
    const resultsCount = document.getElementById('results-count');
    const resetButton = document.getElementById('reset-filter');
    const emptyResetButton = document.getElementById('empty-reset-filter');
    const experimentGrid = document.querySelector('.experiment-grid');
    const noResults = document.querySelector('.no-results');

    const statTotal = document.getElementById('stat-total');
    const statReady = document.getElementById('stat-ready');
    const statProgress = document.getElementById('stat-progress');

    if (!searchInput || !categoryFilter || !resultsCount || !experimentGrid) {
        return;
    }

    const cards = Array.from(experimentGrid.querySelectorAll(':scope > .col'));

    if (noResults) {
        noResults.hidden = true;
    }

    const STATUS_LABELS = {
        '': '',
        'development-process': 'In-Process (Development)',
        'integration-process': 'In-Process (Integration)',
        'patch-process': 'In-Process (Patch)',
        'development-complete': 'Completed (Development)',
        'integration-complete': 'Completed (Integration)',
        'patch-complete': 'Completed (Patch)',
    };

    let statusMap = {};
    let categoryList = [];
    let categoryMap = {};

    function getCategoryBadges() {
        return document.querySelectorAll('.category-filter-badge');
    }

    function getCardAppName(card) {
        const codeEl = card.querySelector('.meta-code');
        return codeEl ? codeEl.textContent.trim() : '';
    }

    function getCardCategory(card) {
        const el = card.querySelector('[data-category]');
        return (el ? el.dataset.category : '').trim();
    }

    function getCardStatus(card) {
        const el = card.querySelector('[data-status]');
        return el ? el.dataset.status.trim() : '';
    }

    function getStatusPillClass(status) {
        if (status.endsWith('-complete')) return 'status-complete';
        if (status === 'integration-process') return 'status-integration-process';
        return 'status-process';
    }

    function escapeHtml(str) {
        return String(str || '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }

    function bindCategoryBadgeEvents() {
        getCategoryBadges().forEach(function (badge) {
            badge.addEventListener('click', function () {
                activeCategory = badge.dataset.categoryFilter;
                getCategoryBadges().forEach(function (item) {
                    const isActive = item === badge;
                    item.classList.toggle('active', isActive);
                    item.setAttribute('aria-pressed', String(isActive));
                });

                filterExperiments();
                updateActiveFilters();
            });
        });
    }

    function renderCategoryFilterBar(categories) {
        const firstBadge = document.querySelector('.category-filter-badge');
        const container = firstBadge ? firstBadge.parentElement : null;
        if (!container || !Array.isArray(categories) || categories.length === 0) return;

        const validSlugs = new Set(categories.map(function (c) { return c.slug; }));
        if (activeCategory !== 'all' && !validSlugs.has(activeCategory)) {
            activeCategory = 'all';
        }

        const allBtn =
            '<button type="button" class="category-filter-badge' + (activeCategory === 'all' ? ' active' : '') + '"' +
            ' data-category-filter="all" aria-pressed="' + String(activeCategory === 'all') + '">' +
                '<span class="category-label">All</span>' +
                '<span class="category-count-pill" data-category-count="all">0</span>' +
            '</button>';

        const catBtns = categories.map(function (cat) {
            const isActive = activeCategory === cat.slug;
            return (
                '<button type="button" class="category-filter-badge' + (isActive ? ' active' : '') + '"' +
                ' data-category-filter="' + escapeHtml(cat.slug) + '" aria-pressed="' + String(isActive) + '">' +
                    '<span class="category-label">' + escapeHtml(cat.label) + '</span>' +
                    '<span class="category-count-pill" data-category-count="' + escapeHtml(cat.slug) + '">0</span>' +
                '</button>'
            );
        }).join('');

        container.innerHTML = allBtn + catBtns;
        bindCategoryBadgeEvents();
    }

    function renderCardCategory(card, categorySlug) {
        const article = card.querySelector('.experiment-card');
        if (article) {
            article.setAttribute('data-card-category', categorySlug || '');
        }
        const pill = card.querySelector('.cat-pill');
        if (!pill) return;

        pill.setAttribute('data-category', categorySlug || '');
        const info = categoryMap[categorySlug];
        if (!categorySlug || !info) {
            pill.innerHTML =
                '<i class="fa-solid fa-folder"></i>' +
                '<span>' + escapeHtml(categorySlug || 'Uncategorized') + '</span>';
            return;
        }
        const iconClass = info.icon || 'fa-solid fa-folder';
        pill.innerHTML =
            '<i class="' + escapeHtml(iconClass) + '"></i>' +
            '<span>' + escapeHtml(info.label) + '</span>';
    }

    function renderCardStatus(card, status) {
        const header = card.querySelector('.experiment-card-header');
        if (!header) return;
        const oldPill = header.querySelector('.status-pill');
        if (oldPill) oldPill.remove();

        if (!status || !STATUS_LABELS[status]) return;

        const pill = document.createElement('span');
        pill.className = 'status-pill ' + getStatusPillClass(status);
        pill.setAttribute('data-status', status);
        pill.innerHTML =
            '<span class="status-dot"></span>' +
            '<span>' + escapeHtml(STATUS_LABELS[status]) + '</span>';
        header.appendChild(pill);
    }

    function renderPatchModal(appName, patches) {
        const modal = document.getElementById('patchModal-' + appName);
        if (!modal) return;
        const body = modal.querySelector('.modal-body');
        if (!body) return;

        if (!patches || patches.length === 0) {
            body.innerHTML =
                '<div class="text-center py-4">' +
                '<i class="fa-regular fa-clipboard text-muted mb-3 fs-1"></i>' +
                '<h6 class="fw-bold">No Update History</h6>' +
                '<p class="text-muted m-0" style="font-size: 0.9rem;">No patch notes have been recorded for this application yet.</p>' +
                '</div>';
            return;
        }

        const itemsHtml = patches.map(function (patch) {
            const st = patch.status || '';
            const pillHtml = st && STATUS_LABELS[st]
                ? '<span class="status-pill ' + getStatusPillClass(st) + '"><span class="status-dot"></span>' + escapeHtml(STATUS_LABELS[st]) + '</span>'
                : '';

            return (
                '<li class="patch-timeline-item">' +
                    '<div class="patch-timeline-card">' +
                        '<div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-1">' +
                            '<span class="patch-timeline-date">' + escapeHtml(patch.patch_date) + '</span>' +
                            '<div class="d-flex align-items-center">' + pillHtml + '</div>' +
                        '</div>' +
                        '<div class="patch-timeline-title">' + escapeHtml(patch.title) + '</div>' +
                        (patch.notes ? '<p class="patch-timeline-text">' + escapeHtml(patch.notes) + '</p>' : '') +
                    '</div>' +
                '</li>'
            );
        }).join('');

        body.innerHTML = '<ul class="patch-timeline">' + itemsHtml + '</ul>';
    }

    function applyStatusData(data, categories) {
        statusMap = data || {};
        if (Array.isArray(categories) && categories.length > 0) {
            categoryList = categories;
            categoryMap = {};
            categories.forEach(function (c) {
                categoryMap[c.slug] = c;
            });
            renderCategoryFilterBar(categoryList);
        }

        cards.forEach(function (card) {
            const appName = getCardAppName(card);
            if (!appName || !Object.prototype.hasOwnProperty.call(statusMap, appName)) {
                return;
            }
            const entry = statusMap[appName];
            if (Object.prototype.hasOwnProperty.call(entry, 'category')) {
                renderCardCategory(card, entry.category || '');
            }
            renderCardStatus(card, entry.status || '');
            renderPatchModal(appName, entry.patches || []);
        });

        updateStatsAndCounts();
        filterExperiments();
        updateActiveFilters();
    }

    function loadStatusesFromServer() {
        fetch('/api/app-status', { cache: 'no-store' })
            .then(function (res) {
                if (!res.ok) return null;
                return res.json();
            })
            .then(function (payload) {
                if (payload && payload.ok && payload.data) {
                    applyStatusData(payload.data, payload.categories);
                }
            })
            .catch(function () {
                // Keep server-rendered fallback gracefully if endpoint unavailable
            });
    }

    function updateStatsAndCounts() {
        const counts = { all: cards.length };
        let readyCount = 0;
        let progressCount = 0;

        cards.forEach(function (card) {
            const category = getCardCategory(card);
            const status = getCardStatus(card);

            if (category) {
                counts[category] = (counts[category] || 0) + 1;
            }

            if (status.endsWith('-complete')) {
                readyCount++;
            } else if (status.endsWith('-process')) {
                progressCount++;
            }
        });

        document.querySelectorAll('[data-category-count]').forEach(function (badge) {
            const category = badge.dataset.categoryCount;
            badge.textContent = counts[category] || 0;
        });

        if (statTotal) statTotal.textContent = cards.length;
        if (statReady) statReady.textContent = readyCount;
        if (statProgress) statProgress.textContent = progressCount;
    }

    function filterExperiments() {
        const keyword = searchInput.value.trim().toLowerCase();
        const selectedStatus = categoryFilter.value;
        let visibleCount = 0;

        cards.forEach(function (card) {
            const searchableText = card.textContent.toLowerCase();
            const category = getCardCategory(card);
            const status = getCardStatus(card);

            const matchesKeyword = !keyword || searchableText.includes(keyword);
            const matchesStatus = selectedStatus === 'all' || status === selectedStatus;
            const matchesAppCategory = activeCategory === 'all' || category === activeCategory;
            const isVisible = matchesKeyword && matchesStatus && matchesAppCategory;

            card.hidden = !isVisible;
            if (isVisible) {
                visibleCount++;
            }
        });

        if (noResults) {
            noResults.hidden = visibleCount > 0;
        }

        if (visibleCount === cards.length) {
            resultsCount.textContent = 'Showing all ' + cards.length + ' experiments';
        } else {
            resultsCount.textContent = 'Showing ' + visibleCount + ' of ' + cards.length + ' experiments';
        }
    }

    function updateActiveFilters() {
        const selectedStatus = categoryFilter.value;
        const selectedCategory = activeCategory;
        const keyword = searchInput.value.trim();
        const hasStatusFilter = selectedStatus !== 'all';
        const hasCategoryFilter = selectedCategory !== 'all';
        const hasKeyword = keyword !== '';
        const hasActiveFilter = hasStatusFilter || hasCategoryFilter || hasKeyword;

        if (resetButton) {
            resetButton.hidden = !hasActiveFilter;
        }

        if (!activeFilterSummary) {
            return;
        }

        activeFilterSummary.hidden = !hasActiveFilter;
        activeFilterSummary.replaceChildren();

        if (!hasActiveFilter) {
            return;
        }

        function addFilterLabel(label) {
            const badge = document.createElement('span');
            badge.className = 'badge rounded-pill text-bg-light border text-dark fw-normal';
            badge.textContent = label;
            activeFilterSummary.appendChild(badge);
        }

        if (hasCategoryFilter) {
            const badge = document.querySelector(`[data-category-filter="${selectedCategory}"]`);
            const labelEl = badge ? badge.querySelector('.category-label') : null;
            addFilterLabel('Category: ' + (labelEl ? labelEl.textContent.trim() : selectedCategory));
        }

        if (hasStatusFilter && categoryFilter.selectedOptions[0]) {
            addFilterLabel('Status: ' + categoryFilter.selectedOptions[0].textContent.trim());
        }

        if (hasKeyword) {
            addFilterLabel('Search: "' + keyword + '"');
        }
    }

    function resetAllFilters() {
        searchInput.value = '';
        categoryFilter.value = 'all';
        activeCategory = 'all';

        getCategoryBadges().forEach(function (badge) {
            const isActive = badge.dataset.categoryFilter === 'all';
            badge.classList.toggle('active', isActive);
            badge.setAttribute('aria-pressed', String(isActive));
        });

        filterExperiments();
        updateActiveFilters();
        searchInput.focus();
    }

    bindCategoryBadgeEvents();

    searchInput.addEventListener('input', function () {
        filterExperiments();
        updateActiveFilters();
    });

    categoryFilter.addEventListener('change', function () {
        filterExperiments();
        updateActiveFilters();
    });

    if (resetButton) {
        resetButton.addEventListener('click', resetAllFilters);
    }

    if (emptyResetButton) {
        emptyResetButton.addEventListener('click', resetAllFilters);
    }

    document.addEventListener('keydown', function (e) {
        const tag = (e.target.tagName || '').toLowerCase();
        const isTyping = tag === 'input' || tag === 'textarea' || tag === 'select';

        if (e.key === '/' && !isTyping) {
            e.preventDefault();
            searchInput.focus();
        } else if (e.key === 'Escape' && document.activeElement === searchInput && searchInput.value) {
            searchInput.value = '';
            filterExperiments();
            updateActiveFilters();
        }
    });

    updateStatsAndCounts();
    filterExperiments();
    updateActiveFilters();
    loadStatusesFromServer();
});
