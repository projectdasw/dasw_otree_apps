/* ==========================================================
   DASW Project — Global oTree Admin Dynamic UX Enhancements
   Lightweight, safe enhancements across ALL admin pages.
   ========================================================== */

(function () {
    'use strict';

    /* ----------------------------------------------------------
       1. Lightweight Toast Notifications
       ---------------------------------------------------------- */
    function getToastContainer() {
        var existing = document.getElementById('dasw-toast-container');
        if (existing) return existing;
        var el = document.createElement('div');
        el.id = 'dasw-toast-container';
        el.className = 'dasw-toast-container';
        el.setAttribute('aria-live', 'polite');
        el.setAttribute('aria-atomic', 'true');
        document.body.appendChild(el);
        return el;
    }

    window.daswToast = function (message, type) {
        var container = getToastContainer();
        var toast = document.createElement('div');
        toast.className = 'dasw-toast ' + (type ? 'dasw-toast-' + type : 'dasw-toast-info');

        var iconClass = 'fa-solid fa-circle-info';
        if (type === 'success') iconClass = 'fa-solid fa-circle-check';
        else if (type === 'warning') iconClass = 'fa-solid fa-triangle-exclamation';
        else if (type === 'danger') iconClass = 'fa-solid fa-circle-xmark';

        toast.innerHTML =
            '<i class="' + iconClass + '"></i>' +
            '<span></span>';
        toast.querySelector('span').textContent = message;

        container.appendChild(toast);
        requestAnimationFrame(function () {
            toast.classList.add('is-visible');
        });

        setTimeout(function () {
            toast.classList.remove('is-visible');
            setTimeout(function () {
                if (toast.parentNode) toast.parentNode.removeChild(toast);
            }, 260);
        }, 2400);
    };

    /* ----------------------------------------------------------
       2. Navbar Shadow on Scroll + Floating Scroll-to-Top Button
       ---------------------------------------------------------- */
    function initScrollEnhancements() {
        var navbar = document.getElementById('top_menu');
        var btnTop = document.createElement('button');
        btnTop.type = 'button';
        btnTop.className = 'dasw-scroll-top';
        btnTop.setAttribute('aria-label', 'Scroll to top');
        btnTop.title = 'Back to top';
        btnTop.innerHTML = '<i class="fa-solid fa-chevron-up"></i>';
        document.body.appendChild(btnTop);

        btnTop.addEventListener('click', function () {
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });

        function onScroll() {
            var y = window.scrollY || document.documentElement.scrollTop;
            if (navbar) {
                navbar.classList.toggle('is-scrolled', y > 10);
            }
            btnTop.classList.toggle('is-visible', y > 320);
        }

        window.addEventListener('scroll', onScroll, { passive: true });
        onScroll();
    }

    /* ----------------------------------------------------------
       3. Live Quick-Search Filter for Sessions Table
       ---------------------------------------------------------- */
    function initSessionsEnhancements() {
        var form = document.getElementById('delete-archive-form');
        if (!form) return;

        var table = form.querySelector('table');
        var toolbar = form.querySelector('.admin-table-toolbar');
        if (!table || !toolbar) return;

        var rows = Array.from(table.querySelectorAll('tbody tr'));
        var checkboxes = form.querySelectorAll('input[name="session"]');

        // Live selected-count indicator
        var countLabel = toolbar.querySelector('.small.text-muted');
        var defaultLabelHTML = countLabel ? countLabel.innerHTML : '';

        function updateSelectedBadge() {
            if (!countLabel) return;
            var checked = form.querySelectorAll('input[name="session"]:checked').length;
            if (checked > 0) {
                countLabel.innerHTML =
                    '<span class="dasw-selected-pill"><i class="fa-solid fa-check-double me-1"></i>' +
                    checked + ' session' + (checked > 1 ? 's' : '') + ' selected</span>';
            } else {
                countLabel.innerHTML = defaultLabelHTML;
            }
        }

        checkboxes.forEach(function (cb) {
            cb.addEventListener('change', updateSelectedBadge);
        });
        var checkAll = form.querySelector('input[name="checkAll"]');
        if (checkAll) {
            checkAll.addEventListener('change', function () {
                setTimeout(updateSelectedBadge, 0);
            });
        }

        // Add live search input if there are 2+ rows
        if (rows.length >= 2) {
            var searchWrap = document.createElement('div');
            searchWrap.className = 'dasw-table-search';
            searchWrap.innerHTML =
                '<i class="fa-solid fa-magnifying-glass"></i>' +
                '<input type="search" class="form-control form-control-sm" placeholder="Filter by code, config, or label..." aria-label="Filter sessions">';
            var actionsGroup = toolbar.querySelector('.d-flex.align-items-center');
            if (actionsGroup) {
                actionsGroup.classList.add('flex-wrap');
                actionsGroup.insertBefore(searchWrap, actionsGroup.firstChild);
            } else {
                toolbar.insertBefore(searchWrap, toolbar.children[1] || null);
            }

            var input = searchWrap.querySelector('input');
            input.addEventListener('input', function () {
                var q = input.value.trim().toLowerCase();
                rows.forEach(function (row) {
                    var match = !q || row.textContent.toLowerCase().indexOf(q) !== -1;
                    row.style.display = match ? '' : 'none';
                });
            });

            input.addEventListener('keydown', function (e) {
                if (e.key === 'Escape' && input.value) {
                    input.value = '';
                    rows.forEach(function (row) { row.style.display = ''; });
                }
            });
        }
    }

    /* ----------------------------------------------------------
       4. Enhance Copy Buttons with Toast Feedback
       ---------------------------------------------------------- */
    function initCopyToastFeedback() {
        document.addEventListener('click', function (e) {
            var btn = e.target.closest('.btn-copy-url');
            if (!btn) return;
            window.daswToast('Link copied to clipboard', 'success');
        });
    }

    /* ----------------------------------------------------------
       5. Subtle Staggered Entrance for Cards
       ---------------------------------------------------------- */
    function initCardReveal() {
        if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            return;
        }
        var targets = document.querySelectorAll(
            '.experiment-grid > .col, .room-card, .check-card, .view-option-card'
        );
        targets.forEach(function (el, idx) {
            el.classList.add('dasw-fade-up');
            el.style.animationDelay = Math.min(idx * 45, 360) + 'ms';
        });
    }

    /* ----------------------------------------------------------
       6. Smooth Bootstrap Tab Indicator on Session Pages
       ---------------------------------------------------------- */
    function initSessionPageUX() {
        var demoConfigCodes = document.querySelectorAll('.experiment-meta-grid .meta-code');
        demoConfigCodes.forEach(function (codeEl) {
            codeEl.style.cursor = 'pointer';
            codeEl.title = 'Click to copy configuration ID';
            codeEl.addEventListener('click', function () {
                var text = codeEl.textContent.trim();
                if (!text) return;
                function done() {
                    window.daswToast('Copied "' + text + '"', 'success');
                }
                if (navigator.clipboard && navigator.clipboard.writeText) {
                    navigator.clipboard.writeText(text).then(done).catch(done);
                } else {
                    var tmp = document.createElement('textarea');
                    tmp.value = text;
                    document.body.appendChild(tmp);
                    tmp.select();
                    try { document.execCommand('copy'); } catch (err) {}
                    document.body.removeChild(tmp);
                    done();
                }
            });
        });
    }

    document.addEventListener('DOMContentLoaded', function () {
        initScrollEnhancements();
        initSessionsEnhancements();
        initCopyToastFeedback();
        initCardReveal();
        initSessionPageUX();
    });
})();
