import unittest

from app.services import answer
from app.services.knowledge import DISEASE_KNOWLEDGE
from app.services.prompt import OUT_OF_SCOPE_REPLY, build_system_prompt

PASSAGES = [{"title": "T", "text": "x", "source": "Nguồn A", "verified": True}]
PEPPER = "Pepper,_bell___Bacterial_spot"


class FinalizeTest(unittest.TestCase):
    """Dòng nguồn do backend tự gắn, không trông vào LLM."""

    def test_neu_ten_thuoc_thi_luon_ghi_thong_tu(self):
        result = answer.finalize("Sử dụng thuốc Uprise SC.", PASSAGES, PEPPER)
        self.assertIn("Tên thuốc theo Danh mục", result)
        self.assertIn("75/2025/TT-BNNMT", result.split("Tên thuốc theo Danh mục")[1])

    def test_khong_neu_thuoc_thi_khong_ghi_dong_thuoc(self):
        result = answer.finalize("Hãy cắt bỏ lá bệnh.", PASSAGES, PEPPER)
        self.assertNotIn("Tên thuốc theo Danh mục", result)

    def test_ten_viet_hoi_khac_van_nhan_ra(self):
        result = answer.finalize("Dùng Curzate M8 72WP.", [], "Potato___Late_blight")
        self.assertIn("Tên thuốc theo Danh mục", result)

    def test_ghi_la_tai_lieu_da_tra_cuu(self):
        self.assertIn("Tài liệu đã tra cứu: Nguồn A", answer.finalize("Trả lời.", PASSAGES, PEPPER))

    def test_cau_tu_choi_khong_gan_nguon(self):
        self.assertEqual(answer.finalize(OUT_OF_SCOPE_REPLY, PASSAGES, PEPPER), OUT_OF_SCOPE_REPLY)

    def test_khong_co_benh_thi_giu_nguyen(self):
        self.assertEqual(answer.finalize("Tưới đủ ẩm.", [], None), "Tưới đủ ẩm.")


class ScopeRuleTest(unittest.TestCase):
    """Quy tắc phạm vi: hỏi về bệnh đã chẩn đoán thì không được từ chối."""

    def setUp(self):
        info = DISEASE_KNOWLEDGE["Tomato___Late_blight"]
        self.prompt = build_system_prompt(plant=info["plant"], disease=info["disease"])

    def test_trieu_chung_va_thoi_tiet_nam_trong_pham_vi(self):
        scope = self.prompt.split(OUT_OF_SCOPE_REPLY)[0]
        for topic in ("triệu chứng", "nguyên nhân", "thời tiết", "bệnh này"):
            with self.subTest(topic):
                self.assertIn(topic, scope)

    def test_thieu_thong_tin_thi_noi_chua_co_chu_khong_tu_choi(self):
        self.assertIn("chưa có thông tin", self.prompt)
        self.assertIn("không dùng câu từ chối", self.prompt)


if __name__ == "__main__":
    unittest.main()
