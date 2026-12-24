from urllib.parse import urlencode

from django.shortcuts import render
from django.urls import reverse
from django.views import View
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

        map_url = request.build_absolute_uri(f"{reverse('route-map')}?{urlencode(query.validated_data)}")
        return Response({**TripPlanSerializer(trip).data, "map_url": map_url})


class RouteMapView(View):
    template_name = "planner/route_map.html"

    def get(self, request):
        query = TripQuerySerializer(data=request.GET)
        if not query.is_valid():
            return render(request, self.template_name, status=400 if request.GET else 200)

        try:
            trip = plan_trip(query.validated_data["start"], query.validated_data["finish"])
        except PlannerError as exc:
            return render(request, self.template_name, {"error": str(exc)}, status=exc.status_code)

        return render(request, self.template_name, {"trip": TripPlanSerializer(trip).data})
