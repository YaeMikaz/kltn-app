import json
import unittest
from pathlib import Path

from app.services.knowledge import DISEASE_KNOWLEDGE, get_disease_info
from app.services.prompt import build_system_prompt

TABLE = json.loads(
    (Path(__file__).parents[1] / "data" / "thuoc_dang_ky.json").read_text(encoding="utf-8")
)["benh"]


def prompt_for(label):
    info = DISEASE_KNOWLEDGE[label]
    # Giống dữ liệu app mobile gửi lên: tên tiếng Việt, không phải nhãn gốc
    return build_system_prompt(plant=info["plant"], disease=info["disease"])


class PromptTest(unittest.TestCase):
    def test_benh_co_thuoc_thi_dua_thuoc_dang_ky_vao_prompt(self):
        prompt = prompt_for("Tomato___Late_blight")
        self.assertIn("Infinito 687.5SC", prompt)
        self.assertIn("75/2025/TT-BNNMT", prompt)

    def test_ca_chua_khong_dung_tai_lieu_cai_xanh(self):
        self.assertNotIn("cải ngọt", prompt_for("Tomato___Late_blight"))

    def test_benh_khong_co_thuoc_thi_noi_ro(self):
        prompt = prompt_for("Tomato___Leaf_Mold")
        self.assertIn("không có thuốc nào được đăng ký", prompt)
        self.assertNotIn("DANH SÁCH THUỐC", prompt)

    def test_virus_chi_co_thuoc_tru_bo_phan(self):
        prompt = prompt_for("Tomato___Tomato_Yellow_Leaf_Curl_Virus")
        self.assertIn("không có thuốc chữa virus", prompt)
        self.assertIn("Benevia", prompt)

    def test_cay_khoe_khong_goi_y_thuoc(self):
        self.assertNotIn("DANH SÁCH THUỐC", prompt_for("Tomato___healthy"))

    def test_cai_xanh_giu_nguyen_tai_lieu_khuyen_nong(self):
        prompt = build_system_prompt()
        self.assertIn("cải bẹ xanh", prompt)
        self.assertIn("cải ngọt", prompt)


class RecommendationTest(unittest.TestCase):
    """Phần khuyến nghị hiện trên màn hình chẩn đoán."""

    def test_neu_thuoc_dang_ky_kem_dan_doc_nhan(self):
        text = get_disease_info("Tomato___Late_blight")["recommendation"]
        self.assertIn("Infinito 687.5SC", text)
        self.assertIn("nhãn", text)

    def test_benh_khong_co_thuoc_thi_noi_ro(self):
        for label in ("Tomato___Leaf_Mold", "Tomato___Septoria_leaf_spot",
                      "Tomato___Target_Spot", "Tomato___Tomato_mosaic_virus"):
            with self.subTest(label):
                self.assertIn("Chưa có thuốc", get_disease_info(label)["recommendation"])

    def test_virus_xoan_vang_la_do_bo_phan_khong_phai_bo_tri(self):
        text = get_disease_info("Tomato___Tomato_Yellow_Leaf_Curl_Virus")["recommendation"]
        self.assertIn("bọ phấn trắng", text)
        self.assertNotIn("bọ trĩ", text)

    def test_khong_con_hoat_chat_viet_tay(self):
        hand_written = ("Mancozeb", "Chlorothalonil", "Metalaxyl", "Imidacloprid", "Abamectin",
                        "Azoxystrobin", "Difenoconazole", "gốc đồng", "Copper")
        for label, info in DISEASE_KNOWLEDGE.items():
            for name in hand_written:
                with self.subTest(label=label, name=name):
                    self.assertNotIn(name, info["recommendation"])

    def test_cay_khoe_khong_nhac_thuoc(self):
        self.assertNotIn("Thuốc", get_disease_info("Potato___healthy")["recommendation"])


class SuggestionTest(unittest.TestCase):
    def test_moi_thuoc_goi_y_deu_nam_trong_bang_cua_dung_benh(self):
        from app.services.drugs import suggest

        for label, entry in TABLE.items():
            # Tên hiển thị bỏ ", 600OS" của Dithane (xem drugs.suggest)
            registered = {t["ten_thuong_pham"].replace(", 600OS", "") for t in entry["thuoc"]}
            names = suggest(label)
            with self.subTest(label):
                self.assertLessEqual(len(names), 4)
                self.assertEqual(bool(names), bool(registered))
                for name in names:
                    self.assertIn(name.split(" (chỉ dạng")[0], registered)

    def test_ghi_ro_dang_thuoc_duoc_dang_ky(self):
        from app.services.drugs import suggest

        # Antracol bán cả 70WP và 70WG nhưng chỉ 70WP đăng ký cho cà chua
        self.assertIn("Antracol 70WP, 70WG (chỉ dạng 70WP)", suggest("Tomato___Early_blight"))


if __name__ == "__main__":
    unittest.main()
