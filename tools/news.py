"""보안 소식 고르기 — 하루에 지디넷코리아 1건 + 보안뉴스 1건까지 content/news.json 에 더한다.

    python tools/news.py && python tools/build.py

GitHub Actions(.github/workflows/news.yml)가 아침 7시에 돌리고, 그때 못 채운 출처가 있으면 12시·17시에 다시 찾는다.
기사 본문·요약·사진은 가져오지 않는다. 제목·출처·날짜·원문 링크만 싣는다.
업체 홍보·거래 기사, 쓰면 안 되는 이름(build.py BANNED)이 들어간 기사는 뺀다.
"""
from __future__ import annotations

import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from build import BANNED, NEWS_JSON  # python tools/news.py 로 돌리면 tools/ 가 먼저 잡힌다

KST = timezone(timedelta(hours=9))
KEEP = 60            # news.json 에 남기는 개수
FRESH = timedelta(hours=36)  # 이보다 오래된 기사는 올리지 않는다

SOURCES = {
    # 보안뉴스는 사건·사고, 공공·정책 분류만
    "보안뉴스": {"feeds": ["https://www.boannews.com/rss/S1N2.xml", "https://www.boannews.com/rss/S1N3.xml"],
               "link": "https://www.boannews.com/"},
    # 지디넷코리아는 전체 기사 RSS 하나뿐이라 기사 분류(category)가 '보안/해킹'이거나 보안 태그가 붙은 것만
    "지디넷코리아": {"feeds": ["https://feeds.feedburner.com/zdkorea"], "link": "https://zdnet.co.kr/",
                "cats": {"보안/해킹", "해킹", "랜섬웨어", "개인정보", "개인정보보호위원회", "개인정보위", "정보유출",
                         "개인정보유출", "사이버공격", "사이버보안", "취약점", "KISA", "한국인터넷진흥원", "악성코드", "피싱"}},
}
# 업체 홍보·거래·인사·행사 기사로 보이는 제목
PROMO = ["출시", "공급", "수주", "계약", "협약", "MOU", "파트너", "인수", "투자", "실적", "매출", "신제품", "선정", "수상",
         "론칭", "선보", "체결", "공략", "기술력", "솔루션", "진출", "맞손", "손잡", "협력", "획득", "웨비나", "세미나",
         "컨퍼런스", "개최", "채용", "승진", "부고", "기고", "인터뷰", "칼럼", "광고",
         # 인사·자리 다툼 기사
         "해임", "임명", "취임", "선출", "사퇴", "복귀", "내정"]
PROMO_OK = ["공급망"]  # PROMO 낱말을 품었지만 사건 기사에 쓰이는 말 (공급망 공격 등)
# 보안 기사 제목에 늘 나오는 말 — 같은 사건인지 견줄 때는 이 말로 시작하는 낱말(조사가 붙은 것 포함)을 뺀다
COMMON = ("개인정보", "정보", "유출", "해킹", "랜섬웨어", "보안", "공격", "사이버", "침해", "사고", "피해", "악성코드",
          "피싱", "취약점", "고객", "기업", "정부", "발생", "확인", "조사", "대응", "외부", "접근", "비인가", "국내",
          "올해", "최근", "관련", "지난", "이번", "당국", "기관", "서비스", "시스템", "데이터", "주의", "경고", "논란")


def words(title: str) -> set[str]:
    return {w for w in re.findall(r"[가-힣A-Za-z0-9]{2,}", title) if not w.startswith(COMMON)}


def same_topic(a: str, b: str) -> bool:
    """흔한 말을 빼고 남은 낱말(회사·기관 이름 등)을 하나라도 같이 쓰면 같은 사건으로 본다"""
    return bool(words(a) & words(b))


def fetch(url: str) -> ET.Element:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; ecofreenet-news/1.0)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return ET.fromstring(r.read())


def when(text: str) -> datetime | None:
    text = (text or "").strip()
    try:
        dt = parsedate_to_datetime(text)
        if dt.tzinfo is None:  # "-0000"은 표준상 UTC, 시간대가 없거나 "KST"처럼 이름만 있으면 한국 시간으로 본다
            dt = dt.replace(tzinfo=timezone.utc if text.endswith("-0000") else KST)
        return dt
    except (TypeError, ValueError):
        pass
    try:  # 보안뉴스는 "2026-12-07 17:03:12" (한국 시간)
        return datetime.strptime(text, "%Y-%m-%d %H:%M:%S").replace(tzinfo=KST)
    except ValueError:
        return None


def candidates(source: str, now: datetime) -> list[dict]:
    conf = SOURCES[source]
    out = []
    for url in conf["feeds"]:
        try:
            root = fetch(url)
        except Exception as e:  # 한 곳이 막혀도 나머지는 계속한다
            print(f"::warning::{source} RSS를 읽지 못했습니다: {url} ({e})")
            continue
        for it in root.iter("item"):
            title = re.sub(r"\s+", " ", it.findtext("title") or "").strip()
            link = (it.findtext("link") or "").strip()
            dt = when(it.findtext("pubDate"))
            if not title or not link.startswith(conf["link"]) or not dt or now - dt > FRESH:
                continue
            plain = title
            for w in PROMO_OK:
                plain = plain.replace(w, "")
            if any(w.lower() in plain.lower() for w in PROMO + BANNED):
                continue
            if "cats" in conf and not conf["cats"] & {(c.text or "").strip() for c in it.findall("category")}:
                continue
            out.append((dt, {"source": source, "title": title, "url": link, "date": dt.astimezone(KST).strftime("%Y-%m-%d")}))
    out.sort(key=lambda x: x[0], reverse=True)  # 최신 기사부터
    return [c for _, c in out]


def main() -> None:
    now = datetime.now(KST)
    today = now.strftime("%Y-%m-%d")
    data = json.loads(NEWS_JSON.read_text(encoding="utf-8")) if NEWS_JSON.exists() else {"items": []}
    items = data["items"]
    seen = {i["url"] for i in items}
    added = []
    for source in SOURCES:
        if any(i["source"] == source and i["added"].startswith(today) for i in items):
            print(f"{source}: 오늘 이미 올림")
            continue
        recent = [i["title"] for i in added + items[:4]]  # 오늘 고른 것·최근 소식과 같은 사건은 피한다
        pick = next((c for c in candidates(source, now)
                     if c["url"] not in seen and not any(same_topic(c["title"], t) for t in recent)), None)
        if not pick:
            print(f"{source}: 올릴 기사 없음")
            continue
        pick["added"] = now.isoformat(timespec="seconds")
        added.append(pick)
        print(f"{source}: {pick['title']}")
    if added:
        data["items"] = (added + items)[:KEEP]
        NEWS_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
