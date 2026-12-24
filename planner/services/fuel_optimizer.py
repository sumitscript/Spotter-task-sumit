from dataclasses import dataclass

import numpy as np

from planner.exceptions import FuelPlanError
from planner.services.stations import StationOnRoute


@dataclass(frozen=True)
class FuelStop:
    station: StationOnRoute
    gallons: float
    cost: float


@dataclass(frozen=True)
class FuelPlan:
    stops: list[FuelStop]
    total_gallons: float
    total_cost: float


def plan_fuel_stops(
    stations: list[StationOnRoute],
    total_miles: float,
    range_miles: float,
    miles_per_gallon: float,
    stop_penalty: float = 0.0,
) -> FuelPlan:
    """Minimum-cost refuelling plan for a vehicle that starts with a full tank.

    Dynamic programming over stations in route order, with fuel tracked in whole
    miles of range. Every stop adds `stop_penalty` to the objective, so top-ups that
    save less than that amount are folded into a neighbouring stop.
    """
    candidates = sorted(
        (station for station in stations if 0 <= station.route_mile <= total_miles),
        key=lambda station: station.route_mile,
    )
    capacity = int(range_miles)
    positions = [round(station.route_mile) for station in candidates] + [round(total_miles)]
    legs = np.diff(positions)

    cost = np.full(capacity + 1, np.inf)
    cost[capacity] = 0.0
    cost = _drive(cost, positions[0], 0)
    sources = []
    for index, station in enumerate(candidates):
        cost, source = _refuel(cost, station.price / miles_per_gallon, stop_penalty)
        sources.append(source)
        cost = _drive(cost, legs[index], station.route_mile)

    purchases = _backtrack(int(np.argmin(cost)), legs, sources)
    stops = [
        FuelStop(
            station=candidates[index],
            gallons=miles / miles_per_gallon,
            cost=miles / miles_per_gallon * candidates[index].price,
        )
        for index, miles in purchases
    ]
    return FuelPlan(
        stops=stops,
        total_gallons=sum(stop.gallons for stop in stops),
        total_cost=sum(stop.cost for stop in stops),
    )


def _drive(cost, miles, from_mile):
    arrived = np.full_like(cost, np.inf)
    if miles < len(cost):
        arrived[: len(cost) - miles] = cost[miles:]
    if not np.isfinite(arrived).any():
        raise FuelPlanError(f"No reachable fuel station after route mile {from_mile:.0f}.")
    return arrived


def _refuel(cost, price_per_mile, stop_penalty):
    levels = np.arange(len(cost))
    credit = cost - levels * price_per_mile
    best_credit = np.minimum.accumulate(credit)
    best_level = np.maximum.accumulate(np.where(credit == best_credit, levels, 0))

    with_stop = best_credit + levels * price_per_mile + stop_penalty
    refuel = with_stop < cost
    return np.where(refuel, with_stop, cost), np.where(refuel, best_level, levels)


def _backtrack(final_fuel, legs, sources):
    purchases = []
    fuel = final_fuel
    for index in reversed(range(len(sources))):
        after = fuel + int(legs[index])
        before = int(sources[index][after])
        if after > before:
            purchases.append((index, after - before))
        fuel = before
    return purchases[::-1]
