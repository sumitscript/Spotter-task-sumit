import re
from dataclasses import dataclass

import requests
from django.conf import settings

from planner.exceptions import ExternalServiceError, LocationNotFound
from planner.models import Place
from planner.utils import normalize_place_name

CITY_STATE_PATTERN = re.compile(
    r"^\s*(?P<city>[^,]+?)\s*,\s*(?P<state>[A-Za-z]{2})\s*(,\s*(usa?|united states))?\s*$",
    re.IGNORECASE,
)
COORDINATES_PATTERN = re.compile(r"^\s*(?P<lat>-?\d+(\.\d+)?)\s*,\s*(?P<lon>-?\d+(\.\d+)?)\s*$")
USA_BOUNDING_BOXES = (
    (24.4, 49.4, -125.0, -66.9),
    (51.2, 71.5, -180.0, -129.9),
    (18.9, 22.3, -160.3, -154.8),
)


@dataclass(frozen=True)
class Location:
    label: str
    latitude: float
    longitude: float


def geocode(query: str) -> Location:
    location = _from_coordinates(query) or _from_places(query) or _from_nominatim(query)
    if not _within_usa(location):
        raise LocationNotFound(f"'{query}' is not within the USA.")
    return location


def _from_coordinates(query):
    match = COORDINATES_PATTERN.match(query)
    if not match:
        return None
    latitude, longitude = float(match["lat"]), float(match["lon"])
    return Location(label=f"{latitude:.5f}, {longitude:.5f}", latitude=latitude, longitude=longitude)


def _from_places(query):
    match = CITY_STATE_PATTERN.match(query)
    if not match:
        return None
    place = Place.objects.filter(
        state=match["state"].upper(),
        search_key=normalize_place_name(match["city"]),
    ).first()
    if place is None:
        return None
    return Location(label=str(place), latitude=place.latitude, longitude=place.longitude)


def _from_nominatim(query):
    try:
        response = requests.get(
            f"{settings.NOMINATIM_BASE_URL}/search",
            params={"q": query, "format": "jsonv2", "countrycodes": "us", "limit": 1},
            headers={"User-Agent": settings.GEOCODER_USER_AGENT},
            timeout=settings.EXTERNAL_API_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        results = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise ExternalServiceError("Geocoding service is unavailable.") from exc

    if not results:
        raise LocationNotFound(f"Could not find a US location matching '{query}'.")
    result = results[0]
    return Location(
        label=result["display_name"],
        latitude=float(result["lat"]),
        longitude=float(result["lon"]),
    )


def _within_usa(location):
    return any(
        min_lat <= location.latitude <= max_lat and min_lon <= location.longitude <= max_lon
        for min_lat, max_lat, min_lon, max_lon in USA_BOUNDING_BOXES
    )
