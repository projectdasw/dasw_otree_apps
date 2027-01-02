import os
import re
import sqlite3
from datetime import datetime, timezone

try:
    import psycopg2
    import psycopg2.extras
except ImportError:
    psycopg2 = None


STATUS_LABELS = {
    '': '',
    'development-process': 'In-Process (Development)',
    'integration-process': 'In-Process (Integration)',
    'patch-process': 'In-Process (Patch)',
    'development-complete': 'Completed (Development)',
    'integration-complete': 'Completed (Integration)',
    'patch-complete': 'Completed (Patch)',
}

DEFAULT_CATEGORIES = [
    {'slug': 'real-effort-task', 'label': 'Real Effort Task', 'icon': 'fa-solid fa-keyboard', 'sort_order': 1},
    {'slug': 'research-experiment', 'label': 'Research Experiment', 'icon': 'fa-solid fa-flask-vial', 'sort_order': 2},
    {'slug': 'shopping-simulation', 'label': 'Shopping Simulation', 'icon': 'fa-solid fa-cart-shopping', 'sort_order': 3},
    {'slug': 'decision-making', 'label': 'Decision-Making', 'icon': 'fa-solid fa-scale-balanced', 'sort_order': 4},
    {'slug': 'puzzle-problem-solving', 'label': 'Puzzle & Problem Solving', 'icon': 'fa-solid fa-puzzle-piece', 'sort_order': 5},
    {'slug': 'style-templates', 'label': 'Custom Templates', 'icon': 'fa-solid fa-palette', 'sort_order': 6},
]

DEFAULT_APP_CATEGORIES = {
    'apps_investment': 'decision-making',
    'apps_donation_with_rank': 'decision-making',
    'apps_transcription_continuous': 'real-effort-task',
    'apps_transcription_exact': 'real-effort-task',
    'apps_count_word': 'real-effort-task',
    'apps_slot_machine': 'real-effort-task',
    'apps_algebraic': 'real-effort-task',
    'apps_decoding': 'real-effort-task',
    'apps_shop_apps': 'shopping-simulation',
    'templates_style': 'style-templates',
}

INITIAL_SEED = [
    {
        'app_name': 'apps_algebraic',
        'status': 'development-complete',
        'category': 'real-effort-task',
        'patches': [
            {
                'patch_date': 'October 15, 2026',
                'title': 'Development Started',
                'notes': 'Initial development of the RET Basic Algebraic application. Features and functionality may change during development.',
                'status': 'development-complete',
            },
            {
                'patch_date': 'October 21, 2026',
                'title': 'Development Completed',
                'notes': 'RET Basic Algebraic development has been completed.',
                'status': 'development-complete',
            },
        ],
    },
    {
        'app_name': 'poor_assistance',
        'status': 'integration-complete',
        'category': 'research-experiment',
        'patches': [
            {
                'patch_date': 'October 19, 2026',
                'title': 'Integration in-queue',
                'notes': 'Initial real experiment integration of Poor Assistance. Integration process in-queue.',
                'status': 'integration-complete',
            },
            {
                'patch_date': 'October 23, 2026',
                'title': 'Integration started',
                'notes': 'Initial real experiment integration of Poor Assistance. Features and functionality may change during integration.',
                'status': 'integration-complete',
            },
            {
                'patch_date': 'October 23, 2026',
                'title': 'Integration completed',
                'notes': 'Poor Assistance experiment integration has been completed.',
                'status': 'integration-complete',
            },
        ],
    },
    {
        'app_name': 'moral_environments',
        'status': 'integration-complete',
        'category': 'research-experiment',
        'patches': [
            {
                'patch_date': 'October 19, 2026',
                'title': 'Integration in-queue',
                'notes': 'Initial real experiment integration of Moral Environments. Integration process in-queue.',
                'status': 'integration-complete',
            },
            {
                'patch_date': 'October 23, 2026',
                'title': 'Integration started',
                'notes': 'Initial real experiment integration of Moral Environments. Features and functionality may change during integration.',
                'status': 'integration-complete',
            },
            {
                'patch_date': 'October 23, 2026',
                'title': 'Integration completed',
                'notes': 'Moral Environments experiment integration has been completed.',
                'status': 'integration-complete',
            },
        ],
    },
    {
        'app_name': 'donation',
        'status': 'integration-process',
        'category': 'research-experiment',
        'patches': [
            {
                'patch_date': 'October 19, 2026',
                'title': 'Integration in-queue',
                'notes': 'Initial real experiment integration of Donation. Integration process in-queue.',
                'status': 'integration-process',
            },
        ],
    },
    {
        'app_name': 'digital_payment',
        'status': 'integration-process',
        'category': 'research-experiment',
        'patches': [
            {
                'patch_date': 'October 19, 2026',
                'title': 'Integration in-queue',
                'notes': 'Initial real experiment integration of Digital Payment. Integration process in-queue.',
                'status': 'integration-process',
            },
        ],
    },
    {
        'app_name': 'tax_evasion',
        'status': 'integration-process',
        'category': 'research-experiment',
        'patches': [
            {
                'patch_date': 'October 19, 2026',
                'title': 'Integration in-queue',
                'notes': 'Initial real experiment integration of Tax Evasion. Integration process in-queue.',
                'status': 'integration-process',
            },
        ],
    },
    {
        'app_name': 'alabama_project',
        'status': 'integration-process',
        'category': 'research-experiment',
        'patches': [
            {
                'patch_date': 'October 19, 2026',
                'title': 'Integration in-queue',
                'notes': 'Initial real experiment integration of Alabama Project. Integration process in-queue.',
                'status': 'integration-process',
            },
        ],
    },
    {
        'app_name': 'templates_style',
        'status': 'development-complete',
        'category': 'style-templates',
        'patches': [
            {
                'patch_date': 'October 19, 2026',
                'title': 'Development in-queue',
                'notes': 'Initial development of Custom Templates. Features and functionality may change during development.',
                'status': 'development-complete',
            },
            {
                'patch_date': 'October 21, 2026',
                'title': 'Development Completed',
                'notes': 'Custom Templates development has been completed.',
                'status': 'development-complete',
            },
        ],
    },
]

_INITIALIZED = False


def slugify_category(text: str) -> str:
    slug = re.sub(r'[^a-z0-9]+', '-', str(text or '').strip().lower()).strip('-')
    return slug[:60]


def default_category_for_app(app_name: str) -> str:
    return DEFAULT_APP_CATEGORIES.get(app_name, 'research-experiment')


def _is_postgres():
    url = os.environ.get('DATABASE_URL', '')
    return url.startswith('postgres://') or url.startswith('postgresql://')


def _get_sqlite_path():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, 'db.sqlite3')


def _get_connection():
    if _is_postgres():
        if psycopg2 is None:
            raise RuntimeError('psycopg2 is required for PostgreSQL DATABASE_URL')
        return psycopg2.connect(os.environ['DATABASE_URL']), 'postgres'
    conn = sqlite3.connect(_get_sqlite_path())
    conn.row_factory = sqlite3.Row
    return conn, 'sqlite'


def _ph(backend):
    return '%s' if backend == 'postgres' else '?'


def _now_iso():
    return datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')


def init_db():
    """Ensure tables and columns exist and seed initial data if empty."""
    global _INITIALIZED
    if _INITIALIZED:
        return

    conn, backend = _get_connection()
    try:
        cur = conn.cursor()
        p = _ph(backend)
        if backend == 'postgres':
            cur.execute("""
                CREATE TABLE IF NOT EXISTS dasw_app_status (
                    app_name VARCHAR(120) PRIMARY KEY,
                    status VARCHAR(60) NOT NULL DEFAULT '',
                    category VARCHAR(80) NOT NULL DEFAULT '',
                    updated_at VARCHAR(40) NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS dasw_app_patches (
                    id SERIAL PRIMARY KEY,
                    app_name VARCHAR(120) NOT NULL,
                    patch_date VARCHAR(80) NOT NULL,
                    title VARCHAR(200) NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    status VARCHAR(60) NOT NULL DEFAULT '',
                    created_at VARCHAR(40) NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS dasw_app_categories (
                    slug VARCHAR(80) PRIMARY KEY,
                    label VARCHAR(120) NOT NULL,
                    icon VARCHAR(80) NOT NULL DEFAULT 'fa-solid fa-folder',
                    sort_order INTEGER NOT NULL DEFAULT 100
                )
            """)
            # Auto-migrate existing tables missing the category column
            cur.execute("""
                SELECT column_name FROM information_schema.columns
                WHERE table_name = 'dasw_app_status' AND column_name = 'category'
            """)
            if not cur.fetchone():
                cur.execute("ALTER TABLE dasw_app_status ADD COLUMN category VARCHAR(80) NOT NULL DEFAULT ''")
        else:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS dasw_app_status (
                    app_name TEXT PRIMARY KEY,
                    status TEXT NOT NULL DEFAULT '',
                    category TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS dasw_app_patches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    app_name TEXT NOT NULL,
                    patch_date TEXT NOT NULL,
                    title TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS dasw_app_categories (
                    slug TEXT PRIMARY KEY,
                    label TEXT NOT NULL,
                    icon TEXT NOT NULL DEFAULT 'fa-solid fa-folder',
                    sort_order INTEGER NOT NULL DEFAULT 100
                )
            """)
            # Auto-migrate existing tables missing the category column
            cur.execute("PRAGMA table_info(dasw_app_status)")
            cols = {row[1] for row in cur.fetchall()}
            if 'category' not in cols:
                cur.execute("ALTER TABLE dasw_app_status ADD COLUMN category TEXT NOT NULL DEFAULT ''")

        # Seed default categories if table is empty
        cur.execute("SELECT COUNT(*) FROM dasw_app_categories")
        if cur.fetchone()[0] == 0:
            for cat in DEFAULT_CATEGORIES:
                cur.execute(
                    f"""INSERT INTO dasw_app_categories (slug, label, icon, sort_order)
                        VALUES ({p}, {p}, {p}, {p})""",
                    (cat['slug'], cat['label'], cat['icon'], cat['sort_order']),
                )

        # Seed initial statuses if table is empty
        cur.execute("SELECT COUNT(*) FROM dasw_app_status")
        if cur.fetchone()[0] == 0:
            now = _now_iso()
            for item in INITIAL_SEED:
                cur.execute(
                    f"""INSERT INTO dasw_app_status (app_name, status, category, updated_at)
                        VALUES ({p}, {p}, {p}, {p})""",
                    (item['app_name'], item['status'], item['category'], now),
                )
                for patch in item['patches']:
                    cur.execute(
                        f"""INSERT INTO dasw_app_patches
                            (app_name, patch_date, title, notes, status, created_at)
                            VALUES ({p}, {p}, {p}, {p}, {p}, {p})""",
                        (
                            item['app_name'],
                            patch['patch_date'],
                            patch['title'],
                            patch['notes'],
                            patch['status'],
                            now,
                        ),
                    )
        else:
            # Backfill empty category values on existing rows
            cur.execute("SELECT app_name, category FROM dasw_app_status")
            for row in cur.fetchall():
                app_name = row[0]
                cat = (row[1] or '').strip()
                if not cat:
                    cur.execute(
                        f"UPDATE dasw_app_status SET category = {p} WHERE app_name = {p}",
                        (default_category_for_app(app_name), app_name),
                    )

        conn.commit()
        _INITIALIZED = True
    finally:
        conn.close()


def get_all_categories():
    init_db()
    conn, backend = _get_connection()
    try:
        if backend == 'postgres':
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        else:
            cur = conn.cursor()

        cur.execute(
            "SELECT slug, label, icon, sort_order "
            "FROM dasw_app_categories ORDER BY sort_order ASC, label ASC"
        )
        return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()


def upsert_category(slug: str, label: str, icon: str = 'fa-solid fa-folder', sort_order=None):
    init_db()
    clean_slug = slugify_category(slug or label)
    clean_label = str(label or '').strip()
    clean_icon = str(icon or '').strip() or 'fa-solid fa-folder'

    if not clean_slug or clean_slug == 'all':
        raise ValueError('Slug kategori tidak valid atau memakai nama terlarang ("all").')
    if not clean_label:
        raise ValueError('Nama kategori wajib diisi.')

    conn, backend = _get_connection()
    try:
        cur = conn.cursor()
        p = _ph(backend)
        if sort_order is None or str(sort_order).strip() == '':
            cur.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 FROM dasw_app_categories")
            order_val = int(cur.fetchone()[0])
        else:
            order_val = int(sort_order)

        if backend == 'postgres':
            cur.execute(
                f"""INSERT INTO dasw_app_categories (slug, label, icon, sort_order)
                    VALUES ({p}, {p}, {p}, {p})
                    ON CONFLICT (slug)
                    DO UPDATE SET label = EXCLUDED.label, icon = EXCLUDED.icon, sort_order = EXCLUDED.sort_order""",
                (clean_slug, clean_label, clean_icon, order_val),
            )
        else:
            cur.execute(
                f"""INSERT INTO dasw_app_categories (slug, label, icon, sort_order)
                    VALUES ({p}, {p}, {p}, {p})
                    ON CONFLICT(slug)
                    DO UPDATE SET label = excluded.label, icon = excluded.icon, sort_order = excluded.sort_order""",
                (clean_slug, clean_label, clean_icon, order_val),
            )
        conn.commit()
        return clean_slug
    finally:
        conn.close()


def delete_category(slug: str):
    init_db()
    clean_slug = str(slug or '').strip()
    conn, backend = _get_connection()
    try:
        cur = conn.cursor()
        p = _ph(backend)
        cur.execute(f"DELETE FROM dasw_app_categories WHERE slug = {p}", (clean_slug,))
        deleted = cur.rowcount > 0
        if deleted:
            # Clear deleted category reference from apps so nothing points to a missing slug
            cur.execute(
                f"UPDATE dasw_app_status SET category = '' WHERE category = {p}",
                (clean_slug,),
            )
        conn.commit()
        return deleted
    finally:
        conn.close()


def get_all_statuses():
    init_db()
    conn, backend = _get_connection()
    try:
        if backend == 'postgres':
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        else:
            cur = conn.cursor()

        cur.execute("SELECT app_name, status, category, updated_at FROM dasw_app_status")
        status_rows = cur.fetchall()

        result = {}
        for row in status_rows:
            d = dict(row)
            result[d['app_name']] = {
                'status': d['status'],
                'category': d.get('category') or '',
                'updated_at': d['updated_at'],
                'patches': [],
            }

        cur.execute(
            "SELECT id, app_name, patch_date, title, notes, status, created_at "
            "FROM dasw_app_patches ORDER BY id ASC"
        )
        for row in cur.fetchall():
            d = dict(row)
            app = d['app_name']
            if app not in result:
                result[app] = {
                    'status': '',
                    'category': default_category_for_app(app),
                    'updated_at': d['created_at'],
                    'patches': [],
                }
            result[app]['patches'].append({
                'id': d['id'],
                'patch_date': d['patch_date'],
                'title': d['title'],
                'notes': d['notes'],
                'status': d['status'],
                'created_at': d['created_at'],
            })

        return result
    finally:
        conn.close()


def upsert_app_status(app_name, status, patch_title='', patch_date='', patch_notes='', category=None):
    init_db()
    if status not in STATUS_LABELS:
        raise ValueError(f'Invalid status: {status}')

    conn, backend = _get_connection()
    try:
        cur = conn.cursor()
        p = _ph(backend)
        now = _now_iso()

        if category is None:
            cur.execute(
                f"SELECT category FROM dasw_app_status WHERE app_name = {p}",
                (app_name,),
            )
            existing = cur.fetchone()
            cat_val = existing[0] if existing and existing[0] is not None else default_category_for_app(app_name)
        else:
            cat_val = str(category).strip()

        if backend == 'postgres':
            cur.execute(
                f"""INSERT INTO dasw_app_status (app_name, status, category, updated_at)
                    VALUES ({p}, {p}, {p}, {p})
                    ON CONFLICT (app_name)
                    DO UPDATE SET status = EXCLUDED.status, category = EXCLUDED.category, updated_at = EXCLUDED.updated_at""",
                (app_name, status, cat_val, now),
            )
        else:
            cur.execute(
                f"""INSERT INTO dasw_app_status (app_name, status, category, updated_at)
                    VALUES ({p}, {p}, {p}, {p})
                    ON CONFLICT(app_name)
                    DO UPDATE SET status = excluded.status, category = excluded.category, updated_at = excluded.updated_at""",
                (app_name, status, cat_val, now),
            )

        if patch_title.strip():
            date_val = patch_date.strip() or datetime.now().strftime('%B %d, %Y')
            cur.execute(
                f"""INSERT INTO dasw_app_patches
                    (app_name, patch_date, title, notes, status, created_at)
                    VALUES ({p}, {p}, {p}, {p}, {p}, {p})""",
                (app_name, date_val, patch_title.strip(), patch_notes.strip(), status, now),
            )

        conn.commit()
    finally:
        conn.close()


def delete_patch(patch_id):
    init_db()
    conn, backend = _get_connection()
    try:
        cur = conn.cursor()
        p = _ph(backend)
        cur.execute(f"DELETE FROM dasw_app_patches WHERE id = {p}", (int(patch_id),))
        deleted = cur.rowcount > 0
        conn.commit()
        return deleted
    finally:
        conn.close()
