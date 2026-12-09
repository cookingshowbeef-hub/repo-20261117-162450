"""CANDIDATES for the film card's art direction: film styles (styles/*.json), graphics references (skill doc-gfx-styles)
and Graphics Skills (skill documentary-graphics), from keyword counts over the whole script (Vietnamese and English).

Keywords only shortlist candidates. They never decide: Claude reads the script (subject, angle, mechanisms, history and
culture, available pictures, likely graphics, emotion and pacing) and writes the art direction in the card
(docs/NHAN_KICH_BAN.md). A reference needs a strong, specific cue: "đền" or "địa hình" alone does not make a LiDAR film.
  suggest(text)          -> (film styles [(name, why)], graphics references [(slug, why)])  best first
  skill_candidates(text) -> [(gfx skill id, why)]  best first
"""
import re

FILM = {   # preset -> words that point to it; netflix-cold is the default when nothing stands out
    "noir-crime": "crime murder killer police detective heist mafia cartel prison trial conspiracy spy smuggl* kidnap* "
                  "|tội phạm|giết|sát nhân|cảnh sát|thám tử|băng đảng|nhà tù|phiên tòa|âm mưu|gián điệp|vụ án|buôn lậu|bắt cóc",
    "warm-vintage": "history historic century empire king queen emperor dynasty ancient medieval tradition village heritage "
                    "|lịch sử|thế kỷ|đế chế|nhà vua|hoàng đế|hoàng hậu|triều đại|cổ đại|trung cổ|truyền thống|làng quê|di sản|thuở",
    "clean-explainer": "technology engineering economy percent explain* mechanism* invent* algorithm* "
                       "|hoạt động như thế nào|công nghệ|kỹ thuật|hệ thống|quy trình|kinh tế|phần trăm|giải thích|cơ chế|phát minh",
    "netflix-cold": "extreme cold survival disaster mystery remote nuclear climate frozen isolated "
                    "|khắc nghiệt|giá lạnh|sinh tồn|thảm họa|bí ẩn|hẻo lánh|hạt nhân|khí hậu|băng giá|cô lập",
}
GFX = {    # the 15 references of tools/lemo_styles.py DOC_SET
    "map-explainer": "border river strait coast route country region mountain territory sea "
                     "|biên giới|dòng sông|eo biển|bờ biển|tuyến đường|quốc gia|vùng|dãy núi|lãnh thổ|vùng biển",
    "satellite-briefing": "satellite glacier desert deforestation flood melt drought sprawl "
                          "|vệ tinh|sông băng|sa mạc|phá rừng|lũ lụt|tan chảy|hạn hán|đô thị hóa",
    "archive-lighttable": "archive document letter photograph museum artifact manuscript diary "
                          "|tư liệu|tài liệu|lá thư|bức ảnh|bảo tàng|hiện vật|bản thảo|nhật ký",
    "dataviz": "percent million billion data statistics growth rate gdp temperature average "
               "|phần trăm|triệu|tỷ|số liệu|thống kê|tăng trưởng|tỷ lệ|nhiệt độ|trung bình",
    "data-physical": "tons tonnes gigawatt barrels largest biggest heaviest "
                     "|tấn|thùng dầu|lớn nhất|nặng nhất|khổng lồ",
    "dark-documentary": "space star telescope galaxy ruins cave deep unknown signal radar "
                        "|vũ trụ|ngôi sao|kính thiên văn|thiên hà|hang động|tín hiệu|chưa ai biết|sâu thẳm",
    "lidar-survey": "lidar excavation archaeolog* overgrown buried "      # survey/discovery words, not "temple" or "terrain"
                    "|lidar|quét laser|khai quật|khảo cổ|bị rừng nuốt|vùi lấp|thành phố mất tích|dưới tán rừng",
    "transit-map": "railway metro train network station highway trade route "
                   "|đường sắt|tàu điện|tàu hỏa|mạng lưới|nhà ga|cao tốc|con đường thương mại",
    "iso-infographic": "supply chain factory production assembly logistics "
                       "|chuỗi cung ứng|nhà máy|sản xuất|dây chuyền|hậu cần",
    "hardcore-info": "engine machine reactor device mechanism rocket turbine "
                     "|động cơ|máy móc|lò phản ứng|thiết bị|cơ chế|tên lửa|tua-bin",
    "visual-investigation": "crash accident explosion witness footage evidence collapse "
                            "|tai nạn|vụ nổ|nhân chứng|bằng chứng|đoạn phim|sụp đổ|rơi máy bay",
    "kino-montage": "soviet industry workers revolution collective propaganda factory "
                    "|liên xô|công nghiệp|công nhân|cách mạng|tập thể|tuyên truyền",
    "newsreel": "silent jazz depression roaring newsreel "
                "|phim câm|đại khủng hoảng|thập niên 1920|những năm 1920",
    "engraving": "species naturalist expedition botanist anatomy explorer "
                 "|loài|nhà tự nhiên học|thám hiểm|thực vật học|giải phẫu|nhà thám hiểm",
    "briefing-board": "option plan proposal bridge dam engineers project "
                      "|phương án|kế hoạch|đề xuất|cây cầu|con đập|kỹ sư|dự án",
}
SKILLS = {  # Graphics Skills (claude/skills/documentary-graphics/SKILL_REGISTRY.json): what the graphics would have to explain
    "gfx-geospatial": "map route border coast island strait region territory satellite "
                      "|bản đồ|tuyến đường|biên giới|bờ biển|hòn đảo|eo biển|vùng|lãnh thổ|vệ tinh|phía bắc|phía nam|cao nguyên",
    "gfx-cinematic-cutaway": "underground beneath inside layer tunnel section aquifer foundation "
                             "|lòng đất|bên dưới|bên trong|tầng|đường hầm|mặt cắt|mạch nước ngầm|nền móng",
    "gfx-scientific-mechanism": "mechanism process cycle flow erosion monsoon pressure heat reaction "
                                "|cơ chế|quá trình|chu trình|dòng chảy|xói mòn|gió mùa|áp suất|nhiệt|phản ứng|hoạt động như thế nào",
    "gfx-rich-editorial": "study researchers compare hypothesis evidence percent data "
                          "|nghiên cứu|nhà khoa học|so sánh|giả thuyết|lập luận|phần trăm|số liệu|thống kê",
    "gfx-projection-diorama": "model elevation terraces zones levels overview "
                              "|mô hình|độ cao|ruộng bậc thang|bậc thang|khu vực|tầng bậc|toàn cảnh",
    "gfx-macro-micro": "cell microscope molecule particle grain "
                       "|tế bào|kính hiển vi|phân tử|hạt|vi khuẩn|thu nhỏ|phóng to",
    "gfx-scientific-atlas": "species endemic anatomy botanical specimen "
                            "|loài|đặc hữu|giải phẫu|thực vật|động vật|tên khoa học|mẫu vật",
    "gfx-archival-investigation": "archive document chronicle manuscript inscription photograph witness "
                                  "|tư liệu|tài liệu|biên niên|bản thảo|văn khắc|bia đá|bức ảnh|nhân chứng|ghi chép",
}
PAIRS = {  # graphics references that suit each film style (fills the list when the script gives few clues)
    "netflix-cold": ["satellite-briefing", "dark-documentary", "map-explainer", "visual-investigation"],
    "warm-vintage": ["archive-lighttable", "newsreel", "engraving"],
    "clean-explainer": ["iso-infographic", "dataviz", "transit-map", "hardcore-info"],
    "noir-crime": ["visual-investigation", "kino-montage", "archive-lighttable"],
}
YEARS = {"newsreel": (r"\b19[0-3]\d\b", "năm 1900–1939"), "warm-vintage": (r"\b1[5-8]\d\d\b", "năm 1500–1899"),
         "engraving": (r"\b1[6-8]\d\d\b", "năm 1600–1899")}


def _count(text, words):
    en, vi = words.split("|", 1)
    hits = {}
    for w in en.split():                                   # English: whole word (+s/es); "archaeolog*" = any ending
        pat = re.escape(w[:-1]) + r"\w*" if w.endswith("*") else re.escape(w) + r"(?:s|es)?\b"
        n = len(re.findall(r"\b" + pat, text))
        w = w.rstrip("*")
        if n:
            hits[w] = n
    for w in vi.split("|"):
        n = text.count(w)
        if n:
            hits[w] = n
    return hits


def _rank(text, table, years):
    out = []
    for name, words in table.items():
        hits = _count(text, words)
        if name in years:
            n = len(re.findall(years[name][0], text))
            if n:
                hits[years[name][1]] = n
        score = sum(min(n, 6) for n in hits.values())      # one word repeated 40 times must not decide alone
        top = sorted(hits.items(), key=lambda kv: -kv[1])[:3]
        out.append((score, name, ", ".join(f"{w.strip()} ×{n}" for w, n in top)))
    return sorted(out, key=lambda x: -x[0])


def suggest(text, n_gfx=3):
    t = (text or "").lower()
    films = _rank(t, FILM, YEARS)
    best = films[0] if films[0][0] >= 6 else (0, "netflix-cold", "")
    film_list = [(best[1], f"khớp: {best[2]}" if best[2] else "mặc định (kịch bản không nghiêng hẳn về style nào)")]
    film_list += [(n, f"khớp: {w}") for s, n, w in films if n != best[1] and s >= 4][:2]
    gfx = [(n, f"khớp: {w}") for s, n, w in _rank(t, GFX, YEARS) if s >= 2][:n_gfx]
    for n in PAIRS.get(best[1], []):                       # top up with what suits the film style
        if len(gfx) >= n_gfx:
            break
        if n not in [g[0] for g in gfx]:
            gfx.append((n, f"hợp style {best[1]}"))
    return film_list, gfx


def skill_candidates(text, n=4):
    """Graphics Skills whose content the script mentions most; a shortlist for Claude, not the choice."""
    return [(n_, f"khớp: {w}") for s, n_, w in _rank((text or "").lower(), SKILLS, {}) if s >= 2][:n]
