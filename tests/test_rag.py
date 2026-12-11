import re
import tempfile
import unittest

from app.services import drugs, rag
from app.services.knowledge import DISEASE_KNOWLEDGE
from app.services.prompt import build_system_prompt

WORDS = ["triệu chứng", "nguyên nhân", "phòng", "lạnh", "bọ phấn", "luân canh", "nhà màng", "lá"]


def fake_embed(texts, task):
    """Thay Gemini trong test: đếm từ khóa, không cần mạng."""
    return [[text.lower().count(w) + 0.01 for w in WORDS] for text in texts]


class DocumentTest(unittest.TestCase):
    def test_moi_benh_deu_co_tai_lieu(self):
        covered = {chunk["label"] for chunk in rag.load_chunks()}
        for label in drugs.TABLE:
            with self.subTest(label):
                self.assertIn(label, covered)

    def test_moi_doan_deu_ghi_nguon(self):
        for chunk in rag.load_chunks():
            with self.subTest(chunk["id"]):
                self.assertTrue(chunk["source"])
                self.assertTrue(chunk["text"])

    def test_tai_lieu_khong_chua_ten_thuoc(self):
        """Tên thuốc chỉ được lấy từ bảng đăng ký, không lấy từ bài viết."""
        banned = ["mancozeb", "chlorothalonil", "cholorothanil", "metalaxyl", "propineb", "abamectin",
                  "difenoconazole", "azoxystrobin", "imidacloprid", "gốc đồng", "copper", "curzate",
                  "daconil", "antracol", "revus", "benevia", "vertimec", "kasumin", "melody", "acrobat"]
        for chunk in rag.load_chunks():
            text = chunk["text"].lower()
            for name in banned:
                with self.subTest(chunk=chunk["id"], name=name):
                    self.assertNotIn(name, text)
            self.assertIsNone(re.search(r"\d+(\.\d+)?\s?(EC|WP|SC|WG|SL|OD)\b", chunk["text"]), chunk["id"])


class SourceTest(unittest.TestCase):
    def test_moi_doan_deu_da_xac_minh(self):
        for chunk in rag.load_chunks():
            with self.subTest(chunk["id"]):
                self.assertTrue(chunk["verified"])

    def test_moi_doan_deu_co_ban_sao_nguon_tren_may(self):
        root = rag.DATA_DIR.parent
        for path in rag.DOCUMENTS_DIR.glob("*.md"):
            files = re.findall(r"^tep:(.*)$", path.read_text(encoding="utf-8"), re.M)
            for name in files:
                with self.subTest(document=path.name, source=name):
                    self.assertTrue(name.strip(), "thiếu đường dẫn bản sao")
                    self.assertTrue((root / name.strip()).is_file())

    def test_moc_suong_khoai_tay_co_doan_trieu_chung(self):
        titles = {c["title"] for c in rag.load_chunks()}
        self.assertIn("Khoai tây - Mốc sương: Triệu chứng", titles)


class RetrieveTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def search(self, label, embed=fake_embed, question="Phòng bệnh thế nào?"):
        return rag.retrieve(question, label, embed=embed, db_path=self.dir.name)

    def test_chi_lay_doan_cua_dung_benh_hoac_doan_chung_cua_cay(self):
        found = self.search("Tomato___Late_blight")
        self.assertTrue(found)
        self.assertLessEqual(len(found), rag.TOP_K)
        for chunk in found:
            self.assertIn(chunk["label"], {"Tomato___Late_blight", "chung:Cà chua"})

    def test_khoai_tay_khong_lay_nham_tai_lieu_ca_chua(self):
        for chunk in self.search("Potato___Late_blight"):
            self.assertIn(chunk["label"], {"Potato___Late_blight", "chung:Khoai tây"})

    def test_khong_co_benh_thi_khong_tra_cuu(self):
        self.assertEqual(self.search(None), [])

    def test_loi_mang_thi_tra_ve_rong_de_chatbot_van_chay(self):
        def broken(texts, task):
            raise ConnectionError("mất mạng")

        with self.assertLogs("app.services.rag", level="WARNING"):
            self.assertEqual(self.search("Tomato___Late_blight", embed=broken), [])


class AnswerTest(unittest.TestCase):
    PASSAGES = [
        {"title": "Điều kiện phát sinh", "text": "Trời lạnh, sương mù.", "source": "Nguồn A", "verified": True},
        {"title": "Triệu chứng", "text": "Vết ủng nước.", "source": "Nguồn A", "verified": True},
        {"title": "Giống", "text": "Chọn giống kháng.", "source": "Nguồn B", "verified": False},
    ]

    def test_prompt_chua_doan_tim_duoc(self):
        info = DISEASE_KNOWLEDGE["Tomato___Late_blight"]
        prompt = build_system_prompt(plant=info["plant"], disease=info["disease"], passages=self.PASSAGES)
        self.assertIn("Trời lạnh, sương mù.", prompt)

    def test_ghi_nguon_khong_lap_va_danh_dau_chua_xac_minh(self):
        self.assertEqual(rag.format_sources(self.PASSAGES),
                         "Tài liệu đã tra cứu: Nguồn A; Nguồn B (chưa xác minh)")

    def test_khong_co_doan_nao_thi_khong_ghi_nguon(self):
        self.assertEqual(rag.format_sources([]), "")


if __name__ == "__main__":
    unittest.main()
