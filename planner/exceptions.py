class PlannerError(Exception):
    status_code = 400


class LocationNotFound(PlannerError):
    status_code = 400


class RouteNotFound(PlannerError):
    status_code = 422


class FuelPlanError(PlannerError):
    status_code = 422


class ExternalServiceError(PlannerError):
    status_code = 502
