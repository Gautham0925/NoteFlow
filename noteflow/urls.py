from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from accounts.views import mark_notifications_read

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("notes.urls")),
    path("accounts/", include("accounts.urls")),
    path("accounts/", include("django.contrib.auth.urls")),
    path("notifications/mark-read/", mark_notifications_read, name="mark_notifications_read"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
