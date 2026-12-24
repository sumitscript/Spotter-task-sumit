from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.spatial import cKDTree

from planner.models import FuelStation
from planner.services.geo import EARTH_RADIUS_MILES, chord_to_miles, miles_to_chord, to_unit_vectors
from planner.services.routing import Route


@dataclass(frozen=True)
class StationOnRoute:
    opis_id: int
    name: str
    address: str
    city: str
    state: str
    price: float
    latitude: float
    longitude: float
    route_mile: float
    offset_miles: float


@dataclass(frozen=True)
class _StationTable:
    stations: list[FuelStation]
    vectors: np.ndarray


@lru_cache(maxsize=1)
def _station_table():
    stations = list(FuelStation.objects.all())
    vectors = to_unit_vectors(
        [station.latitude for station in stations],
        [station.longitude for station in stations],
    )
    return _StationTable(stations=stations, vectors=vectors.reshape(-1, 3))


def clear_station_cache():
    _station_table.cache_clear()


def find_stations_along_route(route: Route, radius_miles: float) -> list[StationOnRoute]:
    table = _station_table()
    if not table.stations or len(route.coordinates) < 2:
        return []

    coordinates = np.asarray(route.coordinates, dtype=float)
    route_vectors = to_unit_vectors(coordinates[:, 1], coordinates[:, 0])
    route_miles = _cumulative_miles(route_vectors, route.distance_miles)

    tree = cKDTree(route_vectors)
    chords, indexes = tree.query(table.vectors, distance_upper_bound=miles_to_chord(radius_miles))
    nearby = np.flatnonzero(np.isfinite(chords))

    found = [
        _station_on_route(table.stations[i], route_miles[indexes[i]], chord_to_miles(chords[i]))
        for i in nearby
    ]
    return sorted(found, key=lambda station: station.route_mile)


def _cumulative_miles(vectors, total_miles):
    segment_chords = np.linalg.norm(np.diff(vectors, axis=0), axis=1)
    cumulative = np.concatenate(([0.0], np.cumsum(chord_to_miles(segment_chords))))
    if cumulative[-1] > 0:
        cumulative *= total_miles / cumulative[-1]
    return cumulative


def _station_on_route(station, route_mile, offset_miles):
    return StationOnRoute(
        opis_id=station.opis_id,
        name=station.name,
        address=station.address,
        city=station.city,
        state=station.state,
        price=float(station.retail_price),
        latitude=station.latitude,
        longitude=station.longitude,
        route_mile=float(route_mile),
        offset_miles=float(offset_miles),
    )
