import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app


class TestSitePasswordAuth(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_health_allowed_without_login(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["status"], "ok")

    def test_unauthenticated_index_redirects_to_login(self):
        res = self.client.get("/", follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertIn("/login", res.headers["Location"])

    def test_unauthenticated_api_returns_401(self):
        res_init = self.client.get("/api/init")
        self.assertEqual(res_init.status_code, 401)
        self.assertEqual(res_init.get_json()["error"], "Unauthorized")

        res_calc = self.client.post("/api/calculate", json={"cash": 3000})
        self.assertEqual(res_calc.status_code, 401)

    def test_wrong_password_blocked(self):
        res = self.client.post("/login", data={"password": "9999"}, follow_redirects=False)
        self.assertEqual(res.status_code, 401)
        self.assertIn("비밀번호가 올바르지 않습니다", res.get_data(as_text=True))
        # 여전히 API 접근 불가
        self.assertEqual(self.client.get("/api/init").status_code, 401)

    def test_correct_password_allows_access_and_logout_locks_again(self):
        res = self.client.post("/login", data={"password": "0301"}, follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.headers["Location"], "/")

        # 로그인 후 메인 페이지 및 API 정상 접근
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/api/init").status_code, 200)

        # 로그아웃 후 다시 차단
        res_out = self.client.get("/logout", follow_redirects=False)
        self.assertEqual(res_out.status_code, 302)
        self.assertIn("/login", res_out.headers["Location"])
        self.assertEqual(self.client.get("/api/init").status_code, 401)


if __name__ == "__main__":
    unittest.main()
