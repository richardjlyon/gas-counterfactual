"""The printed words of the forward model's cases, routes, settings, options (forward-spec.md §11's table) and the
join (ruling C31). Printed words are figures (lessons log 49): each key is a sentence fit to print, with no file path,
code name or ISO date (lessons log 69). The stages' own words (kit, backup, merit, networks) stay in their modules.
"""
from __future__ import annotations

CASES = {
    "whole": "The route's whole demand for electricity, the things counted included.",
    "less_heat": "The route's demand without the electricity for heating homes that the route adds.",
    "less_road": ("The route's demand without the electricity for road transport (cars, vans, lorries, buses and "
                  "motorcycles) that the route adds."),
    "less_rest": ("The route's demand without the electricity the route adds everywhere else: industry, other "
                  "buildings, rail, shipping, aviation, removals and the rest."),
    "less_all": ("The route's demand without any of the electricity the things counted buy: the demand of the "
                 "CCC's baseline, in which technologies stay at today's stock, with today's shape through the year."),
}
ROUTES = {
    "a": ("Route a, the route in law: the CCC's baseline demand plus what its Balanced Pathway adds, sector by "
          "sector."),
    "b": ("Case b, UK FIRES's Absolute Zero: demand in a straight line to the 580 TWh FIRES expects Britain to "
          "generate in 2050, its things split by FIRES's own chart of how that electricity is used."),
}
SETTINGS = {
    "central": ("Central: DESNZ's reference fuel prices; the CCC's kit prices for offshore wind, solar and new gas "
                "plant and DESNZ's for the rest; the reliability standard set on the CCC's 1-in-20 cold year where "
                "that asks more than Report No. 1's rule; the backup cost of wind and solar from the OECD Nuclear "
                "Energy Agency's figures for the United Kingdom."),
    "fuel_low": "DESNZ's low fossil fuel price case in place of its reference case; everything else as central.",
    "fuel_high": "DESNZ's high fossil fuel price case in place of its reference case; everything else as central.",
    "firm_w2010": ("The reliability standard set on the CCC's most adverse weather year, 2010, in place of its "
                   "1-in-20 cold year; everything else as central."),
    "firm_beis_low": ("The backup, balancing and grid cost of wind and solar from BEIS's 2020 estimates of their "
                      "wider system impacts, at the low end of its range, in place of the Nuclear Energy Agency's "
                      "figures; everything else as central."),
    "firm_beis_high": ("The backup, balancing and grid cost of wind and solar from BEIS's 2020 estimates of their "
                       "wider system impacts, at the high end of its range, in place of the Nuclear Energy Agency's "
                       "figures; everything else as central."),
    "kit_desnz": ("DESNZ's Electricity Generation Costs 2025 for every kind of plant, in place of the CCC's kit "
                  "prices; everything else as central."),
    "merit_off": "No wind or solar built at all; everything else as central.",
    "coal_life_ext": ("Coal and oil stations past their working life charged the same life-extension cost as gas "
                      "stations, a published figure for gas plant, which central does not charge them; everything "
                      "else as central."),
}
RUN, SAME = "Run in the first release", "Gives the same figures as central"
NOT_RUN = "Not run in this version: it waits on"
HEAT_STUDY = "a study of its own of heat pumps' performance as measured in homes"
BEHAVIOUR_STUDY = "a study of its own of how far people change what they do"
OPTIONS = {
    (8, 1): f"Firm power, option 1, the CCC's 1-in-20 cold year (central). {RUN}.",
    (8, 2): f"Firm power, option 2, the CCC's most adverse weather year, 2010. {RUN}.",
    (8, 4): (f"Firm power, option 4, NESO's figures: NESO prints no backup cost for the normal system's wind and "
             f"solar, and its standard is central's. {SAME}."),
    (8, 5): "Firm power, option 5, more flexibility. Waits on a published case.",
    (8, 6): "Firm power, option 6, the Grid Sim backup cost. Waits on its review.",
    (9, 1): f"Heat, option 1, the CCC's heat pump performance (central). {RUN}, at the route's own demand.",
    (9, 2): f"Heat, option 2, cold-weather performance. {NOT_RUN} {HEAT_STUDY}.",
    (9, 3): f"Heat, option 3, no improvement in performance. {NOT_RUN} {HEAT_STUDY}.",
    (9, 4): f"Heat, option 4, better performance. {NOT_RUN} {HEAT_STUDY}.",
    (9, 5): "Heat, option 5, ancillary costs. Changes nothing in the normal system.",
    (10, 1): f"Behaviour, option 1, as the CCC assumes (central). {RUN}, at the route's own demand.",
    (10, 2): f"Behaviour, option 2, the shortfall met by technology. {NOT_RUN} {BEHAVIOUR_STUDY}.",
    (10, 3): (f"Behaviour, option 3, half the assumed change. {NOT_RUN} {BEHAVIOUR_STUDY}, and runs only with a "
              f"published basis."),
    (11, 1): (f"Cost of capital, option 1, no finance cost: the spending in the year on new plant in place of its "
              f"yearly charge. {RUN}, from central's figures."),
    (11, 2): (f"Cost of capital, option 2, the hurdle rates (central): the yearly charge of the plant. {RUN}, from "
              f"central's figures."),
    (11, 3): "Cost of capital, option 3, a policy-risk premium. Waits on a published rate.",
    (11, 4): "Cost of capital, option 4, a lower rate. Waits on a published rate.",
    (12, 1): f"Fuel prices, option 1, DESNZ's reference case (central). {RUN}.",
    (12, 2): f"Fuel prices, option 2, DESNZ's low case. {RUN}.",
    (12, 3): f"Fuel prices, option 3, DESNZ's high case. {RUN}.",
    (13, 1): f"Kit prices, option 1, the CCC's learning (central). {RUN}.",
    (13, 2): f"Kit prices, option 2, DESNZ's costs. {RUN}.",
    (13, 3): "Kit prices, option 3, scarcity. Waits on a published basis.",
    (13, 4): f"Kit prices, option 4, an uplift that does not unwind. {NOT_RUN} a study of its own of kit prices.",
    (14, 1): (f"Removal, late removals: a demand case. {NOT_RUN} a study of its own to fix how long removals are "
              f"delayed."),
    (14, 2): (f"Removal, DESNZ's low-capture pathway: DESNZ prints no demand of its own for it, so it runs at the "
              f"route's demand. {SAME}."),
}


# Where the route is run at the Balanced Pathway's own demand (ruling C45), route a and the case without the things are
# not what the design's reading makes them: the words follow the reading of the route's demand in force.
ROUTE_A_AT_PATHWAY = ("Route a, the route in law: the CCC Balanced Pathway's own demand, its baseline plus what it "
                      "adds less what it saves, sector by sector.")
LESS_ALL_AT_PATHWAY = ("The route's demand without any of the electricity the things counted buy: on route a, the "
                       "Balanced Pathway's own demand less the increases, that is the CCC's baseline with the "
                       "Pathway's decreases (more efficient appliances and lighting) kept; in case b, the CCC's "
                       "baseline; with today's shape through the year.")
ROUTE_A = {"increases_only": ROUTES["a"], "route_at_pathway": ROUTE_A_AT_PATHWAY, "net": ROUTE_A_AT_PATHWAY}
LESS_ALL = {"increases_only": CASES["less_all"], "route_at_pathway": LESS_ALL_AT_PATHWAY, "net": CASES["less_all"]}


def words(*, join_gw: float, route_demand: str) -> dict[str, str]:
    """Every sentence of this module as `fwd.words.*` keys; the join's amount is the value read (C31); route a's
    words and the words of the case without the things by the reading of the route's demand in force (C45)."""
    w = {f"fwd.words.case.{k}": v for k, v in CASES.items()}
    w |= {f"fwd.words.route.{k}": v for k, v in ROUTES.items()}
    w["fwd.words.route.a"], w["fwd.words.case.less_all"] = ROUTE_A[route_demand], LESS_ALL[route_demand]
    w |= {f"fwd.words.setting.{k}": v for k, v in SETTINGS.items()}
    w |= {f"fwd.words.option.{c}.{o}": v for (c, o), v in OPTIONS.items()}
    w["fwd.words.join"] = (
        f"The normal system starts from Report No. 1's own 2025: its volume, its fleet, its kept output and its 2025 "
        f"grid, balancing and supplier costs (the grid in the main figures as first published, in the figures on the "
        f"onshore-only share as now corrected); the first join test compares the forward rules' 2025 with Report "
        f"No. 1's 2025 cost of power as first published. The hour the plant is sized on joins No. 1's 2025 exactly: "
        f"each year's "
        f"has a fixed {join_gw:.1f} GW added, what the forward demand curve leaves out at the peak (exports, station "
        f"load and pumping, how pumped storage and nuclear run at that hour, and the curve's own peak), held at its "
        f"2025 size.")
    return w
