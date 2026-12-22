from django.urls import path

from .views import BodyCompositionDetailView, BodyCompositionExtractView, BodyCompositionListCreateView

urlpatterns = [
    path("", BodyCompositionListCreateView.as_view(), name="body-composition-list"),
    path("extract/", BodyCompositionExtractView.as_view(), name="body-composition-extract"),
    path("<int:pk>/", BodyCompositionDetailView.as_view(), name="body-composition-detail"),
]
