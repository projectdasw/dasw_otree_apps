import os
import sys
from pathlib import Path


def _load_dotenv():
    """Load key=value pairs from .env into os.environ without overriding existing vars."""
    env_path = Path(__file__).resolve().parent / '.env'
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


_load_dotenv()
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings')

import otree
import otree.urls
import otree.views.admin as admin_views
from status_manager.otree_extensions.urls import url_patterns

_original_get_urlpatterns = otree.urls.get_urlpatterns


def _dasw_get_urlpatterns():
    return list(url_patterns) + _original_get_urlpatterns()


otree.urls.get_urlpatterns = _dasw_get_urlpatterns
otree.urls.routes = _dasw_get_urlpatterns()

# Inject installed oTree version into ServerCheck context (removed in oTree 6.0.25)
_original_server_check_context = admin_views.ServerCheck.get_context_data


def _dasw_server_check_context(self, **kwargs):
    ctx = _original_server_check_context(self, **kwargs)
    ctx['otree_version'] = otree.__version__
    return ctx


admin_views.ServerCheck.get_context_data = _dasw_server_check_context


def _patch_devserver_reloader():
    """Ensure `otree devserver` spawns child processes through run_otree.py instead of bare `otree`."""
    import otree.cli.devserver as devserver_mod

    _original_popen = devserver_mod.Popen
    script_path = str(Path(__file__).resolve())

    def _patched_popen(args, *popen_args, **popen_kwargs):
        if isinstance(args, (list, tuple)) and len(args) >= 1 and args[0] == 'otree':
            args = [sys.executable, script_path, *args[1:]]
        return _original_popen(args, *popen_args, **popen_kwargs)

    devserver_mod.Popen = _patched_popen


if __name__ == '__main__':
    _patch_devserver_reloader()
    from otree.main import execute_from_command_line

    execute_from_command_line(sys.argv)
