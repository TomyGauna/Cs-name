from django.urls import path
from . import views

urlpatterns = [
    path("api/maps/", views.MapListView.as_view(), name="map-list"),
    path("api/maps/<str:map_name>/positions/", views.MapPositionsView.as_view(), name="map-positions"),
    path("api/positions/<str:position_id>/callouts/", views.SuggestCalloutView.as_view(), name="suggest-callout"),
    path("api/callouts/<int:callout_id>/vote/", views.VoteView.as_view(), name="vote"),
]
