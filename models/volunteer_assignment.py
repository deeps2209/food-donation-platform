def assign_volunteer(donor_location, volunteers):

    best_volunteer = None
    min_distance = float("inf")

    for volunteer in volunteers:

        # example distance calculation
        distance = abs(volunteer.latitude - donor_location[0]) + abs(volunteer.longitude - donor_location[1])

        if distance < min_distance:
            min_distance = distance
            best_volunteer = volunteer

    # 👇 THIS PART GOES AT THE END OF THE FUNCTION
    if best_volunteer:
        return {
            "name": best_volunteer.name,
            "distance": min_distance
        }

    return None