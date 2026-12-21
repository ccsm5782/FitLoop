from django.db.models import Q
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import Exercise
from .serializers import ExerciseDetailSerializer, ExerciseSummarySerializer


class ExerciseListView(generics.ListAPIView):
    serializer_class = ExerciseSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Exercise.objects.filter(is_active=True)
        search = self.request.query_params.get("search", "").strip()
        muscle = self.request.query_params.get("muscle", "").strip()
        equipment = self.request.query_params.get("equipment", "").strip()
        level = self.request.query_params.get("level", "").strip()

        if search:
            queryset = queryset.filter(
                Q(name_en__icontains=search)
                | Q(name_ko__icontains=search)
                | Q(external_id__icontains=search)
            )
        if muscle:
            queryset = queryset.filter(primary_muscles__icontains=muscle)
        if equipment:
            queryset = queryset.filter(equipment__iexact=equipment)
        if level:
            queryset = queryset.filter(level__iexact=level)
        return queryset


class ExerciseDetailView(generics.RetrieveAPIView):
    queryset = Exercise.objects.filter(is_active=True)
    serializer_class = ExerciseDetailSerializer
    permission_classes = [IsAuthenticated]
