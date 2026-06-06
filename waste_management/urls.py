from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from config.portal_views import (
    serve_portal_css,
    serve_portal_images,
    serve_portal_index,
    serve_portal_js,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
    path('', serve_portal_index, name='portal_home'),
    path('css/<path:asset_path>', serve_portal_css, name='portal_css'),
    path('js/<path:asset_path>', serve_portal_js, name='portal_js'),
    path('images/<path:asset_path>', serve_portal_images, name='portal_images'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
