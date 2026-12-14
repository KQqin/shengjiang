"""思政内容库：分类、切块、同站抓取、检索段。本地执行：python test_sizheng.py"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from agent.schemas.common import CourseIntent
from agent.sizheng import (
    chunk_text,
    chunk_sentences,
    classify,
    crawl_site,
    extract_html,
    format_sizheng,
)
from agent.skills.base import BaseSkill
from agent.web_agent import WebAgent


class MemoryStore:
    def __init__(self) -> None:
        self.pages: dict[str, dict] = {}

    def page_hash(self, url: str) -> str | None:
        page = self.pages.get(url)
        return None if page is None else page["hash"]

    def upsert_page(self, url: str, chunks: list[dict]) -> None:
        self.pages[url] = {"hash": chunks[0]["content_hash"], "chunks": chunks}

    def search(self, vector: list[float], limit: int = 4, text: str | None = None) -> list[dict]:
        scored: list[tuple[float, dict]] = []
        for page in self.pages.values():
            for chunk in page["chunks"]:
                scored.append((_cosine(vector, chunk["vector"]), chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [chunk for _, chunk in scored[:limit]]


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _embed(texts: list[str]) -> list[list[float]]:
    return [[1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, float(len(text) % 3)] for text in texts]


def test_sparse_bm25_shares_chinese_bigram() -> None:
    from agent.sizheng_store import sparse_bm25

    query = set(sparse_bm25("全会")["indices"])
    doc = set(sparse_bm25("全会公报")["indices"])
    other = set(sparse_bm25("篮球")["indices"])
    assert query & doc
    assert not (query & other)


def test_classify_plenum_from_title() -> None:
    body = "召开会议，研究下一阶段安排。" * 20
    assert classify("全会公报", "https://news.example.com/a", body) == "全会"


def test_classify_general_when_no_specific_category() -> None:
    body = "课程围绕马克思主义基本原理展开，强调立场和方法。" * 12
    assert classify("学习安排", "https://news.example.com/b", body) == "其他思政"


def test_classify_drops_unrelated() -> None:
    body = "本周末篮球联赛继续进行，欢迎到场观看。" * 12
    assert classify("周末赛程", "https://news.example.com/sport", body) is None


def test_chunk_sentences_keeps_a_fact_intact() -> None:
    fact = "一九三四年十月中央红军开始长征，林伯渠掌管的财政人民委员印章在甘南遗失。"
    filler = "红军继续行军，并记录沿途给养。"
    text = (filler + fact) * 30
    chunks = chunk_sentences(text, size=80)
    assert chunks
    assert any(fact in chunk for chunk in chunks)
    for chunk in chunks:
        if fact[:12] in chunk:
            assert fact in chunk
    body = "纪" * 900
    chunks = chunk_text("# 纪律\n" + body)
    assert len(chunks) == 2
    assert chunks[0] == ("纪律", body[:800])
    assert chunks[1] == ("纪律", body[720:])


def test_extract_skips_script_and_keeps_title() -> None:
    html = (
        "<html><head><title>全会公报</title>"
        '<meta property="article:published_time" content="2026-10-01"></head>'
        "<body><script>不要这段</script>"
        '<a href="/detail">详情</a><p>'
        + "中国共产党第二十届中央委员会全体会议公报。" * 8
        + "</p></body></html>"
    )
    page = extract_html(html, "https://news.example.com/a")
    assert page.title == "全会公报"
    assert "不要这段" not in page.text
    assert "全体会议" in page.text
    assert page.published_at == "2026-10-01"
    assert "https://news.example.com/detail" in page.links


def _runs(tmp_path: Path | None) -> Path:
    if tmp_path is not None:
        return tmp_path
    return Path(tempfile.mkdtemp(prefix="sizheng-"))


def test_crawl_stores_same_domain_and_skips_on_second_run(tmp_path: Path | None = None) -> None:
    runs = _runs(tmp_path)
    home = (
        "<html><head><title>党史新闻</title></head><body>"
        '<a href="/short">短</a>'
        '<a href="https://other.test/out">外站</a>'
        '<a href="/detail">详情</a><p>'
        + "这是一条关于长征的党史新闻报道。" * 16
        + "</p></body></html>"
    )
    detail = (
        "<html><head><title>政策通知</title></head><body><p>"
        + "教育部发布思想政治政策通知与规划。" * 16
        + "</p></body></html>"
    )
    pages = {
        "https://news.example.com/cpc": home,
        "https://news.example.com/detail": detail,
        "https://news.example.com/short": "<html><title>短</title><body>太短</body></html>",
    }
    seen: list[str] = []

    def fetch(url: str):
        seen.append(url)
        if url.endswith("/robots.txt"):
            return type("R", (), {"status": 404, "text": "", "content_type": "text/plain", "final_url": url})()
        return type(
            "R",
            (),
            {"status": 200, "text": pages[url], "content_type": "text/html", "final_url": url},
        )()

    store = MemoryStore()
    first = crawl_site(
        "https://news.example.com/cpc",
        fetch=fetch,
        store=store,
        embed=_embed,
        max_pages=10,
        max_depth=1,
        delay_s=0,
        runs_dir=runs,
    )
    assert first["ok"] is True
    assert first["stored"] >= 2
    assert first["dropped"] >= 1
    assert all("other.test" not in url for url in seen)
    assert "https://news.example.com/cpc" in store.pages

    second = crawl_site(
        "https://news.example.com/cpc",
        fetch=fetch,
        store=store,
        embed=_embed,
        max_pages=10,
        max_depth=1,
        delay_s=0,
        runs_dir=runs,
    )
    assert second["stored"] == 0
    assert second["skipped"] >= 1
    record = json.loads((runs / f"{second['run_id']}.json").read_text(encoding="utf-8"))
    assert record["stored"] == 0


def test_crawl_refuses_when_robots_blocks_start(tmp_path: Path | None = None) -> None:
    runs = _runs(tmp_path)
    store = MemoryStore()

    def fetch(url: str):
        if url.endswith("/robots.txt"):
            body = "User-agent: *\nDisallow: /\n"
            return type("R", (), {"status": 200, "text": body, "content_type": "text/plain", "final_url": url})()
        raise AssertionError(f"不应请求 {url}")

    result = crawl_site(
        "https://news.example.com/cpc",
        fetch=fetch,
        store=store,
        embed=_embed,
        delay_s=0,
        runs_dir=runs,
    )
    assert result["ok"] is False
    assert result["stored"] == 0
    assert store.pages == {}
    assert "robots.txt" in "".join(result["reasons"])


def test_format_sizheng_includes_title_and_url() -> None:
    store = MemoryStore()
    store.upsert_page(
        "https://news.example.com/a",
        [
            {
                "url": "https://news.example.com/a",
                "title": "全会公报",
                "category": "全会",
                "text": "全体会议公报正文",
                "vector": [1.0, 0, 0, 0, 0, 0, 0, 0],
                "content_hash": "abc",
            }
        ],
    )
    text = format_sizheng("全会", store=store, embedder=_embed)
    assert "全会公报" in text
    assert "https://news.example.com/a" in text
    assert "输入剧情仍是主线" in text


def test_format_sizheng_when_store_down() -> None:
    class Down:
        def search(self, vector, limit=4):
            raise ConnectionError("down")

    assert format_sizheng("主题", store=Down(), embedder=_embed) == "思政资料库不可用"


def test_course_agent_calls_web_query_not_crawl() -> None:
    import inspect

    import agent.main_agent as main_agent
    import agent.skills.base as skill_base

    from agent.course_retrieve import queries_from_intent, retrieve_sizheng
    from agent.schemas.common import MaterialCard

    assert "retrieve_sizheng" in inspect.getsource(main_agent)
    assert "retrieve_sizheng" in inspect.getsource(skill_base)
    assert ".ingest" not in inspect.getsource(main_agent)
    assert ".ingest" not in inspect.getsource(skill_base)
    intent = CourseIntent(
        topic="长征中的纪律",
        extra="过草地时怎么对待老乡的东西",
        learning_goals=["分清公私"],
        cards=[MaterialCard(title="群众纪律", kind="事件卡", note="不拿一针一线")],
    )
    queries = queries_from_intent(intent)
    assert "长征中的纪律" in queries[0]
    assert "群众纪律" in queries[0]

    class FakeWeb:
        def __init__(self) -> None:
            self.queries: list[str] = []

        def query(self, text: str) -> dict:
            self.queries.append(text)
            return {
                "action": "query",
                "hits": [
                    {
                        "category": "史实",
                        "title": "党史新闻",
                        "url": "https://news.example.com/a",
                        "text": "不拿群众一针一线",
                    }
                ],
            }

        def ingest(self, url: str, **kwargs) -> dict:
            raise AssertionError("课包检索不应抓取")

    web = FakeWeb()
    text = retrieve_sizheng(queries, web=web)
    assert web.queries == queries[:3]
    assert "党史新闻" in text
    assert "https://news.example.com/a" in text
    assert "输入剧情仍是主线" in text
    prompt = BaseSkill().build_user_prompt(intent, {}, "群众纪律")
    assert "检索片段" in prompt


def test_web_agent_query_reads_its_own_library() -> None:
    store = MemoryStore()
    store.upsert_page(
        "https://news.example.com/a",
        [
            {
                "url": "https://news.example.com/a",
                "title": "全会公报",
                "category": "全会",
                "text": "全体会议公报正文",
                "vector": [1.0, 0, 0, 0, 0, 0, 0, 0],
                "content_hash": "abc",
            }
        ],
    )
    result = WebAgent(store=store, embedder=_embed).query("全会")
    assert result["agent"] == "web"
    assert result["action"] == "query"
    assert "全会公报" in result["answer"]
    assert "课堂规矩" not in result["answer"]


def test_web_agent_run_with_url_ingests() -> None:
    store = MemoryStore()
    html = (
        "<html><head><title>党史新闻</title></head><body><p>"
        + "这是一条关于长征的党史新闻报道。" * 16
        + "</p></body></html>"
    )

    def fetch(url: str):
        if url.endswith("/robots.txt"):
            return type("R", (), {"status": 404, "text": "", "content_type": "text/plain", "final_url": url})()
        return type("R", (), {"status": 200, "text": html, "content_type": "text/html", "final_url": url})()

    result = WebAgent(store=store, embedder=_embed, fetch=fetch).run(
        "抓取这个站",
        "https://news.example.com/cpc",
        max_pages=1,
        max_depth=0,
    )
    assert result["action"] == "ingest"
    assert result["stored"] >= 1
    assert "https://news.example.com/cpc" in store.pages


def test_search_api_reports_down_without_empty_hits() -> None:
    from unittest.mock import patch

    from fastapi.testclient import TestClient

    import api.web as web_api
    from main import app

    with patch.object(web_api.agent, "query", side_effect=ConnectionError("down")):
        response = TestClient(app).get("/api/web/search", params={"q": "长征"})
    assert response.status_code == 503
    assert response.json()["detail"] == "思政资料库不可用"
    missing = TestClient(app).get("/api/agent/knowledge/search", params={"q": "长征"})
    assert missing.status_code == 404


def test_health_mentions_qdrant() -> None:
    from fastapi.testclient import TestClient

    from main import app

    client = TestClient(app)
    course = client.get("/api/agent/health").json()
    web = client.get("/api/web/health").json()
    assert "qdrant" not in course
    assert web["agent"] == "web"
    assert web["qdrant"] in {"up", "down"}


def test_qdrant_roundtrip_when_up() -> None:
    import socket

    sock = socket.socket()
    sock.settimeout(0.4)
    try:
        sock.connect(("127.0.0.1", 6333))
    except OSError:
        print("Qdrant 未启动，跳过写入复跑")
        return
    finally:
        sock.close()

    from agent.sizheng_store import QdrantKnowledgeStore

    store = QdrantKnowledgeStore(collection="sizheng_it", vector_size=8)
    if store.collection_exists():
        store.delete_collection()
    pages = {
        "https://news.example.com/cpc": (
            "<html><head><title>党史新闻</title></head><body><p>"
            + "这是一条关于长征的党史新闻报道。" * 16
            + "</p></body></html>"
        )
    }

    def fetch(url: str):
        if url.endswith("/robots.txt"):
            return type("R", (), {"status": 404, "text": "", "content_type": "text/plain", "final_url": url})()
        return type(
            "R",
            (),
            {"status": 200, "text": pages[url], "content_type": "text/html", "final_url": url},
        )()

    runs = _runs(None)
    try:
        first = crawl_site(
            "https://news.example.com/cpc",
            fetch=fetch,
            store=store,
            embed=_embed,
            max_pages=2,
            max_depth=0,
            delay_s=0,
            runs_dir=runs,
        )
        assert first["ok"] is True
        assert first["stored"] >= 1
        second = crawl_site(
            "https://news.example.com/cpc",
            fetch=fetch,
            store=store,
            embed=_embed,
            max_pages=2,
            max_depth=0,
            delay_s=0,
            runs_dir=runs,
        )
        assert second["stored"] == 0
        assert second["skipped"] >= 1
        hits = store.search(_embed(["党史新闻"])[0], limit=4)
        assert any(hit["title"] == "党史新闻" and hit["url"] == "https://news.example.com/cpc" for hit in hits)
    finally:
        if store.collection_exists():
            store.delete_collection()


def test_hybrid_prefers_keyword_when_dense_points_elsewhere() -> None:
    import socket

    sock = socket.socket()
    sock.settimeout(0.4)
    try:
        sock.connect(("127.0.0.1", 6333))
    except OSError:
        print("Qdrant 未启动，跳过混合检索")
        return
    finally:
        sock.close()

    from agent.sizheng_store import QdrantKnowledgeStore

    store = QdrantKnowledgeStore(collection="sizheng_hybrid", vector_size=8)
    if store.collection_exists():
        store.delete_collection()

    def page(url: str, title: str, text: str, vector: list[float]) -> None:
        store.upsert_page(
            url,
            [
                {
                    "chunk_index": 0,
                    "heading": "",
                    "text": text,
                    "vector": vector,
                    "category": "新闻",
                    "title": title,
                    "site": "news.example.com",
                    "published_at": "",
                    "content_hash": title,
                    "crawled_at": "t",
                }
            ],
        )

    try:
        page("https://news.example.com/plenum", "全会公报", "全会公报" * 30, [1.0, 0, 0, 0, 0, 0, 0, 0])
        page("https://news.example.com/sport", "篮球赛程", "篮球赛程" * 30, [0.0, 1.0, 0, 0, 0, 0, 0, 0])
        dense = [0.0, 1.0, 0, 0, 0, 0, 0, 0]
        assert store.search(dense, limit=1)[0]["title"] == "篮球赛程"
        assert store.search(dense, limit=1, text="全会公报")[0]["title"] == "全会公报"
    finally:
        if store.collection_exists():
            store.delete_collection()


def run_test() -> None:
    test_classify_plenum_from_title()
    test_sparse_bm25_shares_chinese_bigram()
    test_classify_general_when_no_specific_category()
    test_classify_drops_unrelated()
    test_chunk_sentences_keeps_a_fact_intact()
    test_extract_skips_script_and_keeps_title()
    test_crawl_stores_same_domain_and_skips_on_second_run()
    test_crawl_refuses_when_robots_blocks_start()
    test_format_sizheng_includes_title_and_url()
    test_format_sizheng_when_store_down()
    test_course_agent_calls_web_query_not_crawl()
    test_web_agent_query_reads_its_own_library()
    test_web_agent_run_with_url_ingests()
    test_search_api_reports_down_without_empty_hits()
    test_health_mentions_qdrant()
    test_qdrant_roundtrip_when_up()
    test_hybrid_prefers_keyword_when_dense_points_elsewhere()
    print("SIZHENG test OK")


if __name__ == "__main__":
    run_test()
