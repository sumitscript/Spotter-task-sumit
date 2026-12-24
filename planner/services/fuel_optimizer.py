from dataclasses import dataclass

from planner.exceptions import FuelPlanError
from planner.services.stations import StationOnRoute

EPSILON = 1e-9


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
) -> FuelPlan:
    """Cheapest refuelling plan for a vehicle that starts with a full tank.

    At each stop, buy only enough fuel to reach the next cheaper station in range;
    if none is in range, fill up (or buy just enough to finish) and move on to the
    cheapest station reachable.
    """
    candidates = sorted(
        (station for station in stations if 0 <= station.route_mile <= total_miles),
        key=lambda station: station.route_mile,
    )
    purchases = {}
    position, fuel_miles = 0.0, range_miles
    current, price = -1, float("inf")

    while position + fuel_miles < total_miles - EPSILON:
        reachable = _reachable(candidates, current, position + range_miles)
        cheaper = next((i for i in reachable if candidates[i].price < price), None)

        if cheaper is not None:
            target = cheaper
            needed = candidates[target].route_mile - position
        elif total_miles <= position + range_miles:
            _buy(purchases, current, total_miles - position - fuel_miles)
            break
        elif reachable:
            target = min(reachable, key=lambda i: (candidates[i].price, -candidates[i].route_mile))
            needed = range_miles
        else:
            raise FuelPlanError(
                f"No fuel station within {range_miles:.0f} miles after route mile {position:.0f}."
            )

        if needed > fuel_miles:
            _buy(purchases, current, needed - fuel_miles)
            fuel_miles = needed

        fuel_miles -= candidates[target].route_mile - position
        position = candidates[target].route_mile
        current, price = target, candidates[target].price

    stops = [
        FuelStop(
            station=candidates[index],
            gallons=miles / miles_per_gallon,
            cost=miles / miles_per_gallon * candidates[index].price,
        )
        for index, miles in purchases.items()
        if miles > EPSILON
    ]
    return FuelPlan(
        stops=stops,
        total_gallons=sum(stop.gallons for stop in stops),
        total_cost=sum(stop.cost for stop in stops),
    )


def _reachable(candidates, current, max_mile):
    indexes = []
    for index in range(current + 1, len(candidates)):
        if candidates[index].route_mile > max_mile + EPSILON:
            break
        indexes.append(index)
    return indexes


def _buy(purchases, index, miles):
    purchases[index] = purchases.get(index, 0.0) + miles
