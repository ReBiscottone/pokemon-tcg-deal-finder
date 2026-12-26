def deal_score(fair, ask):
    # fair: the sold median
    # ask: an active listing
    return round(100 * (fair - ask) / fair, 1)

print(deal_score(210, 168))
