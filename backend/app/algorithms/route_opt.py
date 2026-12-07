from itertools import permutations
from typing import List, Dict, Optional, Tuple
from sqlalchemy.orm import Session, joinedload

import backend.app.models as models


def _build_flight_map(db: Session) -> Dict[Tuple[str, str], List[models.Flight]]:
    flights = (
        db.query(models.Flight)
        .options(
            joinedload(models.Flight.origin_airport),
            joinedload(models.Flight.destination_airport),
        )
        .all()
    )

    flight_map: Dict[Tuple[str, str], List[models.Flight]] = {}
    for flight in flights:
        key = (flight.origin_airport.code, flight.destination_airport.code)
        flight_map.setdefault(key, []).append(flight)

    for candidates in flight_map.values():
        candidates.sort(key=lambda flight: (flight.departure_time, flight.price))

    return flight_map


def get_cheapest_flight(db: Session, origin_code: str, destination_code: str):
    candidates = _build_flight_map(db).get((origin_code, destination_code), [])
    return min(candidates, key=lambda flight: flight.price) if candidates else None


def _cheapest_feasible_itinerary(
    route: List[str],
    flight_map: Dict[Tuple[str, str], List[models.Flight]],
) -> Optional[Tuple[float, List[models.Flight]]]:
    legs = [
        flight_map.get((route[index], route[index + 1]), [])
        for index in range(len(route) - 1)
    ]

    if not legs:
        return 0, []
    if any(not candidates for candidates in legs):
        return None

    states = [(flight, flight.price, [flight]) for flight in legs[0]]

    for candidates in legs[1:]:
        next_states = []
        for flight in candidates:
            feasible_previous = [
                state
                for state in states
                if state[0].arrival_time <= flight.departure_time
            ]
            if not feasible_previous:
                continue

            _, previous_cost, previous_itinerary = min(
                feasible_previous,
                key=lambda state: state[1],
            )
            next_states.append(
                (
                    flight,
                    previous_cost + flight.price,
                    previous_itinerary + [flight],
                )
            )

        states = next_states
        if not states:
            return None

    _, total_cost, itinerary = min(states, key=lambda state: state[1])
    return total_cost, itinerary


def compute_route(origin: str, destinations: List[str], db: Session) -> Dict:
    results = []
    flight_map = _build_flight_map(db)

    for perm in permutations(destinations):
        route = [origin] + list(perm)
        itinerary = _cheapest_feasible_itinerary(route, flight_map)
        if itinerary is None:
            continue

        total_cost, selected_flights = itinerary
        flight_details = [
            {
                "from": route[index],
                "to": route[index + 1],
                "flight_number": flight.flight_number,
                "price": flight.price,
                "airline": flight.airline,
                "departure_time": str(flight.departure_time),
                "arrival_time": str(flight.arrival_time),
            }
            for index, flight in enumerate(selected_flights)
        ]

        results.append({
            "route": route,
            "estimated_cost": total_cost,
            "note": "Ruta calculada con vuelos de la BD",
            "flights": flight_details
        })

    results.sort(key=lambda x: x["estimated_cost"])

    return {
        "results": results
    }