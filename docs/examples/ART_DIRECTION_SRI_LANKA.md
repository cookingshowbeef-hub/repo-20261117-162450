> **Phương án mẫu, không phải preset.** Art Direction của phim Sri Lanka (kịch bản 45 phút, 15 địa điểm), người dùng duyệt ngày 09/12/2026.
> Dùng để xem một phương án đạt chuẩn trông thế nào: phân tích cụ thể, skill có lý do, skill chưa READY có cách làm, font đã kiểm.
> **Không** chép palette, font hay skill của nó sang phim khác. Mỗi phim tự đọc kịch bản của mình (`docs/NHAN_KICH_BAN.md`).
>
> Người dùng duyệt kèm điều kiện:
> - Giữ warm-vintage, gfx-geospatial, gfx-scientific-mechanism và bộ typography đề xuất.
> - gfx-projection-diorama **có điều kiện**: chỉ dùng khi style frame của mô hình nổi đạt design QA; không đạt thì dùng địa hình nghiêng của gfx-geospatial.
> - Skill chính và phụ là định hướng nhận diện; graphic nào cần thì nạp thêm skill (`per_graphic`).
> - Khoá nhận diện, không khoá bố cục từng graphic. Title, lower third và chapter không lặp cùng một composition.
> - Trước khi khoá: tải font và `doc.py <prj> fonts check` 0 lỗi.

# Art Direction dự kiến — SRI LANKA — HÒN ĐẢO CỦA NHIỀU THẾ GIỚI

Phương án chặng 0, **dự kiến**. Đến chặng 3, Claude được điều chỉnh theo footage, asset và nội dung thực tế nếu có lý do (ghi vào `changes`), kiểm font thật (`doc.py <prj> fonts check`), rồi chốt trong `04_Scripts_Code/gfx_skills.json`. Khoá là khoá **nhận diện** (palette, font, tinh thần title / lower third / chapter, motion), không khoá bố cục từng graphic.

- **Style phim:** `warm-vintage` (màu, nhịp, âm thanh; không quyết định kiểu đồ họa)
- **Hướng đồ họa:** Bản đồ sống của một hòn đảo. Đồ họa giải thích vì sao địa hình, gió mùa và nước tạo nên 'nhiều thế giới', bằng một mô hình địa hình ấm màu quay lại suốt 15 chặng; cơ chế nước (gió mùa, hồ chứa, kênh) được vẽ rõ; mọi thẻ số liệu ghi phạm vi. Chất liệu giấy và nét khắc, tiết chế, nhường chỗ cho âm thanh hiện trường.

## 1. Phân tích kịch bản
| Mục | Claude đọc được |
|---|---|
| Chủ đề trung tâm | Một hòn đảo nhỏ chứa nhiều 'thế giới': địa hình, gió mùa và nước chia Sri Lanka thành vùng ẩm, vùng khô, miền cao, bờ biển; mỗi nơi con người sống và để lại dấu vết theo một cách. |
| Góc nhìn khai thác | Nhân văn, quan sát và tiết chế: nhìn ra sau tấm bưu thiếp (người làm chè, người giữ nước, cư dân, người hành hương), và luôn nói rõ phạm vi của con số (huyện chứ không phải thành phố, khu nghiên cứu chứ không phải cả vườn). |
| Cơ chế / hiện tượng cần giải thích | Gió mùa gặp cao nguyên trung tâm tạo vùng ẩm tây nam và vùng khô bắc, đông nam; hồ chứa và kênh giữ, dẫn nước cho kinh đô vùng khô (vườn nước Sigiriya, Anuradhapura, Parakrama Samudra); độ cao làm khí hậu mát cho chè; miền cao giữ và phân phối nước xuống vùng thấp; các tầng rừng mưa Sinharaja; 'đặc hữu' là phạm vi phân bố bị giới hạn. |
| Yếu tố lịch sử và văn hóa | Kassapa I (477–495), nhánh bồ đề thế kỷ III TCN, Anuradhapura chấm dứt năm 993, Polonnaruwa thế kỷ XII và ảnh hưởng Chola, Kandy 1815, Bồ Đào Nha và Hà Lan ở Galle, chè thuộc địa từ 1867 với lao động gốc Nam Ấn; tiếng Sinhala và Tamil, bốn tôn giáo; nội chiến kết thúc 2009 (nhạy cảm, không phủ hình chiến tranh). |
| Tài nguyên hình ảnh có thể dùng | Footage phong cảnh và flycam các địa điểm; dữ liệu mở: địa hình SRTM, đường bờ biển Natural Earth, bản đồ ranh giới di sản UNESCO, bảng điều tra dân số 2024; ảnh vệ tinh mở (Sentinel-2) cho hồ Parakrama Samudra, vịnh Trincomalee, tường thành Galle. Bản đồ vùng mưa cần nguồn chính thức (NEEDS_ASSET), không tự vẽ số mưa. |
| Các loại graphic có khả năng xuất hiện | Bản đồ định vị và địa hình hòn đảo (mở đầu, hero); cơ chế gió mùa qua cao nguyên; tuyến hành trình 15 điểm lặp lại ở mỗi chapter; mặt cắt độ cao từ bờ biển lên Nuwara Eliya, Horton Plains, Sri Pada; sơ đồ hồ chứa và kênh vùng khô; mặt bằng di tích (trục Sigiriya, 14 mũi lũy Galle); thẻ số liệu có ghi phạm vi; bản đồ khu I Yala so với cả vườn; tầng rừng Sinharaja. |
| Cảm xúc và nhịp kể | Trầm, chiêm nghiệm, piano thưa; nhiều khoảng giữ hình 20–45 giây không lời dẫn; không cao trào giả. Đồ họa vào sau nhịp âm thanh hiện trường, rời trước khi lời dẫn tiếp, không chen vào các khoảng lặng. |

## 2. Graphics Skill
Định hướng nhận diện của cả phim, không giới hạn năng lực: graphic nào thật sự cần thì nạp thêm skill khác (ghi trong `per_graphic`).

| Vai trò | Skill | Trạng thái | Vì sao | Cách làm khi chưa READY |
|---|---|---|---|---|
| chính | gfx-geospatial | READY | Phim là một hành trình 15 điểm trên một hòn đảo, và lời giải thích cốt lõi là địa lý: bờ biển nâng thành cao nguyên, vùng ẩm và vùng khô, vị trí từng di sản. Bản đồ là sợi chỉ nối các chương. | — |
| phụ | gfx-scientific-mechanism | READY | Hai cơ chế xuyên suốt: gió mùa gặp núi chia lượng mưa, và hệ hồ chứa, kênh giữ nước cho các kinh đô vùng khô (Sigiriya, Anuradhapura, Polonnaruwa). Bộ đếm từ khoá không thấy skill này; đọc kịch bản mới thấy nước là chủ đề chính. | — |
| phụ | gfx-projection-diorama | EXPERIMENTAL | Câu mở đầu 'bản đồ phẳng không cho ta thấy điều quan trọng nhất' cần một mô hình nổi của hòn đảo, ghim các điểm theo độ cao (Sinharaja 300–1.170 m, Nuwara Eliya ~1.868 m, Sri Pada ~2.243 m). | Skill đang EXPERIMENTAL: làm bằng custom composition src/custom/IslandRelief.jsx (hillshade SRTM, nâng khối bằng tkit camAt + parallax, chất liệu texkit), có style frame và design QA. Không đạt thì dùng địa hình nghiêng của gfx-geospatial (READY). |

## 3. Tham khảo đồ họa
- `map-explainer`
- `satellite-briefing`
- `engraving`

## 4. Palette dự kiến
| Vai trò | Màu |
|---|---|
| bg | #15110C |
| ink | #F2E8D5 |
| accent | #D9822B |
| second | #5FA39A |
| land | #5C4A32 |

Nền nâu đen ấm và chữ màu giấy hợp grade warm-vintage; cam đất laterit (đất đỏ, áo cà sa, gia vị) làm màu nhấn cho điểm và tuyến đường; xanh lục lam cho nước, chủ đề xuyên suốt; nâu đất cho địa hình. Không dùng xanh băng lạnh.

## 5. Typography
| Vai trò | Font | Nguồn | Tiếng Việt | Weight | Giấy phép |
|---|---|---|---|---|---|
| display | Fraunces | Google Fonts (chặng 3: doc.py <prj> fonts get) | có | 100–900 (variable) | OFL-1.1 |
| body | Be Vietnam Pro | thư viện máy | có | 300, 400, 600, 700 | OFL-1.1 |
| editorial | Alegreya | Google Fonts (chặng 3: doc.py <prj> fonts get) | có | 400–900 (variable) | OFL-1.1 |
| data | Barlow Condensed | thư viện máy | có | 400, 600, 700, 800, 900 | OFL-1.1 |

Fraunces: serif mềm, có tính thủ công, cho title và số chương mang hơi thở di sản mà không cứng. Be Vietnam Pro: sans nhân văn vẽ cho dấu tiếng Việt, rõ trên bản đồ và lower third. Alegreya: serif kiểu bút viết, cho trích dẫn và chú thích như sổ tay hành trình. Barlow Condensed: số cao, hẹp, hợp nhãn độ cao và thẻ số liệu trên bản đồ.

## 6. Nhận diện và chuyển động
| Phần | Hướng thiết kế |
|---|---|
| Title | 'SRI LANKA' bằng Fraunces cỡ lớn, màu giấy trên footage biển; phụ đề 'Hòn đảo của nhiều thế giới' bằng Alegreya nghiêng. Hiện ra qua các đường đồng mức của hòn đảo vẽ dần rồi mờ đi, để lại chữ. |
| Lower third | Tên địa điểm bằng Be Vietnam Pro SemiBold viết hoa giãn chữ; dòng phụ bằng Barlow Condensed ghi độ cao hoặc vùng (ví dụ 'NUWARA ELIYA · ~1.868 m'); một hình đảo nhỏ có chấm cam chỉ vị trí. Chức năng L1, gọn, cùng một kiểu suốt phim. |
| Chapter | Số chương 1–15 bằng Fraunces lớn, tên nơi và tựa chương; bản đồ đảo thu nhỏ với tuyến hành trình cam kéo dài thêm một đoạn tới điểm mới ở mỗi chương, để người xem thấy mình đã đi bao xa. |
| Motion direction | Chậm và quan sát: dựng hình 1–1,5 giây, ease-in-out dài; camera trôi nhẹ trên bản đồ; đường đồng mức và tuyến đường vẽ dần; nước chuyển động rất khẽ. Không cắt theo nhịp piano. Không đặt đồ họa lên các khoảng giữ hình không lời dẫn. |

## 7. Ảnh tham khảo
- Ảnh mẫu của 3 style tham khảo: `~/.docpipe/lemo-styles/<slug>/poster.jpg` (không có trong repo).

## 8. Kiểm tra
- Đạt: không có lỗi hay cảnh báo.
