from geopy.distance import geodesic

from app import NGO

def get_nearest_ngo(location):

    nearest = None
    min_distance = float('inf')

    for ngo in NGO.query.all():


        distance = geodesic(location,
            (ngo.latitude, ngo.longitude)
        ).km

        if distance < min_distance:

            min_distance = distance
            nearest = ngo

    return nearest