def predict_waste_risk(freshness, quantity):

    score = 0

    # freshness factor
    if freshness.lower() in ["stale", "rotten"]:
        score += 60
    else:
        score += 10

    # quantity factor
    if quantity < 5:
        score += 10
    elif quantity > 50:
        score += 20

    # final decision
    if score > 60:
        return "High Waste Risk ⚠"
    elif score > 30:
        return "Medium Risk 🟡"
    else:
        return "Low Waste Risk ✅"