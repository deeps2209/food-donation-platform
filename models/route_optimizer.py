from geopy.distance import geodesic

def get_best_route(volunteer, pickup_location):

    # simple “AI”: direct distance (can upgrade later to road routing API)
    distance = geodesic(
        (volunteer.latitude, volunteer.longitude),
        pickup_location
    ).km

    eta = distance / 30 * 60   # assume 30 km/h avg speed → minutes

    return {
        "distance_km": round(distance, 2),
        "eta_min": round(eta, 1)
    }