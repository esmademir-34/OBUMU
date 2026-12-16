"""POST /api/feedback/ — "Sorun bildir" formu.

Giriş gerekmez. Token gelirse bildirim o kullanıcıya bağlanır. Oran sınırı
(varsayılan 5/saat, THROTTLE_FEEDBACK_RATE) kötüye kullanımı engeller.
"""
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .serializers import FeedbackSerializer


class FeedbackCreateView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "feedback"

    def post(self, request):
        serializer = FeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user if request.user.is_authenticated else None
        serializer.save(user=user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
