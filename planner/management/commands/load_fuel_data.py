import csv
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from planner.models import FuelStation, Place
from planner.utils import normalize_place_name

DATA_DIR = Path(settings.BASE_DIR) / "data"


class Command(BaseCommand):
    help = "Load US places and fuel station prices, geolocating each station by its city."

    def add_arguments(self, parser):
        parser.add_argument("--places", type=Path, default=DATA_DIR / "us_places.csv")
        parser.add_argument("--prices", type=Path, default=DATA_DIR / "fuel_prices.csv")

    @transaction.atomic
    def handle(self, *args, **options):
        places = self._load_places(options["places"])
        stations, skipped = self._load_stations(options["prices"], places)
        self.stdout.write(
            self.style.SUCCESS(
                f"Loaded {len(places)} places and {stations} fuel stations "
                f"({skipped} skipped without a known US location)."
            )
        )

    def _load_places(self, path):
        places = {}
        with path.open(encoding="utf-8") as file:
            for row in csv.DictReader(file):
                key = (row["state"], normalize_place_name(row["name"]))
                places.setdefault(
                    key,
                    Place(
                        state=row["state"],
                        name=row["name"],
                        search_key=key[1],
                        latitude=float(row["latitude"]),
                        longitude=float(row["longitude"]),
                    ),
                )
        Place.objects.all().delete()
        Place.objects.bulk_create(places.values(), batch_size=2000)
        return places

    def _load_stations(self, path, places):
        stations = {}
        skipped = 0
        with path.open(encoding="utf-8") as file:
            for row in csv.DictReader(file):
                state = row["State"].strip()
                city = row["City"].strip()
                place = places.get((state, normalize_place_name(city)))
                if place is None:
                    skipped += 1
                    continue

                opis_id = int(row["OPIS Truckstop ID"])
                price = Decimal(row["Retail Price"])
                current = stations.get(opis_id)
                if current is not None and current.retail_price <= price:
                    continue

                stations[opis_id] = FuelStation(
                    opis_id=opis_id,
                    name=row["Truckstop Name"].strip(),
                    address=row["Address"].strip(),
                    city=city,
                    state=state,
                    rack_id=int(row["Rack ID"]),
                    retail_price=price,
                    latitude=place.latitude,
                    longitude=place.longitude,
                )
        FuelStation.objects.all().delete()
        FuelStation.objects.bulk_create(stations.values(), batch_size=2000)
        return len(stations), skipped
