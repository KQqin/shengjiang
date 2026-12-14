#!/usr/bin/env python
"""十二月党日专题课件生成（独立链路，不改动主 Agent / Skill 注册）。

用法（在 server 目录）：
  py -3.12 -B tools/party_day_lesson.py
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(ROOT))

import config  # noqa: E402,F401
from agent.llm import MOCK, chat_json, health_info, strict_json_schema  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

SOURCE_PACK = REPO / "shared" / "party_day_dec" / "source_pack.json"
OUT_DIR = Path(r"c:\Users\覃均昊\Desktop\1.0\造个新号") / "经济贸易学院十二月党日活动"


class SlidePage(BaseModel):
    page_no: int
    title: str
    timing_sec: int = Field(ge=30, le=90)
    speaker_notes: str
    screen_bullets: list[str] = Field(min_length=2, max_length=6)
    board: str
    layout: str
    image_suggestion: str = ""
    source_hint: str = ""


class VideoCue(BaseModel):
    title: str
    url: str
    why: str
    play_tip: str


class PartyDayCourse(BaseModel):
    course_title: str
    organizer: str
    total_graphic_minutes: int
    learning_goals: list[str] = Field(min_length=3, max_length=5)
    flow_summary: list[str] = Field(min_length=4, max_length=8)
    pages: list[SlidePage] = Field(min_length=10, max_length=14)
    videos: list[VideoCue] = Field(min_length=2, max_length=4)
    reflection_prompts: list[str] = Field(min_length=3, max_length=6)
    closing: str
    teaching_tips: list[str] = Field(default_factory=list)


SYSTEM = """你是高校主题党日图文课件编剧，不是游戏配置生成器。
硬性要求：
1. 只输出合法 JSON。
2. 面向经济贸易学院师生党员，图文授课约10分钟，页数10-14。
3. 口语化、大屏友好；每页 speaker_notes 可直接口播，screen_bullets 短。
4. 三主题必须齐全且前后贯通，落到经贸学院学习与实践。
5. 不编造未核验的精确数字、文件号；重要表述紧扣给定资料要点。
6. layout 用简短中文描述排版，如「左文右图」「上标题下三栏要点」。
7. videos 优先选用给定视频清单；reflection_prompts 便于现场谈心得。
"""


def build_user(pack: dict) -> str:
    return (
        "请生成十二月党日图文课件完整 JSON。\n"
        f"课程标题：{pack['course_title']}\n"
        f"对象：{pack['audience']}\n"
        f"时长：图文约{pack['duration_plan']['graphic_minutes']}分钟，随后视频与心得。\n"
        f"三主题：{json.dumps(pack['themes'], ensure_ascii=False)}\n"
        f"结构参照：{json.dumps(pack['structure_reference'], ensure_ascii=False)}\n"
        f"资料要点：{json.dumps(pack['sources'], ensure_ascii=False)}\n"
        f"视频候选：{json.dumps(pack['videos'], ensure_ascii=False)}\n"
        f"配图提示：{json.dumps(pack['image_hints'], ensure_ascii=False)}\n"
        f"补充：{pack['llm_brief']}\n"
        "页序建议：封面→目标流程→五中全会2-3页→APEC2页→孙中山2页→三题贯通→视频页→心得收束。\n"
        "timing_sec 合计约 540-660 秒。"
    )


def mock_course(pack: dict) -> dict:
    return {
        "course_title": pack["course_title"],
        "organizer": "经济贸易学院党组织",
        "total_graphic_minutes": 10,
        "learning_goals": [
            "把握二十届五中全会关于持之以恒推进全面从严治党的核心要义",
            "理解建设亚太共同体的四个坚持与四大支柱，联系经贸专业学习",
            "学习继承发扬孙中山先生宝贵精神，厚植爱国奋斗情怀",
        ],
        "flow_summary": [
            "图文领学约10分钟",
            "选播1-2个权威视频",
            "党员交流心得",
            "主持人小结",
        ],
        "pages": [
            {
                "page_no": 1,
                "title": "封面：经济贸易学院十二月党日",
                "timing_sec": 40,
                "speaker_notes": "同学们、同志们，今天我们开展十二月党日活动，围绕近期三场重要讲话精神，把理论学习落到经贸学子的责任上。",
                "screen_bullets": ["经济贸易学院十二月党日", "学思想 · 强党性 · 促担当", "图文领学 + 视频 + 心得"],
                "board": "学思想｜强党性｜促担当",
                "layout": "居中大标题，下方三主题一行字",
                "image_suggestion": "红底党旗元素 + 学院名称",
                "source_hint": "活动自拟",
            }
        ]
        + _fill_pages(),
        "videos": [
            {
                "title": pack["videos"][0]["title"],
                "url": pack["videos"][0]["url"],
                "why": pack["videos"][0]["why"],
                "play_tip": "图文结束后首播，约数分钟微视频",
            },
            {
                "title": pack["videos"][1]["title"],
                "url": pack["videos"][1]["url"],
                "why": pack["videos"][1]["why"],
                "play_tip": "可选第二段，或节选新闻联播报道",
            },
        ],
        "reflection_prompts": [
            "结合本职学习，你对“增强党性”最有感触的一点是什么？",
            "开放融通、经贸支柱对经贸学院学生意味着什么？",
            "如何把爱国奋斗落到本学期一件具体行动上？",
        ],
        "closing": "把严的要求内化于心，把开放合作的本领外化于行，把爱国奋斗写进日常。",
        "teaching_tips": ["佩戴党员徽章，会场悬挂党旗", "视频优先学习强国/新华社/央视网权威版本"],
    }


def _fill_pages() -> list[dict]:
    titles = [
        (2, "今天学什么：三主题一条线", 45, "先亮目标：从严治党守初心，开放合作强本领，爱国奋斗担使命。"),
        (3, "二十届五中全会：为什么“持之以恒”", 55, "全会聚焦持之以恒推进全面从严治党。越是事业向前，越不能松劲歇脚。"),
        (4, "抓住根本：增强党性", 55, "增强党性是根本性任务。对经贸学子，公私二字就是尺子。"),
        (5, "落到支部：严的基调怎么守", 50, "从学习、纪律、作风三处见行动，不做旁观者。"),
        (6, "APEC：建设亚太共同体", 55, "四个坚持：和衷共济、开放融通、开拓创新、包容发展。"),
        (7, "四大支柱与经贸学院", 55, "经贸、联通、创新、发展四大支柱，直接关联我们的专业坐标。"),
        (8, "纪念孙中山先生诞辰160周年", 50, "最好的纪念是学习、继承、发扬宝贵精神。"),
        (9, "六种宝贵精神速览", 55, "爱国救国、心系民众、追求真理、百折不挠、倡导团结、胸怀天下。"),
        (10, "三题贯通：经贸学子怎么做", 50, "把三场学习合成一条行动线：守纪律、强本领、担使命。"),
        (11, "视频学习：看什么", 40, "接下来播放权威短视频，带着问题看。"),
        (12, "心得交流与收束", 45, "请结合岗位与学业谈体会，主持人作简要小结。"),
    ]
    pages = []
    for no, title, sec, notes in titles:
        pages.append(
            {
                "page_no": no,
                "title": title,
                "timing_sec": sec,
                "speaker_notes": notes,
                "screen_bullets": [title, "要点一", "要点二", "要点三"],
                "board": title.split("：")[-1][:18],
                "layout": "上标题，中要点，下板书条",
                "image_suggestion": "通稿图或关键词板书",
                "source_hint": "学习强国/新华社/政府网",
            }
        )
    return pages


def _black_run(run, size: int = 12, bold: bool = False) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    run.bold = bold
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    run.font.name = "宋体"
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    for key in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rFonts.set(qn(key), "宋体")
    color = rPr.find(qn("w:color"))
    if color is None:
        color = OxmlElement("w:color")
        rPr.append(color)
    color.set(qn("w:val"), "000000")
    if color.get(qn("w:themeColor")):
        del color.attrib[qn("w:themeColor")]


def _add_text(doc, text: str, *, size: int = 12, bold: bool = False, center: bool = False, space_after: int = 6):
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(0)
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    _black_run(run, size=size, bold=bold)
    return p


def _force_black_styles(doc) -> None:
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    for style in doc.styles:
        try:
            style.font.color.rgb = RGBColor(0, 0, 0)
            style.font.name = "宋体"
            style.font.size = Pt(12)
            rPr = style.element.get_or_add_rPr()
            rFonts = rPr.find(qn("w:rFonts"))
            if rFonts is not None:
                for key in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                    rFonts.set(qn(key), "宋体")
        except (AttributeError, ValueError):
            continue


def _page_images(folder: Path) -> dict[int, list[tuple[Path, str]]]:
    img = folder / "images"
    video = folder / "videos" / "建设亚太共同体-习主席提出务实倡议.mp4"
    mapping: dict[int, list[tuple[Path, str]]] = {}
    pairs = {
        3: [(img / "plenum_0.jpg", "图：二十届五中全会现场。新华社记者 谢环驰 摄（新华网）")],
        6: [(img / "apec_speech_0.jpg", "图：习近平在深圳主持 APEC 第三十三次领导人非正式会议并讲话。新华社记者 殷博古 摄")],
        7: [(img / "apec_video_0.jpg", "图：新华社微视频《建设亚太共同体，习主席提出务实倡议》画面")],
        8: [(img / "sun_0.jpg", "图：纪念孙中山先生诞辰160周年大会。新华社记者 岳月伟 摄")],
        9: [(img / "sun_1.jpg", "图：纪念大会现场。新华社记者 谢环驰 摄")],
        11: [
            (img / "apec_video_0.jpg", "视频1封面：建设亚太共同体（文件已放入本文件夹 videos）"),
            (img / "sun_0.jpg", "视频2画面参照：纪念孙中山先生诞辰160周年大会（央视网在线播放）"),
        ],
    }
    for no, items in pairs.items():
        kept = [(p, cap) for p, cap in items if p.is_file()]
        if kept:
            mapping[no] = kept
    mapping["_video"] = video if video.is_file() else None  # type: ignore[assignment]
    return mapping


def write_word(course: dict, pack: dict, path: Path) -> None:
    from docx import Document
    from docx.shared import Cm, Inches

    doc = Document()
    _force_black_styles(doc)
    section = doc.sections[0]
    section.top_margin = Cm(1.8)
    section.bottom_margin = Cm(1.8)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)

    folder = path.parent
    pictures = _page_images(folder)
    video_file = pictures.get("_video")

    _add_text(doc, course["course_title"], size=18, bold=True, center=True, space_after=8)
    _add_text(doc, f"主办：{course.get('organizer', '经济贸易学院党组织')}", size=12)
    _add_text(doc, f"图文授课：约 {course.get('total_graphic_minutes', 10)} 分钟　｜　之后：视频 + 心得", size=12)
    _add_text(doc, "用法：每一页先看【投屏】，照着做幻灯片；【口播】给主讲人念。配图已插入对应页。", size=12)

    _add_text(doc, "学习目标", size=16, bold=True, space_after=4)
    for i, g in enumerate(course["learning_goals"], 1):
        _add_text(doc, f"{i}. {g}", size=12)

    _add_text(doc, "整场流程", size=16, bold=True, space_after=4)
    for i, step in enumerate(course["flow_summary"], 1):
        _add_text(doc, f"{i}. {step}", size=12)

    _add_text(doc, "逐页内容", size=16, bold=True, space_after=4)
    for page in sorted(course["pages"], key=lambda x: x["page_no"]):
        doc.add_page_break()
        _add_text(
            doc,
            f"第 {page['page_no']} 页　约 {page['timing_sec']} 秒",
            size=12,
            bold=True,
        )
        _add_text(doc, page["title"], size=16, bold=True, space_after=8)
        _add_text(doc, "【投屏】大屏只放下面这几行", size=13, bold=True, space_after=2)
        for i, bullet in enumerate(page.get("screen_bullets", []), 1):
            _add_text(doc, f"{i}）{bullet}", size=14, bold=True, space_after=2)
        _add_text(doc, f"【板书条】{page.get('board', '')}", size=13, bold=True)
        _add_text(doc, f"【排版】{page.get('layout', '')}", size=11)
        shots = pictures.get(page["page_no"], [])
        if shots:
            _add_text(doc, "【配图】", size=13, bold=True, space_after=2)
            for shot, caption in shots:
                p = doc.add_paragraph()
                run = p.add_run()
                _black_run(run, size=12)
                run.add_picture(str(shot), width=Inches(5.6))
                _add_text(doc, caption, size=10)
        elif page.get("image_suggestion"):
            _add_text(doc, f"【配图】本页用文字板书即可。参考：{page['image_suggestion']}", size=11)
        if page["page_no"] == 11 and video_file:
            _add_text(
                doc,
                f"【视频文件】已下载到同文件夹：videos/{video_file.name}（约 {video_file.stat().st_size // 1024 // 1024} MB）。Word 不能稳定内嵌播放器，请双击该文件播放。",
                size=12,
                bold=True,
            )
        _add_text(doc, "【口播】", size=13, bold=True, space_after=2)
        _add_text(doc, page.get("speaker_notes", ""), size=12)
        if page.get("source_hint"):
            _add_text(doc, f"依据：{page['source_hint']}", size=10)

    doc.add_page_break()
    _add_text(doc, "视频清单", size=16, bold=True)
    for i, v in enumerate(course["videos"], 1):
        _add_text(doc, f"{i}. {v['title']}", size=13, bold=True, space_after=2)
        _add_text(doc, f"链接：{v['url']}", size=11)
        _add_text(doc, f"为什么放：{v['why']}", size=12)
        _add_text(doc, f"怎么放：{v['play_tip']}", size=12)
    if video_file:
        _add_text(doc, f"已离线保存：videos/{video_file.name}", size=12, bold=True)

    _add_text(doc, "心得交流题", size=16, bold=True)
    for i, q in enumerate(course["reflection_prompts"], 1):
        _add_text(doc, f"{i}. {q}", size=12)

    _add_text(doc, "收束语", size=16, bold=True)
    _add_text(doc, course.get("closing", ""), size=12)

    if course.get("teaching_tips"):
        _add_text(doc, "组织提示", size=16, bold=True)
        for t in course["teaching_tips"]:
            _add_text(doc, f"· {t}", size=12)

    _add_text(doc, "主要来源", size=16, bold=True)
    for s in pack["sources"]:
        _add_text(doc, f"[{s['platform']}] {s['title']}", size=12, bold=True, space_after=0)
        _add_text(doc, s["url"], size=10)
    _add_text(doc, "图片来自新华网公开通稿，使用时请保留摄影署名。讲稿是课堂转化，重要表述请对照原文。", size=10)
    doc.save(path)


def write_video_readme(course: dict, pack: dict, path: Path) -> None:
    lines = [
        "# 视频播放清单",
        "",
        "视频文件体积较大，本包以**权威在线链接**交付。课堂可在线播放；如需离线，请由组织者按链接在官方渠道下载后放入本文件夹的 `videos/` 子目录。",
        "",
        "## 推荐播放（1-2个）",
        "",
    ]
    for i, v in enumerate(course["videos"], 1):
        lines += [
            f"### {i}. {v['title']}",
            f"- 链接：{v['url']}",
            f"- 理由：{v['why']}",
            f"- 提示：{v['play_tip']}",
            "",
        ]
    lines += ["## 完整候选（来自资料包）", ""]
    for v in pack["videos"]:
        tag = "推荐" if v.get("preferred") else "备选"
        lines += [f"- （{tag}）{v['title']}", f"  - {v['url']}", f"  - {v['why']}", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


async def main() -> None:
    pack = json.loads(SOURCE_PACK.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "videos").mkdir(exist_ok=True)

    print("=== llm ===", json.dumps(health_info(), ensure_ascii=False))
    if MOCK:
        print("WARNING: AGENT_MOCK=1，将使用本地骨架稿；真实模型请确保 .env 中 AGENT_MOCK=0")
        course = mock_course(pack)
    else:
        raw = await chat_json(
            system=SYSTEM,
            user=build_user(pack),
            temperature=0.35,
            schema=strict_json_schema(PartyDayCourse),
            schema_name="party_day_course",
        )
        model = PartyDayCourse.model_validate(raw)
        course = model.model_dump()

    json_path = OUT_DIR / "course_content.json"
    json_path.write_text(json.dumps({"pack_ref": str(SOURCE_PACK), "course": course}, ensure_ascii=False, indent=2), encoding="utf-8")
    word_path = OUT_DIR / "经济贸易学院十二月党日活动-课件讲稿.docx"
    write_word(course, pack, word_path)
    write_video_readme(course, pack, OUT_DIR / "视频播放清单.md")
    # 复制资料包便于复查
    (OUT_DIR / "source_pack.json").write_text(json.dumps(pack, ensure_ascii=False, indent=2), encoding="utf-8")

    total = sum(p["timing_sec"] for p in course["pages"])
    print("pages", len(course["pages"]), "timing_sec", total)
    print("word", word_path)
    print("folder", OUT_DIR)


if __name__ == "__main__":
    asyncio.run(main())
