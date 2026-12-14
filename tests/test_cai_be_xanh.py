import unittest
from io import BytesIO

from PIL import Image

from app.services import classifier, drugs
from app.services.knowledge import DISEASE_KNOWLEDGE, find_label

CAI_CLASSES = ["healthy", "alternaria", "downy_mildew", "pest_damage", "n_deficiency", "k_deficiency"]


def png_bytes(color=(90, 160, 60)):
    buf = BytesIO()
    Image.new("RGB", (300, 300), color).save(buf, format="PNG")
    return buf.getvalue()


class KnowledgeTest(unittest.TestCase):
    def test_moi_lop_cai_be_xanh_co_tri_thuc_tieng_viet(self):
        for c in CAI_CLASSES:
            info = DISEASE_KNOWLEDGE[f"CaiBeXanh___{c}"]
            self.assertEqual(info["plant"], "Cải bẹ xanh")
            for key in ("disease", "severity", "recommendation"):
                self.assertTrue(info[key].strip(), (c, key))

    def test_find_label_tra_nguoc_duoc_cho_chatbot(self):
        info = DISEASE_KNOWLEDGE["CaiBeXanh___alternaria"]
        self.assertEqual(find_label(info["plant"], info["disease"]), "CaiBeXanh___alternaria")

    def test_khong_tu_ghi_ten_thuoc_cho_cai(self):
        # tên thuốc chỉ lấy từ danh mục chính thức (drugs.py); chưa có mục nào cho cải
        for c in CAI_CLASSES:
            self.assertFalse(drugs.has_entry(f"CaiBeXanh___{c}"))


class ClassifierTest(unittest.TestCase):
    def test_crop_cai_be_xanh_dung_model_moi(self):
        r = classifier.predict_disease(png_bytes(), crop="cai_be_xanh")
        self.assertEqual(r["plant"], "Cải bẹ xanh")
        self.assertEqual(len(r["top3"]), 3)
        for t in r["top3"]:
            self.assertTrue(t["raw_name"].startswith("CaiBeXanh___"))
            self.assertTrue(0.0 <= t["confidence"] <= 1.0)

    def test_mac_dinh_van_la_model_15_lop(self):
        r = classifier.predict_disease(png_bytes())
        self.assertNotEqual(r["plant"], "Cải bẹ xanh")
        self.assertIn("___", r["top3"][0]["raw_name"])

    def test_crop_la_bi_tu_choi(self):
        with self.assertRaises(ValueError):
            classifier.predict_disease(png_bytes(), crop="lua_nuoc")


class EndpointTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from app.main import app
        cls.client = TestClient(app)

    def post(self, crop=None):
        params = {"crop": crop} if crop else {}
        return self.client.post("/image/classify", params=params,
                                files={"file": ("a.png", png_bytes(), "image/png")})

    def test_crop_cai_be_xanh_tra_ve_200(self):
        r = self.post("cai_be_xanh")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["plant"], "Cải bẹ xanh")

    def test_khong_co_crop_van_chay_nhu_cu(self):
        r = self.post()
        self.assertEqual(r.status_code, 200, r.text)
        self.assertNotEqual(r.json()["plant"], "Cải bẹ xanh")

    def test_crop_la_tra_ve_400(self):
        self.assertEqual(self.post("lua_nuoc").status_code, 400)


if __name__ == "__main__":
    unittest.main()
