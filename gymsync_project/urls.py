from django.conf import settings
from django.contrib import admin
from django.urls import path, include, re_path
from django.views.generic import RedirectView
from django.views.static import serve


def serve_media(request, path):
    return serve(request, path, document_root=settings.MEDIA_ROOT)


urlpatterns = [
    path('admin/', admin.site.urls),
    path('payments/', include('payments.urls')),
    path('coaching/', include('coaching.urls')),
    path('', RedirectView.as_view(pattern_name='login', permanent=False)),
    path('', include('accounts.urls')),
    re_path(r'^media/(?P<path>.*)$', serve_media),
]