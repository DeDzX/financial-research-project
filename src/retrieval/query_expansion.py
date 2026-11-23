EXPANSION_MAP = {
    "business model": [
        "inputs",
        "capital resources",
        "activities",
        "process",
    ],
    "carbon emission": [
        "carbon emissions",
        "carbon footprint",
        "greenhouse gas",
        "GHG",
        "scope 1",
        "scope 2",
        "scope 3",
    ],
    "carbon emissions": [
        "carbon footprint",
        "greenhouse gas",
        "GHG",
        "scope 1",
        "scope 2",
        "scope 3",
    ],
    "energy consumption": [
        "electricity",
        "energy usage",
        "energy efficiency",
    ],
}


def expand_query(query):
    query_lower = query.lower()
    expanded_terms = []

    for keyword, terms in EXPANSION_MAP.items():
        if keyword in query_lower:
            expanded_terms.extend(terms)

    if not expanded_terms:
        return query

    return query + " " + " ".join(expanded_terms)