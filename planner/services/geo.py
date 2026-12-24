import numpy as np

EARTH_RADIUS_MILES = 3958.8
METERS_PER_MILE = 1609.344


def to_unit_vectors(latitudes, longitudes):
    lat = np.radians(np.asarray(latitudes, dtype=float))
    lon = np.radians(np.asarray(longitudes, dtype=float))
    return np.column_stack((np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)))


def miles_to_chord(miles):
    return 2 * np.sin(np.asarray(miles) / (2 * EARTH_RADIUS_MILES))


def chord_to_miles(chord):
    return 2 * EARTH_RADIUS_MILES * np.arcsin(np.clip(np.asarray(chord) / 2, 0, 1))


def path_miles(vectors):
    segment_chords = np.linalg.norm(np.diff(vectors, axis=0), axis=1)
    return np.concatenate(([0.0], np.cumsum(chord_to_miles(segment_chords))))


def thin_path(coordinates, resolution_miles):
    points = np.asarray(coordinates, dtype=float)
    if len(points) < 3:
        return points.tolist()
    miles = path_miles(to_unit_vectors(points[:, 1], points[:, 0]))
    _, keep = np.unique(np.floor(miles / resolution_miles), return_index=True)
    if keep[-1] != len(points) - 1:
        keep = np.append(keep, len(points) - 1)
    return np.round(points[keep], 5).tolist()
