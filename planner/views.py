from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from planner.exceptions import PlannerError
from planner.serializers import TripPlanSerializer, TripQuerySerializer
from planner.services.trip_planner import plan_trip


class RoutePlanView(APIView):
    def get(self, request):
        query = TripQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)

        try:
            trip = plan_trip(query.validated_data["start"], query.validated_data["finish"])
        except PlannerError as exc:
            return Response({"detail": str(exc)}, status=exc.status_code)

        return Response(TripPlanSerializer(trip).data, status=status.HTTP_200_OK)
