# Fuel Route Planner

Django API that returns a driving route between two US locations, the most cost-effective fuel
stops along it, and the total fuel cost. Vehicle: 500 mile range, 10 miles per gallon.

## Setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py load_fuel_data
python manage.py runserver
```

On macOS/Linux activate with `source .venv/bin/activate`.

## API

`GET /api/route/?start=Chicago, IL&finish=Houston, TX`

Locations can be `City, ST`, `latitude,longitude`, or a US address.

Response: start and finish, distance, duration, fuel stops (station, route mile, price, gallons,
cost), total gallons, total fuel cost, route as GeoJSON, and `map_url`.

`GET /api/route/map/?start=...&finish=...` shows the route and fuel stops on a map.

Errors: `400` invalid or unknown location, `422` no route or no feasible fuel plan,
`502` routing service unavailable.

## How it works

- **Station locations:** the price file has no coordinates, so `load_fuel_data` matches each
  station's city and state against US Census place data (`data/us_places.csv`).
- **Geocoding:** `City, ST` and coordinates are resolved locally. Other inputs use Nominatim.
- **Routing:** one call to the free OSRM API per trip. Full trip plans are cached for 24 hours.
- **Stations on the route:** a KD-tree finds stations within 15 miles of the route.
- **Fuel stops:** dynamic programming finds the lowest-cost plan. `FUEL_STOP_PENALTY_DOLLARS`
  (default 0) can be raised, e.g. to 5, so a stop is only made if it saves more than that.

Assumption: the vehicle starts with a full tank, so the cost covers fuel bought along the way.

## Tests

```
python manage.py test planner
```
