# 3D ASSET SPECIFICATION: STYLIZED GUPPY FISH (CÁ BẢY MÀU)

- **Asset Name:** `cabaymau` (Stylized Toy Fish / Low-Mid Poly Smooth)
- **Project / Pipeline:** Google Antigravity (`dabien`)
- **Reference Files:** `cabaymau v1.png` (Color Palette), `cabaymau.png` (Multi-view Turnaround: Front, Back, Left, Right, Top, Bottom, 3/4)

---

## 1. MÔ TẢ TỔNG QUAN & PHONG CÁCH (CHARACTER DESCRIPTION)
- **Hình dáng tổng thể:** Cá bảy màu (guppy) phong cách đồ chơi 3D (toy/stylized), thân thuôn tròn về phía đuôi, bề mặt trơn láng, bo mềm các cạnh (soft bevel / smooth shading), không có các mặt phẳng sắc nhọn kiểu low-poly thô.
- **Tối giản chi tiết:**
  - **Không có** vảy cá (scales).
  - **Không có** mang cá (gills).
  - **Không có** miệng (mouth).
  - **Không có** xương vây / đường gân kẻ trên vây và đuôi.
- **Các bộ phận cấu thành:**
  1. **Thân chính (Main Body):** Chia làm 3 mảng màu ranh giới rõ ràng theo chiều dọc từ đầu đến cuống đuôi (Đầu vàng -> Thân trước xanh mòng két -> Thân sau xanh lam).
  2. **Mắt (Eyes - x2):** Hình tròn dẹt/cầu lồi gắn đối xứng hai bên đầu. Gồm vòng ngoài trắng dày và con ngươi đen bên trong.
  3. **Vây lưng (Dorsal Fin - x1):** Dạng vòm bo tròn mềm mại, gắn dọc sống lưng (chủ yếu nằm trên vùng thân trước và kéo nhẹ sang thân sau).
  4. **Vây ngực (Pectoral Fins - x2):** Nhỏ, hình giọt nước/bầu dục dẹt, gắn đối xứng hai bên vùng thân trước (ngay dưới ranh giới đầu vàng).
  5. **Vây bụng (Pelvic Fins - x2):** Dạng dải thuôn dài, hướng chéo xuống dưới và ra sau, gắn đối xứng mặt dưới vùng thân trước.
  6. **Vây hậu môn (Anal Fin - x1):** Mảnh, bo lượn nhẹ, gắn mặt dưới ranh giới giữa thân trước và thân sau.
  7. **Đuôi (Caudal Fin - x1):** Xòe rộng hình quạt/trái tim bo tròn ở 2 thùy trên-dưới, nối mượt với cuống đuôi.

---

## 2. BẢNG MÃ MÀU & VẬT LIỆU (COLOR PALETTE & MATERIALS)

| Bộ phận | Tên màu | Mã Hex | Mã RGB | Ghi chú vùng áp dụng |
| :--- | :--- | :--- | :--- | :--- |
| **Đầu (Head)** | Yellow (Vàng) | `#F5B41A` | `245, 180, 26` | Toàn bộ phần mũi đến hết vùng mắt |
| **Thân trước (Front Body)** | Dark Teal (Xanh mòng két) | `#104D5B` | `16, 77, 91` | Khoảng giữa thân (gắn vây ngực, bụng) |
| **Thân sau (Rear Body)** | Cyan Blue (Xanh lam) | `#1DC2EB` | `29, 194, 235` | Từ sau thân giữa đến cuống đuôi |
| **Đuôi (Tail Fin)** | Orange (Cam) | `#F95E05` | `249, 94, 5` | Toàn bộ vây đuôi lớn (màu trơn) |
| **Vây & Tròng mắt trắng** | White (Trắng xanh nhạt) | `#FFFFFF` | `255, 255, 255` | Toàn bộ vây lưng, ngực, bụng, hậu môn & viền mắt |
| **Con ngươi (Pupil)** | Black (Đen) | `#18191B` | `24, 25, 27` | Tâm mắt tròn hai bên |

- **Thông số vật liệu (PBR / Shader):**
  - **Surface Finish:** Nhựa mờ / Đồ chơi mịn (Soft Matte Plastic / Clay-like).
  - **Roughness:** `0.55 - 0.65` (thân và vây), `0.25 - 0.35` (riêng con ngươi đen `#18191B` tạo độ bóng nhẹ bắt sáng).
  - **Metallic:** `0.0` (phi kim).

---

## 3. TỌA ĐỘ & QUY ƯỚC ĐẶT MÔ HÌNH (COORDINATES & TRANSFORM)
- **Hệ trục tọa độ chuẩn (Right-Handed, Y-Up):**
  - **Trục `Z` (Forward/Back):** Mũi cá hướng về phía **`+Z`** (hoặc theo chuẩn engine đích), đuôi hướng về **`-Z`**.
  - **Trục `Y` (Up/Down):** Vây lưng hướng lên **`+Y`**, bụng và vây bụng hướng xuống **`-Y`**.
  - **Trục `X` (Left/Right):** Đối xứng hoàn toàn qua mặt phẳng **`X = 0`**.
- **Gốc tọa độ (Pivot / Origin Point):**
  - Đặt tại tâm khối thân cá: `(0, 0, 0)` (để thuận tiện làm animation bơi lội/lắc đuôi và gắn vào hệ thống bơi tự do dưới nước).
  - *Lưu ý nếu đặt trưng bày trên mặt phẳng:* Dùng Offset nâng `Y` sao cho điểm thấp nhất của vây bụng chạm mặt sàn `Y = 0`.
- **Kích thước tham chiếu (Scale & Proportions):**
  - **Scale:** `(1.0, 1.0, 1.0)` (áp dụng Freeze/Apply Transformations).
  - **Tỷ lệ khung bao (Bounding Box Ratio):** Dài (`Z`) : Cao (`Y`) : Rộng (`X`) xấp xỉ **`3.0 : 1.35 : 0.85`** (tính cả vây và đuôi).
  - **Phân chia chiều dài thân (không tính đuôi):** Đầu vàng ~`30%` | Thân xanh mòng két ~`38%` | Thân xanh lam ~`32%`.

---

## 4. QUY TẮC CHỐNG VỠ HÌNH & CHỐNG XUYÊN KHỐI (ANTI-DISTORTION & TOPOLOGY RULES)
1. **Giữ đúng khối mượt (No Faceted Artifacts):** Bật **Smooth Shading** kết hợp lưới quad đều nhau (Subdivision vừa đủ). Không dùng Auto-Smooth góc gắt làm gãy mặt phản sáng trên thân cá.
2. **Độ dày vây (Solidify / Non-Zero Thickness):**
   - Toàn bộ vây lưng, vây ngực, vây bụng, vây hậu môn và đuôi **phải có độ dày khối thực** (không làm dạng mặt phẳng 1 lớp `single plane` để tránh lỗi mất mặt / backface culling và lỗi bóng đổ khi xoay camera).
   - Mép vây bo tròn (bevel/capsule edge), không vuốt nhọn sắc như lưỡi dao.
3. **Chống xuyên thấu (No Clipping / Intersection):**
   - **Mắt:** Viền mắt trắng `#FFFFFF` ôm khít theo độ cong của đầu vàng `#F5B41A`; con ngươi đen `#18191B` đặt lồi nhẹ ra ngoài tròng trắng một khoảng tối thiểu để không bị hiện tượng nhấp nháy bề mặt (**Z-fighting**).
   - **Ranh giới màu thân:** Chia UV / Vertex Color hoặc gán Material Slot theo vòng lưới (edge loop) sắc nét giữa `#F5B41A`, `#104D5B`, `#1DC2EB` và `#F95E05` — không để màu bị lem hoặc răng cưa.
   - **Khớp nối vây & thân:** Gốc vây cắm nhẹ vào thân vừa đủ để không tạo khe hở khi nhìn ở góc cận (`Left`, `Right`, `Top`, `Bottom`), nhưng giữ lưới sạch và đối xứng.
4. **Tính đối xứng (Symmetry Lock):** Bắt buộc dùng Mirror theo trục `X` cho thân, mắt, vây ngực, vây bụng và đuôi; đảm bảo góc `Left View` và `Right View` khớp nhau tuyệt đối.

---

## 5. GHI CHÚ BỔ SUNG CHO ANTIGRAVITY / EXPORT
- **Định dạng xuất:** `.glb` / `.gltf` hoặc `.fbx` (tùy quy chuẩn scene trong `dabien`).
- **Tối ưu lưới (Polycount gợi ý):** Giữ mức gọn nhẹ (khoảng `2,000 - 6,000 tris` cho asset dạng smooth toy) để đảm bảo mượt trong cảnh có nhiều cá bơi cùng lúc.
- **Đặt tên Hierarchy gợi ý:**
  - `cabaymau_root`
    - `cabaymau_body`
    - `cabaymau_eye_L` / `cabaymau_eye_R`
    - `cabaymau_fin_dorsal`
    - `cabaymau_fin_pectoral_L` / `cabaymau_fin_pectoral_R`
    - `cabaymau_fin_pelvic_L` / `cabaymau_fin_pelvic_R`
    - `cabaymau_fin_anal`
    - `cabaymau_tail`