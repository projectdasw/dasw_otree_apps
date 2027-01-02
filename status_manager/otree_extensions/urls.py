from starlette.responses import JSONResponse
from starlette.routing import Route

from status_manager.auth import get_authenticated_user, is_auth_configured
from status_manager.db import (
    STATUS_LABELS,
    delete_category,
    delete_patch,
    get_all_categories,
    get_all_statuses,
    upsert_app_status,
    upsert_category,
)
from status_manager.views import dashboard_page, login_page, logout_view


def _require_admin_session(request):
    if not is_auth_configured():
        return False, JSONResponse(
            {
                'ok': False,
                'error': 'DASW_ADMIN_USERNAME dan DASW_ADMIN_PASSWORD belum diatur di environment (.env) server.',
            },
            status_code=503,
        )
    user = get_authenticated_user(request)
    if not user:
        return False, JSONResponse(
            {'ok': False, 'error': 'Silakan login terlebih dahulu di /status-admin/login.'},
            status_code=401,
        )
    return True, None


async def api_get_statuses(request):
    try:
        return JSONResponse({
            'ok': True,
            'data': get_all_statuses(),
            'labels': STATUS_LABELS,
            'categories': get_all_categories(),
        })
    except Exception as exc:
        return JSONResponse({'ok': False, 'error': str(exc)}, status_code=500)


async def api_update_status(request):
    ok, err_response = _require_admin_session(request)
    if not ok:
        return err_response

    try:
        body = await request.json()
    except Exception:
        return JSONResponse({'ok': False, 'error': 'Payload JSON tidak valid.'}, status_code=400)

    app_name = str(body.get('app_name', '')).strip()
    status = str(body.get('status', '')).strip()
    category = body.get('category', None)
    patch_title = str(body.get('patch_title', '')).strip()
    patch_date = str(body.get('patch_date', '')).strip()
    patch_notes = str(body.get('patch_notes', '')).strip()

    if not app_name:
        return JSONResponse({'ok': False, 'error': 'app_name wajib diisi.'}, status_code=400)
    if status not in STATUS_LABELS:
        return JSONResponse({'ok': False, 'error': f'Status tidak valid: {status}'}, status_code=400)
    if category is not None:
        category = str(category).strip()
        if category:
            valid_slugs = {c['slug'] for c in get_all_categories()}
            if category not in valid_slugs:
                return JSONResponse({'ok': False, 'error': f'Kategori tidak ditemukan: {category}'}, status_code=400)

    try:
        upsert_app_status(
            app_name=app_name,
            status=status,
            patch_title=patch_title,
            patch_date=patch_date,
            patch_notes=patch_notes,
            category=category,
        )
        return JSONResponse({
            'ok': True,
            'data': get_all_statuses(),
            'categories': get_all_categories(),
        })
    except Exception as exc:
        return JSONResponse({'ok': False, 'error': str(exc)}, status_code=500)


async def api_delete_patch(request):
    ok, err_response = _require_admin_session(request)
    if not ok:
        return err_response

    patch_id = request.path_params.get('patch_id')
    try:
        deleted = delete_patch(patch_id)
        if not deleted:
            return JSONResponse({'ok': False, 'error': 'Patch tidak ditemukan.'}, status_code=404)
        return JSONResponse({
            'ok': True,
            'data': get_all_statuses(),
            'categories': get_all_categories(),
        })
    except Exception as exc:
        return JSONResponse({'ok': False, 'error': str(exc)}, status_code=500)


async def api_upsert_category(request):
    ok, err_response = _require_admin_session(request)
    if not ok:
        return err_response

    try:
        body = await request.json()
    except Exception:
        return JSONResponse({'ok': False, 'error': 'Payload JSON tidak valid.'}, status_code=400)

    slug = str(body.get('slug', '')).strip()
    label = str(body.get('label', '')).strip()
    icon = str(body.get('icon', 'fa-solid fa-folder')).strip()
    sort_order = body.get('sort_order', None)

    try:
        saved_slug = upsert_category(slug=slug, label=label, icon=icon, sort_order=sort_order)
        return JSONResponse({
            'ok': True,
            'slug': saved_slug,
            'categories': get_all_categories(),
            'data': get_all_statuses(),
        })
    except ValueError as exc:
        return JSONResponse({'ok': False, 'error': str(exc)}, status_code=400)
    except Exception as exc:
        return JSONResponse({'ok': False, 'error': str(exc)}, status_code=500)


async def api_delete_category(request):
    ok, err_response = _require_admin_session(request)
    if not ok:
        return err_response

    slug = request.path_params.get('slug', '')
    try:
        deleted = delete_category(slug)
        if not deleted:
            return JSONResponse({'ok': False, 'error': 'Kategori tidak ditemukan.'}, status_code=404)
        return JSONResponse({
            'ok': True,
            'categories': get_all_categories(),
            'data': get_all_statuses(),
        })
    except Exception as exc:
        return JSONResponse({'ok': False, 'error': str(exc)}, status_code=500)


url_patterns = [
    Route('/status-admin/login', endpoint=login_page, methods=['GET', 'POST']),
    Route('/status-admin/logout', endpoint=logout_view, methods=['GET', 'POST']),
    Route('/status-admin', endpoint=dashboard_page, methods=['GET']),
    Route('/api/app-status', endpoint=api_get_statuses, methods=['GET']),
    Route('/api/app-status', endpoint=api_update_status, methods=['POST']),
    Route('/api/app-status/patch/{patch_id:int}', endpoint=api_delete_patch, methods=['DELETE']),
    Route('/api/app-categories', endpoint=api_upsert_category, methods=['POST']),
    Route('/api/app-categories/{slug}', endpoint=api_delete_category, methods=['DELETE']),
]
