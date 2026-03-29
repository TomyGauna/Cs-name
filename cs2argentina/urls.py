from django.contrib import admin
from django.urls import path, include
from maps.views import FrontendView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("maps.urls")),
    path("", FrontendView.as_view(), name="frontend"),
]
