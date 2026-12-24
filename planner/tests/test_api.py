from decimal import Decimal
from unittest import mock

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from planner.exceptions import ExternalServiceError
from planner.models import FuelStation, Place
from planner.services.routing import Route
from planner.services.stations import clear_station_cache

ROUTE = Route(
    distance_miles=760.0,
    duration_seconds=11 * 3600,
    coordinates=[[-104.0 + step * 0.1, 40.0] for step in range(131)],
)


@override_settings(ALLOWED_HOSTS=["testserver"])
class RoutePlanApiTests(TestCase):
    def setUp(self):
        cache.clear()
        clear_station_cache()
        self.addCleanup(clear_station_cache)
        Place.objects.create(state="CO", name="Denver", search_key="denver", latitude=40.0, longitude=-104.0)
        Place.objects.create(state="NE", name="Omaha", search_key="omaha", latitude=40.0, longitude=-91.0)
        FuelStation.objects.create(
            opis_id=1,
            name="Prairie Fuel",
            address="I-80, EXIT 300",
            city="Kearney",
            state="NE",
            rack_id=1,
            retail_price=Decimal("3.250"),
            latitude=40.02,
            longitude=-97.5,
        )
        route_patcher = mock.patch("planner.services.trip_planner.fetch_route", return_value=ROUTE)
        self.fetch_route = route_patcher.start()
        self.addCleanup(route_patcher.stop)

        geocoder_patcher = mock.patch("planner.services.geocoding.requests.get")
        self.geocoder_get = geocoder_patcher.start()
        self.geocoder_get.return_value.json.return_value = []
        self.addCleanup(geocoder_patcher.stop)

    def get_plan(self, **params):
        return self.client.get(reverse("route-plan"), params)

    def test_returns_route_fuel_stops_and_total_cost(self):
        response = self.get_plan(start="Denver, CO", finish="Omaha, NE")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["start"]["label"], "Denver, CO")
        self.assertEqual(body["distance_miles"], 760.0)
        self.assertEqual(len(body["fuel_stops"]), 1)
        self.assertEqual(body["fuel_stops"][0]["name"], "Prairie Fuel")
        self.assertAlmostEqual(body["total_gallons_purchased"], 26.0, delta=0.5)
        self.assertAlmostEqual(body["total_fuel_cost"], 26.0 * 3.25, delta=1.5)
        self.assertEqual(body["route"]["type"], "LineString")

    def test_repeated_requests_call_routing_service_once(self):
        self.get_plan(start="Denver, CO", finish="Omaha, NE")
        self.get_plan(start="denver,  co", finish="omaha, ne")

        self.fetch_route.assert_called_once()

    def test_missing_parameters_are_rejected(self):
        response = self.get_plan(start="Denver, CO")

        self.assertEqual(response.status_code, 400)
        self.assertIn("finish", response.json())

    def test_location_outside_usa_is_rejected(self):
        response = self.get_plan(start="51.05,-114.07", finish="Omaha, NE")

        self.assertEqual(response.status_code, 400)

    def test_external_service_failure_returns_bad_gateway(self):
        self.fetch_route.side_effect = ExternalServiceError("Routing service is unavailable.")

        response = self.get_plan(start="Denver, CO", finish="Omaha, NE")

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["detail"], "Routing service is unavailable.")

    def test_response_links_to_map_view(self):
        body = self.get_plan(start="Denver, CO", finish="Omaha, NE").json()

        self.assertTrue(body["map_url"].endswith("/api/route/map/?start=Denver%2C+CO&finish=Omaha%2C+NE"))

    def test_map_view_renders_trip(self):
        response = self.client.get(reverse("route-map"), {"start": "Denver, CO", "finish": "Omaha, NE"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Prairie Fuel")
        self.fetch_route.assert_called_once()

    def test_map_view_shows_planning_errors(self):
        response = self.client.get(reverse("route-map"), {"start": "Nowhere, ZZ", "finish": "Omaha, NE"})

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Could not find a US location", status_code=400)
        self.geocoder_get.assert_called_once()
