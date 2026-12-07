import io
import logging
import unittest

from pydantic import ValidationError

from backend.app.client_events import ClientEvent, log_client_event
from backend.app.db import normalize_sql_for_log


class LoggingTests(unittest.TestCase):
    def setUp(self):
        self.stream = io.StringIO()
        self.logger = logging.Logger("test_client_events")
        self.logger.setLevel(logging.INFO)
        self.logger.addHandler(logging.StreamHandler(self.stream))

    def test_auth_input_values_are_not_logged(self):
        log_client_event(
            self.logger,
            ClientEvent(
                event_type="field_change",
                page="register.html",
                field="regPass",
                value="SecretoDePrueba123",
            ),
        )
        log_client_event(
            self.logger,
            ClientEvent(
                event_type="field_change",
                page="register.html",
                field="regEmail",
                value="persona@example.com",
            ),
        )
        log_client_event(
            self.logger,
            ClientEvent(
                event_type="click",
                page="persona@example.com",
                target="persona@example.com",
            ),
        )

        output = self.stream.getvalue()
        self.assertNotIn("SecretoDePrueba123", output)
        self.assertNotIn("persona@example.com", output)
        self.assertIn("regPass", output)
        self.assertIn("unknown_page", output)

    def test_search_values_are_allowlisted_and_flexible_text_is_redacted(self):
        log_client_event(
            self.logger,
            ClientEvent(
                event_type="field_change",
                page="index.html",
                field="origin",
                value="Sevilla (SVQ)",
            ),
        )
        log_client_event(
            self.logger,
            ClientEvent(
                event_type="field_change",
                page="index.html",
                field="flexibleText",
                value=24,
            ),
        )
        log_client_event(
            self.logger,
            ClientEvent(
                event_type="field_change",
                page="index.html",
                field="origin",
                value="persona@example.com",
            ),
        )

        output = self.stream.getvalue()
        self.assertIn('"value": "SVQ"', output)
        self.assertIn('"value": "relleno"', output)
        self.assertIn('"value": "[redacted]"', output)
        self.assertNotIn("persona@example.com", output)
        self.assertNotIn("24", output)

    def test_sql_log_template_removes_literal_values(self):
        query = normalize_sql_for_log(
            "SELECT * FROM users WHERE email = 'persona@example.com' AND id = 42"
        )

        self.assertNotIn("persona@example.com", query)
        self.assertNotIn("42", query)
        self.assertIn("email = '?'", query)

    def test_client_event_rejects_oversized_value(self):
        with self.assertRaises(ValidationError):
            ClientEvent(
                event_type="field_change",
                page="index.html",
                field="origin",
                value="A" * 129,
            )


if __name__ == "__main__":
    unittest.main()
