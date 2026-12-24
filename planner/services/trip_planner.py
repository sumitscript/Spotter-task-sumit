import hashlib
from dataclasses import dataclass

from django.conf import settings
from django.core.cache import cache

from planner.services.fuel_optimizer import FuelPlan, plan_fuel_stops
from planner.services.geo import thin_path
from planner.services.geocoding import Location, geocode
from planner.services.routing import fetch_route
from planner.services.stations import find_stations_along_route


@dataclass(frozen=True)
class TripPlan:
    origin: Location
    destination: Location
    distance_miles: float
    duration_seconds: float
    path: list[list[float]]
    fuel_plan: FuelPlan
    range_miles: float
    miles_per_gallon: float


def plan_trip(start: str, finish: str) -> TripPlan:
    cache_key = _cache_key(start, finish)
    trip = cache.get(cache_key)
    if trip is None:
        trip = _build_trip(start, finish)
        cache.set(cache_key, trip)
    return trip


def _build_trip(start, finish):
    origin = geocode(start)
    destination = geocode(finish)
    route = fetch_route(origin, destination)
    stations = find_stations_along_route(route, settings.STATION_SEARCH_RADIUS_MILES)
    fuel_plan = plan_fuel_stops(
        stations,
        total_miles=route.distance_miles,
        range_miles=settings.VEHICLE_RANGE_MILES,
        miles_per_gallon=settings.VEHICLE_MILES_PER_GALLON,
        stop_penalty=settings.FUEL_STOP_PENALTY_DOLLARS,
    )
    return TripPlan(
        origin=origin,
        destination=destination,
        distance_miles=route.distance_miles,
        duration_seconds=route.duration_seconds,
        path=thin_path(route.coordinates, settings.ROUTE_PATH_RESOLUTION_MILES),
        fuel_plan=fuel_plan,
        range_miles=settings.VEHICLE_RANGE_MILES,
        miles_per_gallon=settings.VEHICLE_MILES_PER_GALLON,
    )


def _cache_key(start, finish):
    normalized = "|".join(" ".join(value.lower().split()) for value in (start, finish))
    return "trip:" + hashlib.sha256(normalized.encode()).hexdigest()
