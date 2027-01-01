import os
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings')

import otree.urls
from status_manager.otree_extensions.urls import url_patterns

_original_get_urlpatterns = otree.urls.get_urlpatterns


def _dasw_get_urlpatterns():
    return list(url_patterns) + _original_get_urlpatterns()


otree.urls.get_urlpatterns = _dasw_get_urlpatterns
otree.urls.routes = _dasw_get_urlpatterns()

if __name__ == '__main__':
    from otree.main import execute_from_command_line

    execute_from_command_line(sys.argv)
