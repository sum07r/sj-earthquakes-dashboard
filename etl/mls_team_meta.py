"""Static metadata ASA's API doesn't provide: conference assignment and an
accent color per club, keyed by ASA team_id. Also acts as the allowlist of
the 30 currently-active MLS teams (ASA's /mls/teams endpoint includes
historical/defunct clubs like Chivas USA).
"""

TEAM_META: dict[str, dict[str, str]] = {
    "KAqBN0Vqbg": {"name": "Atlanta United FC", "conference": "Eastern", "color": "#C9A227"},
    "gpMOLwl5zy": {"name": "Austin FC", "conference": "Western", "color": "#00B140"},
    "APk5LGOMOW": {"name": "CF Montréal", "conference": "Eastern", "color": "#0033A0"},
    "NPqxKXZ59d": {"name": "Charlotte FC", "conference": "Eastern", "color": "#1A85C8"},
    "X0Oq66zq6D": {"name": "Chicago Fire FC", "conference": "Eastern", "color": "#9A3324"},
    "pzeQZ6xQKw": {"name": "Colorado Rapids", "conference": "Western", "color": "#960A2B"},
    "mvzqoLZQap": {"name": "Columbus Crew", "conference": "Eastern", "color": "#FFD200"},
    "EKXMeX3Q64": {"name": "D.C. United", "conference": "Eastern", "color": "#E51937"},
    "NWMWlBK5lz": {"name": "FC Cincinnati", "conference": "Eastern", "color": "#FF5910"},
    "mKAqBBmqbg": {"name": "FC Dallas", "conference": "Western", "color": "#E31E24"},
    "YgOMngl5wN": {"name": "Houston Dynamo FC", "conference": "Western", "color": "#F7971D"},
    "zeQZkL1MKw": {"name": "Inter Miami CF", "conference": "Eastern", "color": "#EC1C62"},
    "kaDQ0wRqEv": {"name": "LA Galaxy", "conference": "Western", "color": "#1C4D9E"},
    "eVq3ya6MWO": {"name": "Los Angeles FC", "conference": "Western", "color": "#C39E6D"},
    "kRQand1MKZ": {"name": "Minnesota United FC", "conference": "Western", "color": "#7AC4EF"},
    "vzqoOgNqap": {"name": "Nashville SC", "conference": "Eastern", "color": "#C9A227"},
    "19vQ2095K6": {"name": "New England Revolution", "conference": "Eastern", "color": "#E31937"},
    "Vj58weDM8n": {"name": "New York City FC", "conference": "Eastern", "color": "#6CADDF"},
    "a2lqRX2Mr0": {"name": "New York Red Bulls", "conference": "Eastern", "color": "#ED1E36"},
    "jYQJ8EW5GR": {"name": "Orlando City SC", "conference": "Eastern", "color": "#633492"},
    "9z5k7Yg5A3": {"name": "Philadelphia Union", "conference": "Eastern", "color": "#0F4C81"},
    "WBLMvYAQxe": {"name": "Portland Timbers FC", "conference": "Western", "color": "#00824B"},
    "a2lqR4JMr0": {"name": "Real Salt Lake", "conference": "Western", "color": "#00205B"},
    "zeQZBOzQKw": {"name": "San Diego FC", "conference": "Western", "color": "#004C97"},
    "0KPqjA456v": {"name": "San Jose Earthquakes", "conference": "Western", "color": "#005DAA"},
    "jYQJ19EqGR": {"name": "Seattle Sounders FC", "conference": "Western", "color": "#6DBE4B"},
    "Z2vQ1xlqrA": {"name": "Sporting Kansas City", "conference": "Western", "color": "#004B8D"},
    "wvq9B9wQWn": {"name": "St. Louis City SC", "conference": "Western", "color": "#E2231A"},
    "kRQabn8MKZ": {"name": "Toronto FC", "conference": "Eastern", "color": "#B81137"},
    "lgpMOvnQzy": {"name": "Vancouver Whitecaps FC", "conference": "Western", "color": "#00B2A9"},
}
