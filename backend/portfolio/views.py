from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from trading.models import Transaction

from .serializers import TransactionSerializer
from .services import get_performance, get_portfolio_summary


class PortfolioView(APIView):
    def get(self, request):
        return Response(get_portfolio_summary(request.user.account))


class PortfolioPerformanceView(APIView):
    def get(self, request):
        range_name = request.query_params.get("range", "1D").upper()
        try:
            performance = get_performance(request.user.account, range_name)
        except ValueError as exc:
            raise ValidationError({"range": str(exc)}) from exc
        return Response(performance)


class TransactionListView(generics.ListAPIView):
    serializer_class = TransactionSerializer

    def get_queryset(self):
        return Transaction.objects.filter(
            account=self.request.user.account
        ).select_related("asset")
