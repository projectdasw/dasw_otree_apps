document.addEventListener('DOMContentLoaded', function () {
    let activeCategory = 'all';
    const searchInput = document.getElementById('search-input');
    const categoryFilter = document.getElementById('category-filter');
    const categoryBadges = document.querySelectorAll('.category-filter-badge');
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

    function getCardCategory(card) {
        const el = card.querySelector('[data-category]');
        return (el ? el.dataset.category : 'research-experiment').trim();
    }

    function getCardStatus(card) {
        const el = card.querySelector('[data-status]');
        return el ? el.dataset.status.trim() : '';
    }

    function updateStatsAndCounts() {
        const counts = { all: cards.length };
        let readyCount = 0;
        let progressCount = 0;

        cards.forEach(function (card) {
            const category = getCardCategory(card);
            const status = getCardStatus(card);

            counts[category] = (counts[category] || 0) + 1;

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

        categoryBadges.forEach(function (badge) {
            const isActive = badge.dataset.categoryFilter === 'all';
            badge.classList.toggle('active', isActive);
            badge.setAttribute('aria-pressed', String(isActive));
        });

        filterExperiments();
        updateActiveFilters();
        searchInput.focus();
    }

    categoryBadges.forEach(function (badge) {
        badge.addEventListener('click', function () {
            activeCategory = badge.dataset.categoryFilter;
            categoryBadges.forEach(function (item) {
                const isActive = item === badge;
                item.classList.toggle('active', isActive);
                item.setAttribute('aria-pressed', String(isActive));
            });

            filterExperiments();
            updateActiveFilters();
        });
    });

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

    // Keyboard shortcuts: "/" focuses search, "Escape" clears search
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
});
