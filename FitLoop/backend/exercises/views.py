from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import Exercise
from .selectors import filter_exercises
from .serializers import ExerciseDetailSerializer, ExerciseSummarySerializer


class ExerciseListView(generics.ListAPIView):
    serializer_class = ExerciseSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return filter_exercises(Exercise.objects.filter(is_active=True), self.request.query_params)


class ExerciseDetailView(generics.RetrieveAPIView):
    queryset = Exercise.objects.filter(is_active=True)
    serializer_class = ExerciseDetailSerializer
    permission_classes = [IsAuthenticated]
