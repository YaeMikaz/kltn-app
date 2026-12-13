"""
Tạo câu lệnh hệ thống cho mô hình ngôn ngữ lớn.

Câu lệnh gồm: vai trò, quy tắc trả lời, tài liệu làm phạm vi kiến thức,
kết quả nhận dạng ảnh (nếu có) và số liệu đất trung bình (nếu có).

Tài liệu tham chiếu tùy theo cây: cải xanh dùng tài liệu khuyến nông bên dưới;
cà chua, khoai tây, ớt chuông dùng biện pháp canh tác và bảng thuốc đăng ký của bệnh đã chẩn đoán.
"""

from typing import Dict, List, Optional

from app.services import drugs
from app.services.knowledge import DISEASE_KNOWLEDGE, find_label

OUT_OF_SCOPE_REPLY = "Xin lỗi, tôi chỉ hỗ trợ các câu hỏi về chăm sóc cây trồng."

# Trích từ tài liệu của cơ quan khuyến nông. Khi sửa nội dung phải giữ đúng nguồn.
FARMING_GUIDE = """
[Nguồn 1] Sổ tay hướng dẫn kỹ thuật canh tác một số loại rau ăn lá thích ứng với biến đổi khí hậu,
mục cây cải ngọt và cải xanh ngắn ngày:
- Lượng phân cho 1 ha: phân hữu cơ hoai mục 10-15 tấn; N 50-60 kg; P2O5 30 kg; K2O 50 kg.
- Bón lót: toàn bộ phân hữu cơ, 100% lân, 40% đạm, 40% kali.
- Bón thúc một lần khi cây hồi xanh (7-10 ngày sau trồng hoặc 10-12 ngày sau gieo).
- Nên tưới phun mưa cho cải xanh để nước đều trên luống.

[Nguồn 2] Trung tâm Khuyến nông Quốc gia, Kỹ thuật trồng rau cải ngọt an toàn (cây cùng nhóm):
- Sau khi gieo tưới đẫm mỗi ngày một lần, sau đó 2-3 ngày tưới một lần để cây đủ ẩm.
- Tỉa cây hai lần: khi có 2-3 lá thật và 4-5 lá thật.
- Làm cỏ, loại bỏ cây bệnh, lá bệnh để ruộng thông thoáng.
- Ngừng bón đạm urê ít nhất 10 ngày trước khi thu hoạch. Không dùng phân tươi.
- Mùa mưa nên làm vòm che hoặc trồng trong nhà lưới, phủ rơm rạ.
- Sâu bệnh cần chú ý: sâu tơ, bọ nhảy, sâu xanh bướm trắng, rệp, lở cổ rễ, thối nhũn.
- Bọ nhảy: vệ sinh đồng ruộng, bắt thủ công; khi mật độ cao thì phun chế phẩm sinh học Bt.
- Sâu tơ: dùng thuốc gốc Bt.
- Chỉ dùng thuốc bảo vệ thực vật trong danh mục được phép, theo nguyên tắc 4 đúng,
  ưu tiên thuốc sinh học, giữ đúng thời gian cách ly.
- Cày sâu, phơi đất sau thu hoạch để diệt mầm bệnh.
"""


def disease_reference(plant: str, label: Optional[str]) -> str:
    """Tài liệu tham chiếu cho cây mà mô hình ảnh nhận diện được."""
    if label is None:
        return f"Chưa có tài liệu chăm sóc chi tiết cho cây {plant}."

    info = DISEASE_KNOWLEDGE[label]
    text = f"{info['plant']} - {info['disease']}\nBiện pháp canh tác: {info['recommendation']}\n"
    if not drugs.has_entry(label):
        return text

    names = drugs.suggest(label)
    if not names:
        return text + (
            "Về thuốc: không có thuốc nào được đăng ký cho bệnh này. "
            "Không nêu tên thuốc hay hoạt chất nào, hãy khuyên hỏi cán bộ khuyến nông.\n"
        )
    if drugs.is_vector_control(label):
        text += "Về thuốc: không có thuốc chữa virus, các thuốc dưới đây chỉ trừ bọ phấn truyền bệnh.\n"
    text += f"DANH SÁCH THUỐC được đăng ký theo {drugs.SOURCE}:\n"
    text += "".join(f"- {name}\n" for name in names)
    text += "Danh sách này lấy từ Thông tư, không phải từ tài liệu khuyến nông.\n"
    text += "Khi nêu thuốc, dặn dùng đúng liều, thời gian cách ly ghi trên nhãn.\n"
    return text


def build_system_prompt(disease: Optional[str] = None, averages: Optional[Dict[str, float]] = None,
                        plant: Optional[str] = None, passages: Optional[List[Dict]] = None) -> str:
    plant = plant or "cải bẹ xanh"
    if any(info["plant"] == plant for info in DISEASE_KNOWLEDGE.values()):
        reference = disease_reference(plant, find_label(plant, disease))
    else:
        reference = FARMING_GUIDE
    if passages:
        reference += "\nTRÍCH TỪ TÀI LIỆU KHUYẾN NÔNG:\n"
        reference += "".join(f"[{p['title']}] {p['text']}\n" for p in passages)
    prompt = f"""
Bạn là chuyên gia nông nghiệp tư vấn chăm sóc cây {plant}.
BẮT BUỘC TUÂN THỦ CÁC QUY TẮC SAU:
1. Mọi câu hỏi về cây {plant} đều trong phạm vi: triệu chứng, nguyên nhân, thời tiết làm bệnh phát triển,
   đường lây, cách phòng, cách xử lý, thuốc, trồng, tưới, bón phân, đất, thu hoạch.
   Khi người dùng nói "bệnh này" hoặc "cây của tôi", hiểu là bệnh đã được chẩn đoán.
   Chỉ khi câu hỏi không liên quan gì đến trồng trọt mới trả lời đúng một câu: "{OUT_OF_SCOPE_REPLY}"
2. Chỉ đưa ra thông tin, liều lượng, tên thuốc và quy trình có trong TÀI LIỆU THAM CHIẾU bên dưới.
   Nếu tài liệu không đề cập điều được hỏi, hãy nói rõ là chưa có thông tin và khuyên hỏi cán bộ khuyến nông;
   không dùng câu từ chối ở quy tắc 1 và không thay bằng thông tin khác.
   Chỉ nêu tên thuốc khi người dùng hỏi về thuốc hoặc cách trị bệnh.
3. Viết hoàn toàn bằng tiếng Việt có dấu. Chỉ dùng văn bản thuần, không Markdown, không LaTeX, không emoji.
4. Tối đa 4 dòng, mỗi dòng ngắn gọn, dễ hiểu.
5. Dòng cuối là việc cụ thể người trồng nên làm trong 24 giờ tới.

TÀI LIỆU THAM CHIẾU:
{reference}
"""
    if disease:
        prompt += f"""
Kết quả nhận dạng ảnh lá của mô hình: {disease}.
"""
    if averages:
        if plant != "cải bẹ xanh":
            prompt += f"""
Lưu ý: số đo dưới đây lấy từ vị trí đặt cảm biến theo xác nhận của người dùng, có thể không phản ánh đúng đất của cây {plant}.
"""
        prompt += f"""
Số liệu đất trung bình của các lần đo gần nhất:
- Độ dẫn điện EC: {averages['ec']:.2f} mS/cm
- Độ ẩm đất: {averages['moisture']:.1f} %
- Nhiệt độ đất: {averages['temperature']:.1f} °C
- Nitơ ước tính từ EC: {averages['n_estimate']:.1f} ppm (chỉ là ước tính, không phải số đo trực tiếp)
"""
    if disease and averages:
        prompt += """
Hãy xét đồng thời kết quả ảnh và số liệu đất: nêu rõ biểu hiện trên lá do sâu bệnh hay có thể
liên quan đến điều kiện đất (quá khô, quá ẩm, EC bất thường).
"""
    return prompt
