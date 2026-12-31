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

    const STATUS_LABELS = {
        '': '',
        'development-process': 'In-Process (Development)',
        'integration-process': 'In-Process (Integration)',
        'patch-process': 'In-Process (Patch)',
        'development-complete': 'Completed (Development)',
        'integration-complete': 'Completed (Integration)',
        'patch-complete': 'Completed (Patch)',
    };

    const OWNER_KEY_STORAGE = 'dasw_owner_status_key';
    let statusMap = {};

    function getCardAppName(card) {
        const codeEl = card.querySelector('.meta-code');
        return codeEl ? codeEl.textContent.trim() : '';
    }

    function getCardCategory(card) {
        const el = card.querySelector('[data-category]');
        return (el ? el.dataset.category : 'research-experiment').trim();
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

        const ownerKey = sessionStorage.getItem(OWNER_KEY_STORAGE) || '';
        const itemsHtml = patches.map(function (patch) {
            const st = patch.status || '';
            const pillHtml = st && STATUS_LABELS[st]
                ? '<span class="status-pill ' + getStatusPillClass(st) + '"><span class="status-dot"></span>' + escapeHtml(STATUS_LABELS[st]) + '</span>'
                : '';
            const deleteBtnHtml = ownerKey
                ? '<button type="button" class="btn btn-outline-danger btn-sm ms-2 btn-delete-patch" data-patch-id="' + patch.id + '" title="Delete patch note"><i class="fa-regular fa-trash-can"></i></button>'
                : '';

            return (
                '<li class="patch-timeline-item">' +
                    '<div class="patch-timeline-card">' +
                        '<div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-1">' +
                            '<span class="patch-timeline-date">' + escapeHtml(patch.patch_date) + '</span>' +
                            '<div class="d-flex align-items-center">' + pillHtml + deleteBtnHtml + '</div>' +
                        '</div>' +
                        '<div class="patch-timeline-title">' + escapeHtml(patch.title) + '</div>' +
                        (patch.notes ? '<p class="patch-timeline-text">' + escapeHtml(patch.notes) + '</p>' : '') +
                    '</div>' +
                '</li>'
            );
        }).join('');

        body.innerHTML = '<ul class="patch-timeline">' + itemsHtml + '</ul>';

        body.querySelectorAll('.btn-delete-patch').forEach(function (btn) {
            btn.addEventListener('click', function () {
                const patchId = btn.getAttribute('data-patch-id');
                if (!patchId) return;
                deletePatchEntry(patchId);
            });
        });
    }

    function applyStatusData(data) {
        statusMap = data || {};
        cards.forEach(function (card) {
            const appName = getCardAppName(card);
            if (!appName || !Object.prototype.hasOwnProperty.call(statusMap, appName)) {
                return;
            }
            const entry = statusMap[appName];
            renderCardStatus(card, entry.status || '');
            renderPatchModal(appName, entry.patches || []);
        });

        updateStatsAndCounts();
        filterExperiments();
        syncEditorStatusField();
    }

    function loadStatusesFromServer() {
        fetch('/api/app-status', { cache: 'no-store' })
            .then(function (res) {
                if (!res.ok) return null;
                return res.json();
            })
            .then(function (payload) {
                if (payload && payload.ok && payload.data) {
                    applyStatusData(payload.data);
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

    /* ----------------------------------------------------------
       Owner-Only Status Manager Modal Logic
       ---------------------------------------------------------- */
    const unlockPanel = document.getElementById('owner-unlock-panel');
    const editorPanel = document.getElementById('owner-editor-panel');
    const ownerKeyInput = document.getElementById('owner-key-input');
    const btnUnlock = document.getElementById('btn-unlock-owner');
    const btnLock = document.getElementById('btn-lock-owner');
    const unlockError = document.getElementById('owner-unlock-error');
    const appSelect = document.getElementById('status-app-select');
    const statusSelect = document.getElementById('status-value-select');
    const patchTitleInput = document.getElementById('patch-title-input');
    const patchDateInput = document.getElementById('patch-date-input');
    const patchNotesInput = document.getElementById('patch-notes-input');
    const btnSave = document.getElementById('btn-save-status');
    const saveFeedback = document.getElementById('owner-save-feedback');

    function notify(msg, type) {
        if (window.daswToast) {
            window.daswToast(msg, type);
        }
    }

    function syncEditorStatusField() {
        if (!appSelect || !statusSelect) return;
        const appName = appSelect.value;
        const entry = statusMap[appName];
        statusSelect.value = entry ? (entry.status || '') : '';
    }

    function setUnlockedUI(unlocked) {
        if (!unlockPanel || !editorPanel) return;
        unlockPanel.hidden = unlocked;
        editorPanel.hidden = !unlocked;
        if (unlocked) {
            syncEditorStatusField();
            applyStatusData(statusMap);
        }
    }

    function deletePatchEntry(patchId) {
        const key = sessionStorage.getItem(OWNER_KEY_STORAGE) || '';
        if (!key) {
            notify('Unlock Owner Key first.', 'warning');
            return;
        }
        fetch('/api/app-status/patch/' + encodeURIComponent(patchId), {
            method: 'DELETE',
            headers: { 'X-DASW-Status-Key': key },
        })
            .then(function (res) { return res.json().then(function (d) { return { ok: res.ok, body: d }; }); })
            .then(function (result) {
                if (!result.ok || !result.body.ok) {
                    notify(result.body.error || 'Failed to delete patch note.', 'danger');
                    return;
                }
                applyStatusData(result.body.data);
                notify('Patch note deleted.', 'success');
            })
            .catch(function () {
                notify('Network error while deleting patch.', 'danger');
            });
    }

    if (appSelect) {
        appSelect.addEventListener('change', syncEditorStatusField);
    }

    if (btnUnlock && ownerKeyInput) {
        function doUnlock() {
            const key = ownerKeyInput.value.trim();
            if (!key) {
                if (unlockError) {
                    unlockError.textContent = 'Please enter your Owner Key.';
                    unlockError.hidden = false;
                }
                return;
            }
            if (unlockError) unlockError.hidden = true;
            btnUnlock.disabled = true;

            fetch('/api/app-status/verify', {
                method: 'POST',
                headers: { 'X-DASW-Status-Key': key },
            })
                .then(function (res) { return res.json().then(function (d) { return { ok: res.ok, body: d }; }); })
                .then(function (result) {
                    if (!result.ok || !result.body.ok) {
                        if (unlockError) {
                            unlockError.textContent = result.body.error || 'Invalid Owner Key.';
                            unlockError.hidden = false;
                        }
                        return;
                    }
                    sessionStorage.setItem(OWNER_KEY_STORAGE, key);
                    ownerKeyInput.value = '';
                    setUnlockedUI(true);
                    notify('Owner mode unlocked.', 'success');
                })
                .catch(function () {
                    if (unlockError) {
                        unlockError.textContent = 'Could not reach /api/app-status/verify. Restart oTree server first.';
                        unlockError.hidden = false;
                    }
                })
                .finally(function () {
                    btnUnlock.disabled = false;
                });
        }

        btnUnlock.addEventListener('click', doUnlock);
        ownerKeyInput.addEventListener('keydown', function (e) {
            if (e.key === 'Enter') doUnlock();
        });
    }

    if (btnLock) {
        btnLock.addEventListener('click', function () {
            sessionStorage.removeItem(OWNER_KEY_STORAGE);
            setUnlockedUI(false);
            applyStatusData(statusMap);
            notify('Owner mode locked.', 'info');
        });
    }

    if (btnSave) {
        btnSave.addEventListener('click', function () {
            const key = sessionStorage.getItem(OWNER_KEY_STORAGE) || '';
            if (!key) {
                setUnlockedUI(false);
                return;
            }
            const payload = {
                app_name: appSelect.value,
                status: statusSelect.value,
                patch_title: patchTitleInput ? patchTitleInput.value.trim() : '',
                patch_date: patchDateInput ? patchDateInput.value.trim() : '',
                patch_notes: patchNotesInput ? patchNotesInput.value.trim() : '',
            };

            btnSave.disabled = true;
            if (saveFeedback) saveFeedback.hidden = true;

            fetch('/api/app-status', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-DASW-Status-Key': key,
                },
                body: JSON.stringify(payload),
            })
                .then(function (res) { return res.json().then(function (d) { return { ok: res.ok, body: d }; }); })
                .then(function (result) {
                    if (!result.ok || !result.body.ok) {
                        if (saveFeedback) {
                            saveFeedback.className = 'small mt-2 text-danger';
                            saveFeedback.textContent = result.body.error || 'Failed to save status.';
                            saveFeedback.hidden = false;
                        }
                        return;
                    }
                    if (patchTitleInput) patchTitleInput.value = '';
                    if (patchDateInput) patchDateInput.value = '';
                    if (patchNotesInput) patchNotesInput.value = '';
                    if (saveFeedback) {
                        saveFeedback.className = 'small mt-2 text-success';
                        saveFeedback.textContent = 'Status saved to database.';
                        saveFeedback.hidden = false;
                    }
                    applyStatusData(result.body.data);
                    notify('Status updated for ' + payload.app_name, 'success');
                })
                .catch(function () {
                    if (saveFeedback) {
                        saveFeedback.className = 'small mt-2 text-danger';
                        saveFeedback.textContent = 'Network error while saving status.';
                        saveFeedback.hidden = false;
                    }
                })
                .finally(function () {
                    btnSave.disabled = false;
                });
        });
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

    if (sessionStorage.getItem(OWNER_KEY_STORAGE)) {
        setUnlockedUI(true);
    }

    updateStatsAndCounts();
    filterExperiments();
    updateActiveFilters();
    loadStatusesFromServer();
});
