from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Order
from .serializers import OrderCreateSerializer, OrderSerializer
from .services import (
    cancel_order,
    execute_market_order,
    place_limit_order,
)


class OrderListCreateView(generics.ListCreateAPIView):
    serializer_class = OrderSerializer

    def get_queryset(self):
        queryset = Order.objects.filter(account=self.request.user.account).select_related(
            "asset"
        )
        order_status = self.request.query_params.get("status")
        if order_status:
            queryset = queryset.filter(status=order_status.upper())
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if data["order_type"] == Order.OrderType.LIMIT:
            order = place_limit_order(
                account_id=request.user.account.pk,
                asset_ticker=data["asset"].ticker,
                side=data["side"],
                quantity=data["quantity"],
                limit_price=data["limit_price"],
            )
        else:
            order = execute_market_order(
                account_id=request.user.account.pk,
                asset_ticker=data["asset"].ticker,
                side=data["side"],
                quantity=data["quantity"],
            )
        if order.status == Order.Status.REJECTED:
            return Response(
                {
                    "detail": getattr(order, "rejection_message", "A ordem foi rejeitada."),
                    "order": OrderSerializer(order).data,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderCancelView(APIView):
    def post(self, request, pk):
        try:
            order = cancel_order(request.user.account.pk, pk)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Order.DoesNotExist:
            return Response({"detail": "Ordem não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        return Response(OrderSerializer(order).data)
