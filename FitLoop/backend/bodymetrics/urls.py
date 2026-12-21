from django.urls import path

from .views import BodyCompositionExtractView, BodyCompositionListCreateView

urlpatterns = [
    path("", BodyCompositionListCreateView.as_view(), name="body-composition-list"),
    path("extract/", BodyCompositionExtractView.as_view(), name="body-composition-extract"),
]
