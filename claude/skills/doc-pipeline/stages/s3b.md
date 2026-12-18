# Chặng 3b — Dựng hình, Nhạc & Xuất Timeline DaVinci Resolve (`Sonnet 5.5`)

**Đọc:** `05_Renders/HANDOVER.md`, `docs/KE_HOACH_HINH.md`, `docs/QUY_TRINH.md` `L239-L273` (nhạc), chạy `python doc.py <prj> lines` + `python doc.py <prj> pool` (**KHÔNG** mở `narration.json`, `picks.json`, `overlays.json` thô). Không vẽ hay sửa đồ họa.

## Thứ tự chạy (từ `ENGINE`)
1. Viết `04_Scripts_Code/visuals.py` + `gen_template.py` → tạo `04_Scripts_Code/script_template.md` (chọn clip `lk:*` NAS trước, rồi `px:`/`pb:`/`photo:`/`file:`; tôn trọng luật địa danh: `generic` không đứng dưới tên địa danh).
2. Kiểm lỗi & dựng kế hoạch:
   ```
   python doc.py <prj> lint
   python doc.py <prj> build
   ```
3. Nhạc & Tiếng động (gộp lệnh để giảm lượt gọi tool):
   - Nhạc chính Suno song song (tự khóa theo ngân sách; gặp `BUDGET:` exit 2 thì chuyển sang `music lib`):
     `python doc.py <prj> music make c1 "<prompt1>" c2 "<prompt2>" ...`
   - Nhạc nối kho 244 bài BGM: `python doc.py <prj> music lib <q1> / <q2>`
   - Tiếng động kho 797 SFX cục bộ (ưu tiên trước): `python doc.py <prj> sfx lib <q1> / <q2>`
   - Freesound CC0 (khi kho cục bộ thiếu): `python doc.py <prj> freesound list "q1" "q2"` rồi `freesound get n1=id1 n2=id2`
4. Viết `04_Scripts_Code/audio_spec.py` → trộn bản cuối −14 LUFS:
   ```
   python doc.py <prj> audio final
   ```
5. Xuất timeline **DaVinci Resolve** (mặc định v4.5):
   ```
   python doc.py <prj> review
   ```
   - Xuất `05_Renders/review/timeline[_vN].fcpxml` (tự parse `minidom`, tự chép `grade.cube` vào Resolve LUT, không ghi đè bản cũ).
   - *(Chỉ chạy `premiere` + `xmlcheck` nếu `film.json` đặt `"editor": "premiere"`).*

**Xong khi:** `05_Renders/review/timeline*.fcpxml` mới nhất đã parse `minidom` OK, 0 file thiếu. Ghi `HANDOVER.md` rồi dừng.
