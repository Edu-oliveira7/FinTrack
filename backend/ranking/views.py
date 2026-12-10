from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RankingEntrySerializer
from .services import get_ranking


class RankingView(APIView):
    def get(self, request):
        period = request.query_params.get("period", "overall").lower()
        try:
            ranking = get_ranking(period)
        except ValueError as exc:
            raise ValidationError({"period": str(exc)}) from exc
        return Response(RankingEntrySerializer(ranking, many=True).data)
