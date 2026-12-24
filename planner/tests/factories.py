from planner.services.stations import StationOnRoute


def make_station(route_mile, price, opis_id=None):
    return StationOnRoute(
        opis_id=opis_id or int(route_mile * 10) + 1,
        name=f"Station {route_mile}",
        address="I-80, EXIT 1",
        city="Town",
        state="NE",
        price=price,
        latitude=41.0,
        longitude=-100.0,
        route_mile=route_mile,
        offset_miles=1.0,
    )
