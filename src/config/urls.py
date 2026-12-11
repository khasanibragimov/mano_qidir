from django.urls import path, re_path

from apps.documents import views as documents
from apps.search import views as search

urlpatterns = [
    path("", documents.index, name="index"),
    path("documents/upload/", documents.upload, name="document-upload"),
    path("documents/<int:pk>/delete/", documents.delete, name="document-delete"),
    path("api/documents/", documents.document_list, name="document-list"),
    path("api/search/", search.search, name="search"),
    # Kichik ichki ilova uchun nginx o'rniga yuklangan PDF'larni Django'ning o'zi beradi
    re_path(r"^media/(?P<path>docs/.+)$", documents.media, name="document-media"),
]
