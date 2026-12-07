"""
Tests for sign-up and login (hybrid JWT: access token in JSON, refresh token in an httpOnly cookie).
python manage.py test accounts
"""

from django.conf import settings
from django.test import TestCase
from rest_framework.test import APIClient

from .models import User

COOKIE = settings.AUTH_REFRESH_COOKIE
NEW_USER = {"username": "maria", "email": "Maria@Example.com", "password": "Lisbon-trip-2026", "first_name": "Maria"}


class AuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def register_and_login(self):
        self.client.post("/api/auth/register/", NEW_USER, format="json")
        return self.client.post("/api/auth/login/", {"email": "maria@example.com", "password": NEW_USER["password"]},
                                format="json")

    def test_register_hashes_the_password_and_lowercases_the_email(self):
        response = self.client.post("/api/auth/register/", NEW_USER, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        user = User.objects.get(username="maria")
        self.assertEqual(user.email, "maria@example.com")
        self.assertNotEqual(user.password, NEW_USER["password"])  # stored as a hash
        self.assertTrue(user.check_password(NEW_USER["password"]))

    def test_register_rejects_a_duplicate_email_and_a_weak_password(self):
        self.client.post("/api/auth/register/", NEW_USER, format="json")
        again = self.client.post("/api/auth/register/", {**NEW_USER, "username": "maria2", "email": "MARIA@example.com"},
                                 format="json")
        self.assertIn("already exists", str(again.data["email"]))
        weak = self.client.post("/api/auth/register/", {**NEW_USER, "username": "x", "email": "x@x.dev",
                                                        "password": "123"}, format="json")
        self.assertIn("password", weak.data)

    def test_login_returns_an_access_token_and_hides_the_refresh_token_in_a_cookie(self):
        response = self.register_and_login()
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertNotIn("refresh", response.data)  # JavaScript never sees it
        cookie = response.cookies[COOKIE]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["path"], settings.AUTH_REFRESH_COOKIE_PATH)

    def test_wrong_password_is_401(self):
        self.client.post("/api/auth/register/", NEW_USER, format="json")
        response = self.client.post("/api/auth/login/", {"email": "maria@example.com", "password": "wrong"},
                                    format="json")
        self.assertEqual(response.status_code, 401)

    def test_me_needs_the_access_token(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)
        access = self.register_and_login().data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.data["email"], "maria@example.com")
        self.assertEqual(me.data["role"], "traveler")

    def test_refresh_rotates_the_cookie_and_logout_ends_the_session(self):
        login = self.register_and_login()
        old = login.cookies[COOKIE].value
        refreshed = self.client.post("/api/auth/refresh/")  # the test client sends the cookie like a browser
        self.assertEqual(refreshed.status_code, 200)
        self.assertIn("access", refreshed.data)
        self.assertNotEqual(refreshed.cookies[COOKIE].value, old)  # a new refresh token each time

        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 205)
        self.client.cookies[COOKIE] = refreshed.cookies[COOKIE].value  # try to reuse the logged-out token
        self.assertEqual(self.client.post("/api/auth/refresh/").status_code, 401)

    def test_refresh_without_a_cookie_is_401(self):
        self.assertEqual(self.client.post("/api/auth/refresh/").status_code, 401)
