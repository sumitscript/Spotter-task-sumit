from decimal import Decimal

from django.test import TestCase

from planner.models import FuelStation
from planner.services.routing import Route
from planner.services.stations import clear_station_cache, find_stations_along_route


class FindStationsAlongRouteTests(TestCase):
    def setUp(self):
        clear_station_cache()
        self.addCleanup(clear_station_cache)
        self.create_station(1, latitude=40.0, longitude=-99.0, price="3.10")
        self.create_station(2, latitude=40.05, longitude=-96.0, price="2.90")
        self.create_station(3, latitude=43.0, longitude=-97.0, price="2.50")

    def create_station(self, opis_id, latitude, longitude, price):
        FuelStation.objects.create(
            opis_id=opis_id,
            name=f"Station {opis_id}",
            address="I-80",
            city="Town",
            state="NE",
            rack_id=1,
            retail_price=Decimal(price),
            latitude=latitude,
            longitude=longitude,
        )

    def test_returns_nearby_stations_ordered_by_route_mile(self):
        coordinates = [[-100.0 + step * 0.1, 40.0] for step in range(51)]
        route = Route(distance_miles=264.0, duration_seconds=0, coordinates=coordinates)

        stations = find_stations_along_route(route, radius_miles=10)

        self.assertEqual([station.opis_id for station in stations], [1, 2])
        self.assertAlmostEqual(stations[0].route_mile, 52.8, delta=1)
        self.assertAlmostEqual(stations[1].route_mile, 211.2, delta=1)
        self.assertLess(stations[1].offset_miles, 5)
