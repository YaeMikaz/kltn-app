import unittest

from app.services.drugs import suggest


class DithaneTest(unittest.TestCase):
    def test_dithane_khong_ghi_600os(self):
        # Dithane chỉ đăng ký dạng 80WP cho các bệnh này; 600OS không liên quan
        text = " | ".join(suggest("Potato___Late_blight"))
        self.assertIn("Dithane", text)
        self.assertIn("80WP", text)
        self.assertNotIn("600OS", text)

    def test_ca_chua_suong_mai_khong_ghi_600os(self):
        text = " | ".join(suggest("Tomato___Late_blight"))
        self.assertNotIn("600OS", text)


if __name__ == "__main__":
    unittest.main()
