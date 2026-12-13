from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from reviews.views import reviews_queryset

from .models import ReviewReport


class ReviewReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReviewReport
        fields = ["id", "review", "reason", "note", "status", "created_at"]
        read_only_fields = ["id", "review", "status", "created_at"]

    def validate(self, attrs):
        attrs["note"] = attrs.get("note", "").strip()
        if attrs["reason"] == "other" and not attrs["note"]:
            raise serializers.ValidationError(
                {"note": "'Diğer' seçildiğinde kısa bir açıklama yaz."}
            )
        return attrs


class ReportReasonsView(APIView):
    """GET /api/reviews/report-reasons/ — şikâyet sebepleri (form için)."""

    def get(self, request):
        return Response([
            {"key": key, "label": label} for key, label in ReviewReport.REASON_CHOICES
        ])


class ReviewReportView(APIView):
    """POST /api/reviews/<id>/report/ — yorumu şikâyet et (giriş ister)."""

    def post(self, request, pk):
        review = get_object_or_404(reviews_queryset(), pk=pk)
        if review.user_id == request.user.id:
            return Response({"detail": "Kendi yorumunu şikâyet edemezsin."},
                            status=status.HTTP_400_BAD_REQUEST)
        if ReviewReport.objects.filter(review=review, reporter=request.user).exists():
            return Response({"detail": "Bu yorumu zaten şikâyet ettin."},
                            status=status.HTTP_400_BAD_REQUEST)

        serializer = ReviewReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(review=review, reporter=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
