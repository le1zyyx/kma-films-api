from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status

from main.tests.base import BaseAPITestCase


class AuthenticationTests(BaseAPITestCase):
    def register_payload(self, **overrides):
        payload = {
            "username": "newuser",
            "email": "new@example.com",
            "password": "Str0ngPass!234",
            "password_check": "Str0ngPass!234",
            "first_name": "New",
            "last_name": "Viewer",
        }
        payload.update(overrides)
        return payload

    def test_registration_returns_jwt_tokens(self):
        response = self.client.post(
            reverse("api_register"), self.register_payload(), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", response.data["tokens"])
        self.assertIn("refresh", response.data["tokens"])

        user = User.objects.get(username="newuser")
        self.assertTrue(user.check_password("Str0ngPass!234"))
        self.assertEqual(user.email, "new@example.com")

    def test_registration_rejects_password_mismatch(self):
        response = self.client.post(
            reverse("api_register"),
            self.register_payload(password_check="DifferentPass!234"),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password_check", response.data)

    def test_registration_rejects_weak_password(self):
        response = self.client.post(
            reverse("api_register"),
            self.register_payload(password="123", password_check="123"),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)

    def test_registration_rejects_duplicate_username(self):
        response = self.client.post(
            reverse("api_register"),
            self.register_payload(username="owner"),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)

    def test_registration_rejects_duplicate_email(self):
        response = self.client.post(
            reverse("api_register"),
            self.register_payload(email="OWNER@example.com"),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_login_and_jwt_access(self):
        login = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "owner", "password": self.password},
            format="json",
        )

        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.assertIn("access", login.data)
        self.assertIn("refresh", login.data)

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {login.data['access']}"
        )
        profile = self.client.get(reverse("user_profile"))

        self.assertEqual(profile.status_code, status.HTTP_200_OK)
        self.assertEqual(profile.data["username"], "owner")
        self.assertEqual(profile.data["email"], "owner@example.com")

    def test_login_rejects_invalid_credentials(self):
        response = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "owner", "password": "wrong-password"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_refresh(self):
        login = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "owner", "password": self.password},
            format="json",
        )
        response = self.client.post(
            reverse("token_refresh"),
            {"refresh": login.data["refresh"]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_profile_requires_authentication(self):
        response = self.client.get(reverse("user_profile"))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_update(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            reverse("user_profile"),
            {"first_name": "Updated", "email": "updated@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.first_name, "Updated")
        self.assertEqual(self.owner.email, "updated@example.com")

    def test_profile_rejects_duplicate_email(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            reverse("user_profile"),
            {"email": "other@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_logout_blacklists_refresh_token(self):
        login = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "owner", "password": self.password},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

        logout = self.client.post(
            reverse("api_logout"),
            {"refresh": login.data["refresh"]},
            format="json",
        )
        self.assertEqual(logout.status_code, status.HTTP_200_OK)

        refresh = self.client.post(
            reverse("token_refresh"),
            {"refresh": login.data["refresh"]},
            format="json",
        )
        self.assertEqual(refresh.status_code, status.HTTP_401_UNAUTHORIZED)
