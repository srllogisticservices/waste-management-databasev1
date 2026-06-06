from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404


FRONTEND_ROOT = Path(settings.BASE_DIR).parent / 'frontend'


def _safe_frontend_path(relative_path: str) -> Path:
    target = (FRONTEND_ROOT / relative_path).resolve()
    if FRONTEND_ROOT.resolve() not in target.parents and target != FRONTEND_ROOT.resolve():
        raise Http404()
    return target


def serve_portal_css(_request, asset_path):
    return _serve_frontend_file(f'css/{asset_path}')


def serve_portal_js(_request, asset_path):
    return _serve_frontend_file(f'js/{asset_path}')


def serve_portal_images(_request, asset_path):
    return _serve_frontend_file(f'images/{asset_path}')


def _serve_frontend_file(relative_path: str):
    file_path = _safe_frontend_path(relative_path)
    if not file_path.is_file():
        raise Http404()
    return FileResponse(open(file_path, 'rb'))


def serve_portal_index(_request):
    index_file = FRONTEND_ROOT / 'index.html'
    if not index_file.is_file():
        raise Http404('Portal UI not found. Check frontend/index.html exists.')
    return FileResponse(open(index_file, 'rb'), content_type='text/html; charset=utf-8')
