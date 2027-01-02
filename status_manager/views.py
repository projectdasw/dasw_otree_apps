import html
import json

from starlette.responses import HTMLResponse, RedirectResponse

from status_manager.auth import (
    clear_session_cookie,
    create_session_token,
    get_authenticated_user,
    is_auth_configured,
    set_session_cookie,
    verify_credentials,
)
from status_manager.db import (
    STATUS_LABELS,
    default_category_for_app,
    get_all_categories,
    get_all_statuses,
)


def _get_session_apps():
    """Collect active apps from settings.SESSION_CONFIGS."""
    try:
        import settings as otree_settings
        configs = getattr(otree_settings, 'SESSION_CONFIGS', [])
    except Exception:
        configs = []
    apps = []
    for cfg in configs:
        name = cfg.get('name', '').strip()
        if not name:
            continue
        apps.append({
            'name': name,
            'display_name': cfg.get('display_name', name),
            'default_category': default_category_for_app(name),
        })
    return apps


def _render_login_html(error_msg='', warning_msg=''):
    error_html = (
        f'<div class="alert alert-danger">{html.escape(error_msg)}</div>'
        if error_msg
        else ''
    )
    warning_html = (
        f'<div class="alert alert-warning">{html.escape(warning_msg)}</div>'
        if warning_msg
        else ''
    )
    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DASW Status Admin &mdash; Login</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    min-height: 100vh;
    font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    background: radial-gradient(circle at top right, #1e293b 0%, #0f172a 55%, #020617 100%);
    color: #e2e8f0;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 24px;
  }}
  .card {{
    width: 100%;
    max-width: 420px;
    background: rgba(15, 23, 42, 0.92);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 16px;
    padding: 32px;
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
  }}
  .badge {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 12px;
    font-weight: 600;
    color: #93c5fd;
    background: rgba(59, 130, 246, 0.14);
    border: 1px solid rgba(96, 165, 250, 0.3);
    border-radius: 999px;
    padding: 4px 12px;
    margin-bottom: 16px;
  }}
  h1 {{ margin: 0 0 6px; font-size: 22px; color: #f8fafc; }}
  .subtitle {{ margin: 0 0 24px; font-size: 14px; color: #cbd5e1; }}
  label {{ display: block; font-size: 13px; font-weight: 600; color: #e2e8f0; margin-bottom: 6px; }}
  input {{
    width: 100%;
    padding: 11px 13px;
    border-radius: 10px;
    border: 1px solid rgba(148, 163, 184, 0.32);
    background: #0b1220;
    color: #f8fafc;
    font-size: 14px;
    margin-bottom: 16px;
    outline: none;
    transition: border-color 0.15s, box-shadow 0.15s;
  }}
  input:focus {{
    border-color: #60a5fa;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.25);
  }}
  button {{
    width: 100%;
    padding: 11px 16px;
    border: none;
    border-radius: 10px;
    background: #2563eb;
    color: #fff;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.15s;
  }}
  button:hover {{ background: #1d4ed8; }}
  .alert {{
    padding: 10px 12px;
    border-radius: 10px;
    font-size: 13px;
    margin-bottom: 16px;
  }}
  .alert-danger {{
    background: rgba(239, 68, 68, 0.15);
    border: 1px solid rgba(248, 113, 113, 0.4);
    color: #fecaca;
  }}
  .alert-warning {{
    background: rgba(245, 158, 11, 0.15);
    border: 1px solid rgba(251, 191, 36, 0.4);
    color: #fde68a;
  }}
  .footer {{
    margin-top: 20px;
    text-align: center;
    font-size: 13px;
  }}
  .footer a {{ color: #93c5fd; text-decoration: none; }}
  .footer a:hover {{ text-decoration: underline; }}
</style>
</head>
<body>
  <div class="card">
    <div class="badge">Owner Access Only</div>
    <h1>DASW Status Admin</h1>
    <p class="subtitle">Masuk untuk mengelola status, kategori &amp; riwayat patch eksperimen oTree.</p>
    {warning_html}
    {error_html}
    <form method="post" action="/status-admin/login" autocomplete="on">
      <label for="username">Username</label>
      <input id="username" name="username" type="text" required autofocus autocomplete="username" placeholder="Masukkan username owner">
      <label for="password">Password</label>
      <input id="password" name="password" type="password" required autocomplete="current-password" placeholder="Masukkan password">
      <button type="submit">Masuk ke Dashboard</button>
    </form>
    <div class="footer">
      <a href="/demo">&larr; Kembali ke halaman Demo</a>
    </div>
  </div>
</body>
</html>"""


def _render_dashboard_html(username, apps, status_data, categories):
    apps_json = json.dumps(apps).replace('</', '<\\/')
    status_json = json.dumps(status_data).replace('</', '<\\/')
    labels_json = json.dumps(STATUS_LABELS).replace('</', '<\\/')
    categories_json = json.dumps(categories).replace('</', '<\\/')

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DASW Status Admin &mdash; Dashboard</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; }}
  :root {{
    --bg: #0f172a;
    --surface: #111c33;
    --surface-2: #0b1220;
    --border: rgba(148, 163, 184, 0.2);
    --text: #f1f5f9;
    --muted: #94a3b8;
    --primary: #3b82f6;
    --primary-hover: #2563eb;
    --success: #22c55e;
    --warning: #f59e0b;
    --danger: #ef4444;
  }}
  body {{
    margin: 0;
    font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
  }}
  header {{
    background: rgba(15, 23, 42, 0.96);
    border-bottom: 1px solid var(--border);
    padding: 14px 24px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }}
  .brand h1 {{ margin: 0; font-size: 18px; color: #f8fafc; }}
  .brand p {{ margin: 0; font-size: 12px; color: #cbd5e1; }}
  .header-actions {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
  .user-pill {{
    font-size: 12px;
    color: #cbd5e1;
    background: rgba(148, 163, 184, 0.12);
    border: 1px solid var(--border);
    padding: 6px 12px;
    border-radius: 999px;
  }}
  .btn {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    padding: 8px 14px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    border: 1px solid transparent;
    cursor: pointer;
    text-decoration: none;
    transition: background 0.15s, border-color 0.15s;
  }}
  .btn-primary {{ background: var(--primary); color: #fff; }}
  .btn-primary:hover {{ background: var(--primary-hover); }}
  .btn-ghost {{ background: transparent; border-color: var(--border); color: #e2e8f0; }}
  .btn-ghost:hover {{ background: rgba(148, 163, 184, 0.12); }}
  .btn-sm {{ padding: 5px 10px; font-size: 12px; }}
  .btn-danger {{ background: rgba(239, 68, 68, 0.14); border-color: rgba(248, 113, 113, 0.35); color: #fca5a5; padding: 5px 10px; font-size: 12px; }}
  .btn-danger:hover {{ background: rgba(239, 68, 68, 0.28); }}
  main {{ max-width: 1180px; margin: 0 auto; padding: 24px; }}
  .stats {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 14px;
    margin-bottom: 24px;
  }}
  .stat-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 18px;
  }}
  .stat-label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
  .stat-value {{ font-size: 26px; font-weight: 700; margin-top: 4px; color: #f8fafc; }}
  .panel {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 18px;
    margin-bottom: 24px;
  }}
  .panel summary {{
    cursor: pointer;
    font-size: 15px;
    font-weight: 700;
    color: #f8fafc;
    list-style: none;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .panel summary::-webkit-details-marker {{ display: none; }}
  .panel-hint {{ font-size: 12px; font-weight: 400; color: var(--muted); }}
  .cat-form {{
    display: grid;
    grid-template-columns: 1.2fr 1fr 1.2fr 90px auto;
    gap: 10px;
    margin-top: 14px;
    align-items: end;
  }}
  @media (max-width: 820px) {{
    .cat-form {{ grid-template-columns: 1fr 1fr; }}
  }}
  .cat-table-wrap {{ overflow-x: auto; margin-top: 14px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--border); }}
  th {{ color: var(--muted); font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; }}
  code {{ font-family: ui-monospace, SFMono-Regular, monospace; font-size: 12px; color: #93c5fd; }}
  .toolbar {{
    display: flex;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 18px;
  }}
  .toolbar input, .toolbar select {{
    padding: 9px 12px;
    border-radius: 8px;
    border: 1px solid var(--border);
    background: var(--surface-2);
    color: var(--text);
    font-size: 14px;
  }}
  .toolbar input {{ flex: 1; min-width: 220px; }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
    gap: 16px;
  }}
  .app-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 18px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }}
  .app-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }}
  .app-title {{ margin: 0; font-size: 16px; font-weight: 700; color: #f8fafc; }}
  .app-code {{ font-size: 12px; color: var(--muted); font-family: ui-monospace, SFMono-Regular, monospace; }}
  .field-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
  .pill {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 11px;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 999px;
    white-space: nowrap;
  }}
  .pill-complete {{ background: rgba(34, 197, 94, 0.16); color: #86efac; border: 1px solid rgba(34, 197, 94, 0.35); }}
  .pill-process {{ background: rgba(245, 158, 11, 0.16); color: #fcd34d; border: 1px solid rgba(245, 158, 11, 0.35); }}
  .pill-none {{ background: rgba(148, 163, 184, 0.12); color: #cbd5e1; border: 1px solid var(--border); }}
  .pill-cat {{ background: rgba(59, 130, 246, 0.14); color: #93c5fd; border: 1px solid rgba(96, 165, 250, 0.3); }}
  .updated {{ font-size: 11px; color: var(--muted); }}
  label {{ display: block; font-size: 12px; font-weight: 600; color: #cbd5e1; margin-bottom: 4px; }}
  select, input[type="text"], input[type="number"], textarea {{
    width: 100%;
    padding: 8px 10px;
    border-radius: 8px;
    border: 1px solid var(--border);
    background: var(--surface-2);
    color: var(--text);
    font-size: 13px;
    font-family: inherit;
  }}
  .patch-box {{
    background: rgba(2, 6, 23, 0.45);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}
  .patch-box summary {{ cursor: pointer; font-size: 12px; font-weight: 600; color: #93c5fd; }}
  .patch-row {{ display: grid; grid-template-columns: 1fr 140px; gap: 8px; }}
  .patch-list {{ list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }}
  .patch-item {{
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px;
    font-size: 12px;
  }}
  .patch-item-head {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 4px; }}
  .patch-item-title {{ font-weight: 600; color: #f8fafc; }}
  .patch-item-notes {{ margin: 2px 0 0; color: #cbd5e1; }}
  .toast {{
    position: fixed;
    right: 20px;
    bottom: 20px;
    padding: 12px 16px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 600;
    color: #fff;
    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.4);
    z-index: 9999;
    display: none;
  }}
  .toast.ok {{ background: #15803d; display: block; }}
  .toast.err {{ background: #b91c1c; display: block; }}
  .empty-note {{ font-size: 12px; color: var(--muted); }}
</style>
</head>
<body>
  <header>
    <div class="brand">
      <h1>DASW Status Admin</h1>
      <p>Experimental Research Laboratory &middot; Single-Owner Dashboard</p>
    </div>
    <div class="header-actions">
      <span class="user-pill">Login sebagai <strong>{html.escape(username)}</strong></span>
      <a class="btn btn-ghost" href="/demo">Lihat Halaman Demo</a>
      <form method="post" action="/status-admin/logout" style="margin:0;">
        <button class="btn btn-ghost" type="submit">Logout</button>
      </form>
    </div>
  </header>

  <main>
    <section class="stats">
      <div class="stat-card">
        <div class="stat-label">Total Apps</div>
        <div class="stat-value" id="stat-total">0</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Completed</div>
        <div class="stat-value" id="stat-complete" style="color:#86efac;">0</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">In-Process</div>
        <div class="stat-value" id="stat-process" style="color:#fcd34d;">0</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Kategori</div>
        <div class="stat-value" id="stat-categories" style="color:#c4b5fd;">0</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Total Patch Notes</div>
        <div class="stat-value" id="stat-patches" style="color:#93c5fd;">0</div>
      </div>
    </section>

    <details class="panel" id="category-panel">
      <summary>
        <span>Kelola Kategori Aplikasi</span>
        <span class="panel-hint">Klik untuk tambah / ubah / hapus kategori</span>
      </summary>
      <div class="cat-form">
        <div>
          <label for="cat-label">Nama Kategori</label>
          <input id="cat-label" type="text" placeholder="mis. Behavioral Economics">
        </div>
        <div>
          <label for="cat-slug">Slug (opsional)</label>
          <input id="cat-slug" type="text" placeholder="otomatis dari nama">
        </div>
        <div>
          <label for="cat-icon">Icon Font Awesome</label>
          <input id="cat-icon" type="text" placeholder="fa-solid fa-folder" value="fa-solid fa-folder">
        </div>
        <div>
          <label for="cat-order">Urutan</label>
          <input id="cat-order" type="number" placeholder="Auto">
        </div>
        <button type="button" class="btn btn-primary" id="btn-save-cat">Simpan</button>
      </div>
      <div class="cat-table-wrap">
        <table>
          <thead>
            <tr>
              <th>Nama</th>
              <th>Slug</th>
              <th>Icon</th>
              <th>Urutan</th>
              <th>Aksi</th>
            </tr>
          </thead>
          <tbody id="cat-tbody"></tbody>
        </table>
      </div>
    </details>

    <div class="toolbar">
      <input id="search" type="search" placeholder="Cari nama atau kode eksperimen...">
      <select id="filter-category"></select>
      <select id="filter-status">
        <option value="all">Semua status</option>
        <option value="development-process">In-Process (Development)</option>
        <option value="integration-process">In-Process (Integration)</option>
        <option value="patch-process">In-Process (Patch)</option>
        <option value="development-complete">Completed (Development)</option>
        <option value="integration-complete">Completed (Integration)</option>
        <option value="patch-complete">Completed (Patch)</option>
        <option value="">Tanpa status</option>
      </select>
    </div>

    <div class="grid" id="app-grid"></div>
  </main>

  <div id="toast" class="toast" role="status" aria-live="polite"></div>

<script>
(function () {{
  const APPS = {apps_json};
  const LABELS = {labels_json};
  let statusData = {status_json};
  let categories = {categories_json};

  const grid = document.getElementById('app-grid');
  const searchEl = document.getElementById('search');
  const filterCatEl = document.getElementById('filter-category');
  const filterEl = document.getElementById('filter-status');
  const catTbody = document.getElementById('cat-tbody');
  const catLabelEl = document.getElementById('cat-label');
  const catSlugEl = document.getElementById('cat-slug');
  const catIconEl = document.getElementById('cat-icon');
  const catOrderEl = document.getElementById('cat-order');
  const btnSaveCat = document.getElementById('btn-save-cat');
  const toastEl = document.getElementById('toast');
  let toastTimer = null;

  function showToast(msg, isError) {{
    toastEl.textContent = msg;
    toastEl.className = 'toast ' + (isError ? 'err' : 'ok');
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {{ toastEl.className = 'toast'; }}, 3200);
  }}

  function esc(str) {{
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }}

  function pillClass(st) {{
    if (!st) return 'pill-none';
    return st.endsWith('-complete') ? 'pill-complete' : 'pill-process';
  }}

  function getCategoryLabel(slug) {{
    const found = categories.find(function (c) {{ return c.slug === slug; }});
    return found ? found.label : (slug || 'Tanpa kategori');
  }}

  function getAppCategory(app) {{
    const entry = statusData[app.name];
    if (entry && typeof entry.category === 'string') return entry.category;
    return app.default_category || '';
  }}

  function buildStatusOptions(selected) {{
    return Object.keys(LABELS).map(function (k) {{
      const label = k ? LABELS[k] : 'No status badge';
      const sel = k === selected ? ' selected' : '';
      return '<option value="' + esc(k) + '"' + sel + '>' + esc(label) + '</option>';
    }}).join('');
  }}

  function buildCategoryOptions(selected) {{
    const noneSel = !selected ? ' selected' : '';
    const opts = categories.map(function (c) {{
      const sel = c.slug === selected ? ' selected' : '';
      return '<option value="' + esc(c.slug) + '"' + sel + '>' + esc(c.label) + '</option>';
    }}).join('');
    return '<option value=""' + noneSel + '>Tanpa kategori</option>' + opts;
  }}

  function renderCategoryFilter() {{
    const current = filterCatEl.value || 'all';
    const opts = categories.map(function (c) {{
      return '<option value="' + esc(c.slug) + '">' + esc(c.label) + '</option>';
    }}).join('');
    filterCatEl.innerHTML =
      '<option value="all">Semua kategori</option>' +
      opts +
      '<option value="">Tanpa kategori</option>';
    filterCatEl.value = Array.from(filterCatEl.options).some(function (o) {{ return o.value === current; }})
      ? current
      : 'all';
  }}

  function renderCategoryTable() {{
    if (!categories.length) {{
      catTbody.innerHTML = '<tr><td colspan="5" class="empty-note">Belum ada kategori.</td></tr>';
      return;
    }}
    catTbody.innerHTML = categories.map(function (c) {{
      return (
        '<tr>' +
          '<td>' + esc(c.label) + '</td>' +
          '<td><code>' + esc(c.slug) + '</code></td>' +
          '<td><code>' + esc(c.icon) + '</code></td>' +
          '<td>' + esc(c.sort_order) + '</td>' +
          '<td style="display:flex;gap:6px;">' +
            '<button type="button" class="btn btn-ghost btn-sm" data-edit-cat="' + esc(c.slug) + '">Edit</button>' +
            '<button type="button" class="btn btn-danger" data-del-cat="' + esc(c.slug) + '">Hapus</button>' +
          '</td>' +
        '</tr>'
      );
    }}).join('');

    catTbody.querySelectorAll('[data-edit-cat]').forEach(function (btn) {{
      btn.addEventListener('click', function () {{
        const slug = btn.getAttribute('data-edit-cat');
        const c = categories.find(function (x) {{ return x.slug === slug; }});
        if (!c) return;
        catLabelEl.value = c.label;
        catSlugEl.value = c.slug;
        catIconEl.value = c.icon || 'fa-solid fa-folder';
        catOrderEl.value = c.sort_order;
        catLabelEl.focus();
      }});
    }});

    catTbody.querySelectorAll('[data-del-cat]').forEach(function (btn) {{
      btn.addEventListener('click', function () {{
        const slug = btn.getAttribute('data-del-cat');
        if (!confirm('Hapus kategori "' + slug + '"? Aplikasi di kategori ini akan menjadi tanpa kategori.')) return;
        btn.disabled = true;
        fetch('/api/app-categories/' + encodeURIComponent(slug), {{
          method: 'DELETE',
          credentials: 'same-origin',
        }})
          .then(function (r) {{
            if (r.status === 401) {{ window.location.href = '/status-admin/login'; return null; }}
            return r.json().then(function (d) {{ return {{ ok: r.ok, body: d }}; }});
          }})
          .then(function (res) {{
            if (!res) return;
            if (!res.ok || !res.body.ok) {{
              showToast((res.body && res.body.error) || 'Gagal menghapus kategori.', true);
              return;
            }}
            categories = res.body.categories;
            statusData = res.body.data;
            renderCategoryFilter();
            renderCategoryTable();
            render();
            showToast('Kategori berhasil dihapus.', false);
          }})
          .catch(function () {{ showToast('Gagal menghubungi server.', true); }});
      }});
    }});
  }}

  btnSaveCat.addEventListener('click', function () {{
    const label = catLabelEl.value.trim();
    if (!label) {{
      showToast('Nama kategori wajib diisi.', true);
      catLabelEl.focus();
      return;
    }}
    const payload = {{
      label: label,
      slug: catSlugEl.value.trim(),
      icon: catIconEl.value.trim() || 'fa-solid fa-folder',
      sort_order: catOrderEl.value.trim(),
    }};
    btnSaveCat.disabled = true;
    fetch('/api/app-categories', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      credentials: 'same-origin',
      body: JSON.stringify(payload),
    }})
      .then(function (r) {{
        if (r.status === 401) {{ window.location.href = '/status-admin/login'; return null; }}
        return r.json().then(function (d) {{ return {{ ok: r.ok, body: d }}; }});
      }})
      .then(function (res) {{
        if (!res) return;
        if (!res.ok || !res.body.ok) {{
          showToast((res.body && res.body.error) || 'Gagal menyimpan kategori.', true);
          return;
        }}
        categories = res.body.categories;
        statusData = res.body.data;
        catLabelEl.value = '';
        catSlugEl.value = '';
        catIconEl.value = 'fa-solid fa-folder';
        catOrderEl.value = '';
        renderCategoryFilter();
        renderCategoryTable();
        render();
        showToast('Kategori berhasil disimpan.', false);
      }})
      .catch(function () {{ showToast('Gagal menghubungi server.', true); }})
      .finally(function () {{ btnSaveCat.disabled = false; }});
  }});

  function updateStats() {{
    let complete = 0;
    let process = 0;
    let patches = 0;
    APPS.forEach(function (app) {{
      const entry = statusData[app.name] || {{}};
      const st = entry.status || '';
      if (st.endsWith('-complete')) complete++;
      else if (st.endsWith('-process')) process++;
      patches += (entry.patches || []).length;
    }});
    document.getElementById('stat-total').textContent = APPS.length;
    document.getElementById('stat-complete').textContent = complete;
    document.getElementById('stat-process').textContent = process;
    document.getElementById('stat-categories').textContent = categories.length;
    document.getElementById('stat-patches').textContent = patches;
  }}

  function render() {{
    updateStats();
    const q = searchEl.value.trim().toLowerCase();
    const fs = filterEl.value;
    const fc = filterCatEl.value;

    const filtered = APPS.filter(function (app) {{
      const entry = statusData[app.name] || {{ status: '' }};
      const st = entry.status || '';
      const cat = getAppCategory(app);
      const matchesQ = !q || app.name.toLowerCase().includes(q) || app.display_name.toLowerCase().includes(q);
      const matchesS = fs === 'all' || st === fs;
      const matchesC = fc === 'all' || cat === fc;
      return matchesQ && matchesS && matchesC;
    }});

    if (!filtered.length) {{
      grid.innerHTML = '<div class="empty-note">Tidak ada aplikasi yang cocok dengan filter.</div>';
      return;
    }}

    grid.innerHTML = filtered.map(function (app) {{
      const entry = statusData[app.name] || {{ status: '', updated_at: '-', patches: [] }};
      const st = entry.status || '';
      const cat = getAppCategory(app);
      const patches = entry.patches || [];
      const badgeLabel = LABELS[st] || 'No Status';
      const patchItems = patches.length
        ? patches.map(function (p) {{
            return (
              '<li class="patch-item">' +
                '<div class="patch-item-head">' +
                  '<span class="patch-item-title">' + esc(p.title) + '</span>' +
                  '<button type="button" class="btn btn-danger" data-del-patch="' + p.id + '">Hapus</button>' +
                '</div>' +
                '<div class="updated">' + esc(p.patch_date) + ' &middot; ' + esc(LABELS[p.status] || p.status || '-') + '</div>' +
                (p.notes ? '<p class="patch-item-notes">' + esc(p.notes) + '</p>' : '') +
              '</li>'
            );
          }}).join('')
        : '<li class="empty-note">Belum ada riwayat patch.</li>';

      return (
        '<article class="app-card" data-app="' + esc(app.name) + '">' +
          '<div class="app-head">' +
            '<div>' +
              '<h2 class="app-title">' + esc(app.display_name) + '</h2>' +
              '<div class="app-code">' + esc(app.name) + '</div>' +
            '</div>' +
            '<span class="pill ' + pillClass(st) + '">' + esc(badgeLabel) + '</span>' +
          '</div>' +
          '<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">' +
            '<span class="pill pill-cat">' + esc(getCategoryLabel(cat)) + '</span>' +
            '<span class="updated">Diubah: ' + esc(entry.updated_at || '-') + '</span>' +
          '</div>' +
          '<div class="field-grid">' +
            '<div>' +
              '<label>Kategori</label>' +
              '<select class="category-select">' + buildCategoryOptions(cat) + '</select>' +
            '</div>' +
            '<div>' +
              '<label>Status Aplikasi</label>' +
              '<select class="status-select">' + buildStatusOptions(st) + '</select>' +
            '</div>' +
          '</div>' +
          '<details class="patch-box">' +
            '<summary>+ Tambah Patch Note (opsional)</summary>' +
            '<div class="patch-row">' +
              '<input type="text" class="patch-title" placeholder="Judul patch (mis. Integration completed)">' +
              '<input type="text" class="patch-date" placeholder="Tanggal (opsional)">' +
            '</div>' +
            '<textarea class="patch-notes" rows="2" placeholder="Catatan singkat perubahan..."></textarea>' +
          '</details>' +
          '<button type="button" class="btn btn-primary btn-save">Simpan Perubahan</button>' +
          '<details class="patch-box">' +
            '<summary>Riwayat Patch (' + patches.length + ')</summary>' +
            '<ul class="patch-list">' + patchItems + '</ul>' +
          '</details>' +
        '</article>'
      );
    }}).join('');

    grid.querySelectorAll('.app-card').forEach(function (card) {{
      const appName = card.getAttribute('data-app');
      const saveBtn = card.querySelector('.btn-save');
      saveBtn.addEventListener('click', function () {{
        const payload = {{
          app_name: appName,
          category: card.querySelector('.category-select').value,
          status: card.querySelector('.status-select').value,
          patch_title: card.querySelector('.patch-title').value.trim(),
          patch_date: card.querySelector('.patch-date').value.trim(),
          patch_notes: card.querySelector('.patch-notes').value.trim(),
        }};
        saveBtn.disabled = true;
        fetch('/api/app-status', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          credentials: 'same-origin',
          body: JSON.stringify(payload),
        }})
          .then(function (r) {{
            if (r.status === 401) {{
              window.location.href = '/status-admin/login';
              return null;
            }}
            return r.json().then(function (d) {{ return {{ ok: r.ok, body: d }}; }});
          }})
          .then(function (res) {{
            if (!res) return;
            if (!res.ok || !res.body.ok) {{
              showToast((res.body && res.body.error) || 'Gagal menyimpan perubahan.', true);
              return;
            }}
            statusData = res.body.data;
            if (res.body.categories) categories = res.body.categories;
            render();
            showToast('Perubahan ' + appName + ' berhasil disimpan.', false);
          }})
          .catch(function () {{
            showToast('Gagal menghubungi server.', true);
          }})
          .finally(function () {{
            saveBtn.disabled = false;
          }});
      }});

      card.querySelectorAll('[data-del-patch]').forEach(function (delBtn) {{
        delBtn.addEventListener('click', function () {{
          const patchId = delBtn.getAttribute('data-del-patch');
          if (!patchId || !confirm('Hapus catatan patch ini?')) return;
          delBtn.disabled = true;
          fetch('/api/app-status/patch/' + encodeURIComponent(patchId), {{
            method: 'DELETE',
            credentials: 'same-origin',
          }})
            .then(function (r) {{
              if (r.status === 401) {{
                window.location.href = '/status-admin/login';
                return null;
              }}
              return r.json().then(function (d) {{ return {{ ok: r.ok, body: d }}; }});
            }})
            .then(function (res) {{
              if (!res) return;
              if (!res.ok || !res.body.ok) {{
                showToast((res.body && res.body.error) || 'Gagal menghapus patch.', true);
                return;
              }}
              statusData = res.body.data;
              render();
              showToast('Patch berhasil dihapus.', false);
            }})
            .catch(function () {{
              showToast('Gagal menghubungi server.', true);
            }});
        }});
      }});
    }});
  }}

  searchEl.addEventListener('input', render);
  filterCatEl.addEventListener('change', render);
  filterEl.addEventListener('change', render);
  renderCategoryFilter();
  renderCategoryTable();
  render();
}})();
</script>
</body>
</html>"""


async def login_page(request):
    if get_authenticated_user(request):
        return RedirectResponse('/status-admin', status_code=303)
    warning = ''
    if not is_auth_configured():
        warning = (
            'DASW_ADMIN_USERNAME dan DASW_ADMIN_PASSWORD belum diatur di environment (.env) server.'
        )
    if request.method == 'GET':
        return HTMLResponse(_render_login_html(warning_msg=warning))

    form = await request.form()
    username = str(form.get('username', '')).strip()
    password = str(form.get('password', ''))
    if not is_auth_configured():
        return HTMLResponse(_render_login_html(warning_msg=warning), status_code=503)
    if not verify_credentials(username, password):
        return HTMLResponse(
            _render_login_html(error_msg='Username atau password salah.'),
            status_code=401,
        )

    token = create_session_token(username)
    response = RedirectResponse('/status-admin', status_code=303)
    set_session_cookie(response, token, request)
    return response


async def logout_view(request):
    response = RedirectResponse('/status-admin/login', status_code=303)
    clear_session_cookie(response)
    return response


async def dashboard_page(request):
    username = get_authenticated_user(request)
    if not username:
        return RedirectResponse('/status-admin/login', status_code=303)
    apps = _get_session_apps()
    status_data = get_all_statuses()
    categories = get_all_categories()
    return HTMLResponse(_render_dashboard_html(username, apps, status_data, categories))
