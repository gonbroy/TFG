import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-secret-key-long-enough-for-sha256",
)

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.auth import (
    RegisterRequest,
    LoginRequest,
    register,
    login,
    authenticate_user,
    verify_password,
    get_profile,
)
from backend.app.db import Base
from backend.app.models import User


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.temp_dir = temp_dir
        db_path = Path(temp_dir.name) / "registration_test.db"
        self.engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.db = self.Session()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_register_login_and_profile_data(self):
        created = register(
            RegisterRequest(email="  Persona@Example.COM  ", password="Segura123"),
            self.db,
        )

        self.assertEqual(created.email, "persona@example.com")
        self.assertEqual(self.db.query(User).count(), 1)

        stored = self.db.query(User).filter_by(email="persona@example.com").one()
        self.assertEqual(stored.email, "persona@example.com")
        self.assertNotEqual(stored.hashed_password, "Segura123")

        token = login(
            LoginRequest(email="PERSONA@example.com", password="Segura123"),
            self.db,
        )
        self.assertTrue(token["access_token"])

        authenticated = authenticate_user(
            self.db,
            "persona@example.com",
            "Segura123",
        )
        self.assertIsNotNone(authenticated)
        self.assertEqual(authenticated.email, "persona@example.com")
        profile = get_profile(authenticated)
        self.assertEqual(profile["email"], "persona@example.com")

    def test_duplicate_registration_does_not_change_password(self):
        register(
            RegisterRequest(email="dupe@example.com", password="Original123"),
            self.db,
        )

        with self.assertRaises(HTTPException) as error:
            register(
                RegisterRequest(email="DUPE@example.com", password="Distinta456"),
                self.db,
            )

        self.assertEqual(error.exception.status_code, 409)
        stored = self.db.query(User).filter_by(email="dupe@example.com").one()
        self.assertTrue(verify_password("Original123", stored.hashed_password))
        self.assertFalse(verify_password("Distinta456", stored.hashed_password))

    def test_invalid_email_and_password_are_rejected(self):
        with self.assertRaises(HTTPException) as invalid_email:
            register(
                RegisterRequest(email="correo-invalido", password="Segura123"),
                self.db,
            )
        self.assertEqual(invalid_email.exception.status_code, 422)

        with self.assertRaises(HTTPException) as short_password:
            register(
                RegisterRequest(email="valid@example.com", password="1234567"),
                self.db,
            )
        self.assertEqual(short_password.exception.status_code, 422)

        self.assertEqual(self.db.query(User).count(), 0)


if __name__ == "__main__":
    unittest.main()
