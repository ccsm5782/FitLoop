from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()

SIGNUP_URL = "/api/auth/signup/"
TOKEN_URL = "/api/auth/token/"
REFRESH_URL = "/api/auth/token/refresh/"
ME_URL = "/api/auth/me/"
GOOD_PASSWORD = "fitloop1234!"


def signup_payload(**overrides):
    data = {
        "username": "minsu",
        "nickname": "민수",
        "password": GOOD_PASSWORD,
        "password_confirm": GOOD_PASSWORD,
    }
    data.update(overrides)
    return data


class SignupTests(APITestCase):
    def test_signup_returns_user_without_password(self):
        res = self.client.post(SIGNUP_URL, signup_payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(set(res.data), {"id", "username", "nickname"})

    def test_password_confirm_mismatch(self):
        res = self.client.post(SIGNUP_URL, signup_payload(password_confirm="different1!"), format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password_confirm", res.data)

    def test_weak_password_rejected(self):
        for weak in ["12345678", "password"]:
            res = self.client.post(
                SIGNUP_URL, signup_payload(password=weak, password_confirm=weak), format="json"
            )
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST, weak)
            self.assertIn("password", res.data)

    def test_password_similar_to_username_rejected(self):
        res = self.client.post(
            SIGNUP_URL,
            signup_payload(username="fitloopuser", password="fitloopuser", password_confirm="fitloopuser"),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_username_and_nickname_messages(self):
        self.client.post(SIGNUP_URL, signup_payload(), format="json")
        res = self.client.post(SIGNUP_URL, signup_payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            res.data, {"username": ["이미 쓰고 있는 아이디예요."], "nickname": ["이미 쓰고 있는 닉네임이에요."]}
        )

    def test_username_with_space_rejected(self):
        res = self.client.post(SIGNUP_URL, signup_payload(username="min su"), format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", res.data)

    def test_signup_ignores_stale_token(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer expired.or.invalid")
        res = self.client.post(SIGNUP_URL, signup_payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)


class TokenTests(APITestCase):
    def setUp(self):
        User.objects.create_user(username="minsu", nickname="민수", password=GOOD_PASSWORD)

    def test_login_then_me(self):
        res = self.client.post(TOKEN_URL, {"username": "minsu", "password": GOOD_PASSWORD}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("refresh", res.data)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        me = self.client.get(ME_URL)
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data["nickname"], "민수")

    def test_me_requires_token(self):
        self.assertEqual(self.client.get(ME_URL).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_wrong_password(self):
        res = self.client.post(TOKEN_URL, {"username": "minsu", "password": "wrong-pass1!"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_returns_new_access(self):
        tokens = self.client.post(TOKEN_URL, {"username": "minsu", "password": GOOD_PASSWORD}, format="json").data
        res = self.client.post(REFRESH_URL, {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)
