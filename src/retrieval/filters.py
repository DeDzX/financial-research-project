def matches_filters(chunk, filters=None):
    if not filters:
        return True

    for key, value in filters.items():
        if chunk.get(key) != value:
            return False

    return True