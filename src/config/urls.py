from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views import defaults as default_views
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.documents import views as documents
from apps.search import views as search

# API URLS
urlpatterns = [
    path("", documents.index, name="index"),
    path("documents/upload/", documents.upload, name="document-upload"),
    path("documents/<int:pk>/delete/", documents.delete, name="document-delete"),
    path("api/documents/", documents.document_list, name="document-list"),
    path("api/search/", search.search, name="search"),
    # Kichik ichki ilova uchun nginx o'rniga yuklangan PDF'larni Django'ning o'zi beradi
    re_path(r"^media/(?P<path>docs/.+)$", documents.media, name="document-media"),
    path("admin/panel/", admin.site.urls),
    path("api/v1/", include("apps.v1"), name="base"),
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="api-schema"),
        name="api-docs",
    ),
    # Error views
    path(
        "400/",
        default_views.bad_request,
        kwargs={"exception": Exception("Bad Request!")},
    ),
    path(
        "403/",
        default_views.permission_denied,
        kwargs={"exception": Exception("Permission Denied")},
    ),
    path(
        "404/",
        default_views.page_not_found,
        kwargs={"exception": Exception("Page not Found")},
    ),
    path("500/", default_views.server_error),
]

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.DEBUG:
    # This allows the error pages to be debugged during development, just visit
    # these url in browser to see how these error pages look like.
    urlpatterns += [
        path("__debug__/", include("debug_toolbar.urls")),
    ]
