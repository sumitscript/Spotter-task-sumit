from dataclasses import dataclass

import requests
from django.conf import settings

from planner.services.geo import METERS_PER_MILE
from planner.services.geocoding import Location


class RoutingError(Exception):
    pass


@dataclass(frozen=True)
class Route:
    distance_miles: float
    duration_seconds: float
    coordinates: list[list[float]]


def fetch_route(origin: Location, destination: Location) -> Route:
    waypoints = f"{origin.longitude},{origin.latitude};{destination.longitude},{destination.latitude}"
    try:
        response = requests.get(
            f"{settings.OSRM_BASE_URL}/route/v1/driving/{waypoints}",
            params={"overview": "full", "geometries": "geojson"},
            timeout=settings.EXTERNAL_API_TIMEOUT_SECONDS,
        )
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise RoutingError("Routing service is unavailable.") from exc

    if payload.get("code") != "Ok" or not payload.get("routes"):
        raise RoutingError(payload.get("message") or "No drivable route found between the locations.")

    route = payload["routes"][0]
    return Route(
        distance_miles=route["distance"] / METERS_PER_MILE,
        duration_seconds=route["duration"],
        coordinates=route["geometry"]["coordinates"],
    )
