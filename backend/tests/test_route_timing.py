import unittest
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.db import Base
from backend.app.models import Airport, Flight
from backend.app.algorithms.route_opt import compute_route


class RouteTimingTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.db = self.Session()

        origin = Airport(
            code="AAA",
            name="Origin Airport",
            city="Origin",
            country="Test",
        )
        stop = Airport(
            code="BBB",
            name="Stop Airport",
            city="Stop",
            country="Test",
        )
        destination = Airport(
            code="CCC",
            name="Destination Airport",
            city="Destination",
            country="Test",
        )
        self.db.add_all([origin, stop, destination])
        self.db.flush()

        self.db.add_all(
            [
                Flight(
                    flight_number="AB100",
                    origin_airport_id=origin.id,
                    destination_airport_id=stop.id,
                    departure_time=datetime(2026, 4, 1, 8, 0),
                    arrival_time=datetime(2026, 4, 1, 10, 0),
                    price=50,
                    airline="Test Air",
                    available_seats=10,
                ),
                Flight(
                    flight_number="BC100",
                    origin_airport_id=stop.id,
                    destination_airport_id=destination.id,
                    departure_time=datetime(2026, 4, 1, 9, 0),
                    arrival_time=datetime(2026, 4, 1, 9, 45),
                    price=10,
                    airline="Test Air",
                    available_seats=10,
                ),
                Flight(
                    flight_number="BC200",
                    origin_airport_id=stop.id,
                    destination_airport_id=destination.id,
                    departure_time=datetime(2026, 4, 1, 11, 0),
                    arrival_time=datetime(2026, 4, 1, 12, 0),
                    price=30,
                    airline="Test Air",
                    available_seats=10,
                ),
            ]
        )
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_selects_valid_continuation_instead_of_cheapest_impossible_one(self):
        results = compute_route("AAA", ["BBB", "CCC"], self.db)["results"]

        self.assertEqual(len(results), 1)
        result = results[0]
        self.assertEqual(result["route"], ["AAA", "BBB", "CCC"])
        self.assertEqual(
            [flight["flight_number"] for flight in result["flights"]],
            ["AB100", "BC200"],
        )
        self.assertEqual(result["estimated_cost"], 80)
