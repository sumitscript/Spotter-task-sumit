from rest_framework import serializers


class TripQuerySerializer(serializers.Serializer):
    start = serializers.CharField(max_length=200, trim_whitespace=True)
    finish = serializers.CharField(max_length=200, trim_whitespace=True)


class LocationSerializer(serializers.Serializer):
    label = serializers.CharField()
    latitude = serializers.FloatField()
    longitude = serializers.FloatField()


class FuelStopSerializer(serializers.Serializer):
    opis_id = serializers.IntegerField(source="station.opis_id")
    name = serializers.CharField(source="station.name")
    address = serializers.CharField(source="station.address")
    city = serializers.CharField(source="station.city")
    state = serializers.CharField(source="station.state")
    latitude = serializers.FloatField(source="station.latitude")
    longitude = serializers.FloatField(source="station.longitude")
    route_mile = serializers.SerializerMethodField()
    distance_from_route_miles = serializers.SerializerMethodField()
    price_per_gallon = serializers.SerializerMethodField()
    gallons = serializers.SerializerMethodField()
    cost = serializers.SerializerMethodField()

    def get_route_mile(self, stop):
        return round(stop.station.route_mile, 1)

    def get_distance_from_route_miles(self, stop):
        return round(stop.station.offset_miles, 1)

    def get_price_per_gallon(self, stop):
        return round(stop.station.price, 3)

    def get_gallons(self, stop):
        return round(stop.gallons, 2)

    def get_cost(self, stop):
        return round(stop.cost, 2)


class TripPlanSerializer(serializers.Serializer):
    start = LocationSerializer(source="origin")
    finish = LocationSerializer(source="destination")
    distance_miles = serializers.SerializerMethodField()
    duration_hours = serializers.SerializerMethodField()
    vehicle = serializers.SerializerMethodField()
    fuel_stops = FuelStopSerializer(source="fuel_plan.stops", many=True)
    total_gallons_purchased = serializers.SerializerMethodField()
    total_fuel_cost = serializers.SerializerMethodField()
    route = serializers.SerializerMethodField()

    def get_distance_miles(self, trip):
        return round(trip.distance_miles, 1)

    def get_duration_hours(self, trip):
        return round(trip.duration_seconds / 3600, 2)

    def get_vehicle(self, trip):
        return {
            "range_miles": trip.range_miles,
            "miles_per_gallon": trip.miles_per_gallon,
            "starts_with_full_tank": True,
        }

    def get_total_gallons_purchased(self, trip):
        return round(trip.fuel_plan.total_gallons, 2)

    def get_total_fuel_cost(self, trip):
        return round(trip.fuel_plan.total_cost, 2)

    def get_route(self, trip):
        return {"type": "LineString", "coordinates": trip.path}
