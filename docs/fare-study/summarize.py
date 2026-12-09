"""Validate and summarize local research records; no network or app imports."""

import csv
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def band(km):
    if km is None:
        return "unknown"
    if km < 100:
        return "<100 control"
    if km < 250:
        return "short"
    if km < 500:
        return "medium"
    return "long" if km <= 800 else ">800 control"


def main():
    cities = {r["city_id"]: r for r in read(HERE / "cities.csv")}
    routes = read(HERE / "routes.csv")
    distances = {r["route_id"]: r for r in read(HERE / "distances.csv")}
    observations = [r for path in sorted((HERE / "observations").glob("*.csv")) for r in read(path)]
    attempts = [r for path in sorted((HERE / "attempts").glob("*.csv")) for r in read(path)]
    ids = {r["route_id"] for r in routes}
    assert len(cities) == 20 and Counter(r["panel_group"] for r in cities.values()) == {"high": 10, "lower": 10}
    assert len(ids) == len(routes) == 20
    assert len({r["observation_id"] for r in observations}) == len(observations)
    for row in observations:
        assert row["route_id"] in ids and Decimal(row["displayed_fare_eur"]) > 0
        date.fromisoformat(row["retrieved_on"])
        if row["travel_date"]:
            date.fromisoformat(row["travel_date"])
    for row in attempts:
        assert row["route_id"] in ids
    for day in {r["retrieved_on"] for r in attempts}:
        cells = [(r["route_id"], r["mode"]) for r in attempts if r["retrieved_on"] == day]
        assert len(cells) == 40 and len(set(cells)) == 40

    latest = max(r["retrieved_on"] for r in attempts)
    latest_rows = [r for r in observations if r["retrieved_on"] == latest]
    latest_attempts = [r for r in attempts if r["retrieved_on"] == latest]
    lines = ["# Public-page evidence summary", "", f"Latest recorded research day: {latest}.", "",
             "Displayed amounts below have unverified party/class and no checkout verification.",
             "Coach minima and dated rail examples are different evidence types; they are not comparable quotes.", "",
             f"- Cities: {len(cities)}; fixed routes: {len(routes)}; route/mode checks: {len(latest_attempts)}.",
             f"- Fare rows: {len(latest_rows)}; by mode: {dict(Counter(r['mode'] for r in latest_rows))}.",
             f"- Observation statuses: {dict(Counter(r['status'] for r in latest_rows))}.",
             f"- Attempt statuses: {dict(Counter(r['status'] for r in latest_attempts))}.",
             f"- Observed research dates: {', '.join(sorted({r['retrieved_on'] for r in attempts}))}.", "",
             f"- Comparison to previous day (where recorded): {dict(Counter(r.get('comparison_to_previous_day', 'not recorded') for r in latest_rows))}.", "",
             "## Route panel", "",
             "EUR amounts are the range of displayed example amounts, not a market prediction interval.", "",
             "| ID | Direction | Group | ORS km | Band | Rail displayed EUR (unique rows) | Coach from EUR | Caveats |",
             "| --- | --- | --- | ---: | --- | --- | --- | --- |"]
    for route in routes:
        rid = route["route_id"]
        distance = distances.get(rid, {})
        km = Decimal(distance["distance_km"]) if distance.get("status") == "ok" else None
        rows = [r for r in latest_rows if r["route_id"] == rid]
        train = [r for r in rows if r["mode"] == "train"]
        bus = [r for r in rows if r["mode"] == "bus"]
        prices = [Decimal(r["displayed_fare_eur"]) for r in train]
        rail_text = f"{min(prices):.2f}-{max(prices):.2f} ({len(prices)})" if prices else "not obtained"
        coach_text = ", ".join(r["displayed_fare_eur"] for r in bus) or "not obtained"
        notes = sorted({r["status"] for r in train if r["status"] != "future_travel_display"})
        if any(r["service_class"] == "regional_or_other" for r in train):
            notes.append("regional/other services present")
        if km is None:
            notes.append("ORS unavailable")
        origin, destination = cities[route["origin_id"]]["city"], cities[route["destination_id"]]["city"]
        distance_text = f"{km:.1f}" if km is not None else "missing"
        lines.append(f"| {rid} | {origin} -> {destination} | {route['endpoint_group']} | {distance_text} | {band(km)} | {rail_text} | {coach_text} | {'; '.join(notes)} |")

    lines += ["", "## Interpretation limits", "",
              "No prediction accuracy or model coefficients are estimated here. The public-page sample",
              "does not verify one-adult second-class ticket conditions, coach departure dates or",
              "representative departure selection. Missing pages are not zero fares or proof of no service.",
              "See README.md for the protocol and findings.md for observations and next steps.", ""]
    (HERE / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Validated {len(routes)} routes, {len(attempts)} attempts and {len(observations)} fare rows.")
    print("Wrote docs/fare-study/summary.md")


if __name__ == "__main__":
    main()
