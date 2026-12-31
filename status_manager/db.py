import os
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

INITIAL_SEED = [
    {
        'app_name': 'apps_algebraic',
        'status': 'development-complete',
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
    """Ensure tables exist and seed initial data if empty."""
    global _INITIALIZED
    if _INITIALIZED:
        return

    conn, backend = _get_connection()
    try:
        cur = conn.cursor()
        if backend == 'postgres':
            cur.execute("""
                CREATE TABLE IF NOT EXISTS dasw_app_status (
                    app_name VARCHAR(120) PRIMARY KEY,
                    status VARCHAR(60) NOT NULL DEFAULT '',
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
        else:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS dasw_app_status (
                    app_name TEXT PRIMARY KEY,
                    status TEXT NOT NULL DEFAULT '',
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

        cur.execute("SELECT COUNT(*) FROM dasw_app_status")
        count = cur.fetchone()[0]
        if count == 0:
            p = _ph(backend)
            now = _now_iso()
            for item in INITIAL_SEED:
                cur.execute(
                    f"INSERT INTO dasw_app_status (app_name, status, updated_at) VALUES ({p}, {p}, {p})",
                    (item['app_name'], item['status'], now),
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
        conn.commit()
        _INITIALIZED = True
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

        cur.execute("SELECT app_name, status, updated_at FROM dasw_app_status")
        status_rows = cur.fetchall()

        result = {}
        for row in status_rows:
            d = dict(row)
            result[d['app_name']] = {
                'status': d['status'],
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
                result[app] = {'status': '', 'updated_at': d['created_at'], 'patches': []}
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


def upsert_app_status(app_name, status, patch_title='', patch_date='', patch_notes=''):
    init_db()
    if status not in STATUS_LABELS:
        raise ValueError(f'Invalid status: {status}')

    conn, backend = _get_connection()
    try:
        cur = conn.cursor()
        p = _ph(backend)
        now = _now_iso()

        if backend == 'postgres':
            cur.execute(
                f"""INSERT INTO dasw_app_status (app_name, status, updated_at)
                    VALUES ({p}, {p}, {p})
                    ON CONFLICT (app_name)
                    DO UPDATE SET status = EXCLUDED.status, updated_at = EXCLUDED.updated_at""",
                (app_name, status, now),
            )
        else:
            cur.execute(
                f"""INSERT INTO dasw_app_status (app_name, status, updated_at)
                    VALUES ({p}, {p}, {p})
                    ON CONFLICT(app_name)
                    DO UPDATE SET status = excluded.status, updated_at = excluded.updated_at""",
                (app_name, status, now),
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
