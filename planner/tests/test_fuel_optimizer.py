from django.test import SimpleTestCase

from planner.exceptions import FuelPlanError
from planner.services.fuel_optimizer import plan_fuel_stops
from planner.tests.factories import make_station


class PlanFuelStopsTests(SimpleTestCase):
    def plan(self, stations, total_miles, range_miles=500, mpg=10):
        return plan_fuel_stops(stations, total_miles, range_miles, mpg)

    def test_short_trip_needs_no_stops(self):
        plan = self.plan([make_station(100, 3.0)], total_miles=450)

        self.assertEqual(plan.stops, [])
        self.assertEqual(plan.total_cost, 0)

    def test_buys_only_what_is_needed_to_finish(self):
        plan = self.plan([make_station(400, 3.0)], total_miles=700)

        self.assertEqual(len(plan.stops), 1)
        self.assertAlmostEqual(plan.stops[0].gallons, 20)
        self.assertAlmostEqual(plan.total_cost, 60)

    def test_prefers_cheaper_station_within_range(self):
        stations = [make_station(300, 4.0), make_station(450, 3.0)]

        plan = self.plan(stations, total_miles=800)

        self.assertEqual([stop.station.route_mile for stop in plan.stops], [450])
        self.assertAlmostEqual(plan.total_cost, 30 * 3.0)

    def test_fills_up_at_cheap_station_before_expensive_stretch(self):
        stations = [make_station(400, 2.0), make_station(600, 5.0), make_station(850, 5.0)]

        plan = self.plan(stations, total_miles=1200)

        self.assertEqual([stop.station.route_mile for stop in plan.stops], [400, 850])
        self.assertAlmostEqual(plan.stops[0].gallons, 40)
        self.assertAlmostEqual(plan.stops[1].gallons, 30)
        self.assertAlmostEqual(plan.total_cost, 40 * 2.0 + 30 * 5.0)

    def test_multiple_stops_on_long_trip(self):
        stations = [make_station(mile, 3.5) for mile in range(250, 2500, 250)]

        plan = self.plan(stations, total_miles=2500)

        self.assertGreaterEqual(len(plan.stops), 4)
        self.assertAlmostEqual(plan.total_gallons, 200)
        self.assertAlmostEqual(plan.total_cost, 700)

    def test_ignores_stations_outside_route(self):
        stations = [make_station(-5, 1.0), make_station(400, 3.0), make_station(900, 1.0)]

        plan = self.plan(stations, total_miles=800)

        self.assertEqual([stop.station.route_mile for stop in plan.stops], [400])

    def test_raises_when_gap_exceeds_range(self):
        with self.assertRaises(FuelPlanError):
            self.plan([make_station(100, 3.0), make_station(700, 3.0)], total_miles=1000)
