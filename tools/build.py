"""원고(content/)로 사이트 전체를 만든다.

    python tools/build.py

- index.html            : 첫 페이지 (본문 content/index.html + 분야 카드 + 보안 소식 content/news.json)
- solutions/<slug>.html : 분야마다 한 장 (원고 content/solutions/*.md)
- contact.html          : 문의 폼 (관심 분야 목록이 원고 순서를 따른다. 보내는 동작은 assets/form.js)
- privacy.html          : 개인정보처리방침 (본문 content/privacy.html)
- robots.txt · sitemap.xml : 검색엔진 안내 (NOINDEX 면 전체 차단, 사이트맵 없음)

연락처·주소·검색 노출·폼 메일 서비스는 아래 값 한 곳에서 바꾼다.
제품명·업체명은 쓰지 않는다 (거래 업체 관계 때문에 분야만 안내한다) — BANNED 에 걸리면 빌드가 멈춘다.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
NEWS_JSON = CONTENT / "news.json"

SITE = "https://ecofreenet.com"  # 2026-12-07 도메인 연결 (그 전에는 https://ecofreenet.github.io)
# True 면 모든 페이지에 검색 차단(noindex)을 넣는다 — 도메인 연결 전 임시 주소용
NOINDEX = False
MAIL = "ojkim@ecofreenet.com"
TEL = "070-4127-7006"
TEL_HREF = "tel:" + TEL.replace("-", "")

# 문의 폼 — Web3Forms 키(공개해도 되는 값). 비어 있으면 방문자의 메일 프로그램을 연다.
# 키를 넣으면 문의 폼 동작과 개인정보처리방침(처리 위탁 표)이 함께 바뀐다
FORM_KEY = "901b5b3e-873a-4c3c-93c4-72f52d3888a8"  # 2026-12-07 ojkim@ecofreenet.com 계정 'Ecofreenet Contact'
# Web3Forms 계정에 제출 기록이 남는 기간 — 대시보드 폼 Settings → Advanced Options → Data retention policy 와 같게 둔다
FORM_RETENTION = "30일"
REQUIRED = "회사명, 담당자 이름, 연락처, 문의 내용"
OPTIONAL = "사업자등록번호, 이메일, 관심 분야, 예산"
RETENTION = "1년"
BUDGETS = ["아직 정하지 않음", "500만 원 미만", "500만 ~ 1,000만 원", "1,000만 ~ 3,000만 원", "3,000만 ~ 5,000만 원", "5,000만 원 이상"]

# 다음 웹마스터 도구 소유 확인 줄 — robots.txt 끝에 붙는다 (2026-12-08 발급, 지우면 다음 등록이 풀린다)
DAUM_WEBMASTER = "#DaumWebMasterTool:da3855a03d3bd17094b114e321878e599abf49ade2677a4ae28e223eb328321d:1kNYC9tT1d+z9+cZN4i42A=="

NEWS_SHOW = 6  # 첫 페이지에 보이는 소식 수 (tools/news.py 가 하루 최대 2건씩 더한다)

# 쓰면 안 되는 이름 — 원고나 결과물에 섞이면 빌드를 멈춘다 (tools/news.py 도 이 목록으로 기사를 거른다)
BANNED = ["소만사", "피앤피시큐어", "엠클라우독", "cloudoc", "DBSAFER", "Mail-i", "Privacy-i",
          "Dell", "PowerProtect", "Cisco", "VMware", "SAP", "벤더",
          # 2026-12-08 취급 솔루션 목록(엑셀)의 제조사·유통사·제품명
          "넷아이디", "클라우독", "마크애니", "MarkAny", "와이즈허브", "그라디우스", "GRADIUS",
          "지란지교", "스팸스나이퍼", "SpamSniper", "메일아이", "지니언스", "지니안", "Genian",
          "웹키퍼", "WebKeeper", "소프트2000", "소프트이천", "안랩", "AhnLab",
          "이즈파크", "CATIA", "카티아", "다쏘", "Dassault", "세연아이넷", "레노버", "Lenovo", "Hewlett",
          "트러스트넷", "trussnet", "포티넷", "Fortinet", "포티게이트", "FortiGate", "시스코",
          "윈스테크넷", "SNIPER", "스나이퍼", "펜타시큐리티", "WAPPLES", "와플",
          "나인시큐리티", "에이쓰리", "한국기업보안", "유서트", "ucert", "UCLM",
          "마인드로직", "Mindlogic", "팩트챗", "웨어밸리", "Chakra", "샤크라",
          # 2026-12-09 추가 검토 제품(ITDR·PAM·SIEM) 제조사·유통사·제품명
          "한매에스티", "한맥에스티", "실버포트", "Silverfort",
          "엔시큐어", "eNgenIM", "이글루", "IGLOO", "SPiDER"]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def inline(s: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(s))


def body_of(name: str) -> str:
    """content/ 의 HTML 원고 — 맨 앞 설명 주석은 뗀다"""
    return re.sub(r"\A<!--.*?-->\n", "", (CONTENT / name).read_text(encoding="utf-8-sig"), flags=re.S)


def fill(text: str, values: dict[str, str]) -> str:
    """{{이름}} 자리를 채운다. 모르는 이름이 있으면 멈춘다"""
    def sub(m):
        if m.group(1) not in values:
            sys.exit(f"채울 값이 없는 자리입니다: {{{{{m.group(1)}}}}}")
        return values[m.group(1)]
    return re.sub(r"\{\{(\w+)\}\}", sub, text)


def bullets(raw: str) -> list[tuple[str, str]]:
    """주력 분야 카드의 꼬리표 목록 — '이름|꼬리표; 이름|꼬리표'"""
    pairs = [b.split("|") for b in raw.split(";") if b.strip()]
    return [(n.strip(), t.strip()) for n, t in pairs] if pairs and all(len(p) == 2 for p in pairs) else []


def parse(path: Path) -> dict:
    text = path.read_text(encoding="utf-8-sig")
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        sys.exit(f"{path.name}: 머리말(---)이 없습니다")
    meta = {}
    for line in m.group(1).splitlines():
        if line.strip():
            if ":" not in line:
                sys.exit(f"{path.name}: 머리말 줄이 '이름: 값' 꼴이 아닙니다 → {line}")
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    secs: dict[str, list[str]] = {}
    cur = None
    for line in m.group(2).splitlines():
        if line.startswith("## "):
            cur = line[3:].strip()
            secs[cur] = []
        elif cur:
            secs[cur].append(line)

    def items(name):
        return [l[2:].strip() for l in secs.get(name, []) if l.startswith("- ")]

    def titled(name):
        out = []
        for it in items(name):
            t = re.match(r"\*\*(.+?)\*\*:\s*(.+)", it)
            if not t:
                sys.exit(f"{path.name} [{name}]: '**제목**: 설명' 꼴이 아닙니다 → {it}")
            out.append((t.group(1), t.group(2)))
        return out

    paras = [p.strip() for p in "\n".join(secs.get("what", [])).split("\n\n") if p.strip()]
    faq = []
    for line in secs.get("faq", []):
        if line.startswith("### "):
            faq.append([line[4:].strip(), ""])
        elif line.strip() and faq:
            faq[-1][1] = f"{faq[-1][1]} {line.strip()}".strip()
    for k in ["slug", "name", "en", "core", "card", "what_title", "lead"]:
        if k not in meta:
            sys.exit(f"{path.name}: 머리말에 {k} 가 없습니다")
    if meta["core"] == "yes" and ("intro" not in meta or not bullets(meta.get("bullets", ""))):
        sys.exit(f"{path.name}: 주력 분야(core: yes)는 intro 와 bullets('이름|꼬리표; …')가 있어야 합니다")
    return {**meta, "core": meta["core"] == "yes", "pains": items("pains"), "what": paras,
            "features": titled("features"), "why": titled("why"), "check": items("check"), "faq": faq}


MARK = """<!-- 로고 심볼(물결 띠 3줄 + 초록 반원)을 크게 키운 장식 -->
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <defs>
    <linearGradient id="wv" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5fd0ff"/><stop offset="1" stop-color="#1e7be0"/></linearGradient>
    <linearGradient id="gr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9be86f"/><stop offset="1" stop-color="#3fa823"/></linearGradient>
    <clipPath id="ball"><circle cx="300" cy="300" r="290"/></clipPath>
    <symbol id="mark" viewBox="0 0 600 600">
      <g clip-path="url(#ball)">
        <path d="M-20 205 Q300 -40 620 205 L620 150 Q300 -95 -20 150Z" fill="url(#wv)"/>
        <path d="M-20 330 Q300 85 620 330 L620 255 Q300 10 -20 255Z" fill="url(#wv)"/>
        <path d="M-20 455 Q300 210 620 455 L620 380 Q300 135 -20 380Z" fill="url(#wv)"/>
        <path d="M40 600 Q300 330 560 600Z" fill="url(#gr)"/>
      </g>
    </symbol>
  </defs>
</svg>
"""


def page_url(path: str) -> str:
    """사이트 안 경로(index.html, solutions/dlp.html …)의 공개 주소 — canonical·og:url·sitemap 이 같이 쓴다"""
    return f"{SITE}/" + ("" if path == "index.html" else path)


def page(path: str, title: str, desc: str, body: str, json_ld: dict | None = None) -> str:
    """사이트 안 경로(path, 예: solutions/dlp.html)에 놓일 문서 한 장 — 머리·상단·장식·본문·꼬리"""
    r = "../" * path.count("/")
    home = "" if path == "index.html" else (r or "./")  # 메뉴의 #구역은 첫 페이지에 있다
    url = page_url(path)
    # 임시 주소면 검색 차단, 도메인이면 대표 주소(canonical)를 알려 옛 주소·github.io 주소와 겹치지 않게 한다
    robots = '<meta name="robots" content="noindex">\n' if NOINDEX else f'<link rel="canonical" href="{url}">\n'
    ld_html = (
        f'<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>\n'
        if json_ld
        else ""
    )
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{robots}<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#03285a">
<link rel="icon" type="image/png" href="{r}assets/favicon.png">
<link rel="apple-touch-icon" href="{r}assets/apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="(주)에코프리넷">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{ld_html}<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">
<link rel="stylesheet" href="{r}assets/site.css">
</head>
<body>
<header><div class="wrap">
  <a class="logo" href="{r or './'}"><img src="{r}assets/logo-color.png" alt="에코프리넷" height="34"></a>
  <nav><a href="{home}#core">솔루션</a><a href="{home}#all">취급 분야</a><a href="{home}#process">도입 절차</a><a href="{r}contact.html">문의하기</a></nav>
  <a class="hbtn" href="{r}contact.html">도입 문의</a>
</div></header>
{MARK}
{body}<footer><div class="wrap">
  <img src="{r}assets/logo-white.png" alt="에코프리넷">
  <p><b>(주)에코프리넷</b> · 대표이사 김오중 · 사업자등록번호 135-86-14594</p>
  <p>서울특별시 구로구 디지털로33길 48, 601호 (대륭포스트타워7차)</p>
  <p>Tel {TEL} · Fax 02-851-6868 · {MAIL}</p>
  <p><a href="{r}privacy.html"><b>개인정보처리방침</b></a> · © 2026 EcoFreeNet. All rights reserved.</p>
</div></footer>
</body>
</html>
"""


def phero(crumbs: str, title: str, lead: str, tag: str = "", buttons: str = "") -> str:
    tag_html = f'\n    <span class="tag"><i></i>{esc(tag)}</span>' if tag else ""
    btn_html = f'\n    <div class="btns">{buttons}</div>' if buttons else ""
    return f"""<section class="phero">
  <svg class="waves" aria-hidden="true"><use href="#mark"/></svg>
  <div class="wrap">
    <div class="crumb">{crumbs}</div>{tag_html}
    <h1>{esc(title)}</h1>
    <p class="lead">{esc(lead)}</p>{btn_html}
  </div>
</section>
"""


def cta(title: str, href: str) -> str:
    return f"""<section style="padding-top:104px"><div class="wrap">
  <div class="cta">
    <svg class="waves" aria-hidden="true"><use href="#mark"/></svg>
    <div><h2>{esc(title)}</h2><p>제품 견적 · 구축 상담 · 기술지원</p><a class="tel" href="{TEL_HREF}">{TEL}</a></div>
    <div><a class="btn btn-g" href="{href}">문의하기</a></div>
  </div>
</div></section>
"""


def solution_page(d: dict, all_items: list[dict]) -> str:
    r = "../"
    contact = f"{r}contact.html?item={d['slug']}"
    out = [phero(f'<a href="{r}">홈</a> › <a href="{r}#all">취급 분야</a> › {esc(d["name"])}', d["name"], d["lead"], d["en"],
                 f'<a class="btn btn-g" href="{contact}">이 분야 문의하기</a><a class="btn btn-o" href="{TEL_HREF}">전화 {TEL}</a>')]
    out.append('<section class="s"><div class="wrap">\n  <span class="kicker">CHECK</span>\n  <h2>이런 고민이 있다면</h2>\n  <ul class="pains">'
               + "".join(f"<li>{inline(p)}</li>" for p in d["pains"]) + "</ul>\n</div></section>\n")
    out.append(f'<section class="s tint"><div class="wrap">\n  <span class="kicker">WHAT</span>\n  <h2>{esc(d["what_title"])}</h2>\n  <div class="prose">'
               + "".join(f"<p>{inline(p)}</p>" for p in d["what"]) + '</div>\n  <div class="feat">'
               + "".join(f"<div><b>{esc(t)}</b><p>{inline(x)}</p></div>" for t, x in d["features"]) + "</div>\n</div></section>\n")
    out.append('<section class="s"><div class="wrap">\n  <span class="kicker">WHY</span>\n  <h2>왜 도입해야 하나요</h2>\n  <div class="why">'
               + "".join(f'<div><span class="no">{i:02d}</span><b>{esc(t)}</b><p>{inline(x)}</p></div>' for i, (t, x) in enumerate(d["why"], 1))
               + "</div>\n</div></section>\n")
    out.append('<section class="s tint"><div class="wrap">\n  <span class="kicker">BEFORE</span>\n  <h2>도입 전에 정리해 두면 좋은 것</h2>\n'
               '  <p class="sub">상담 전에 아래 내용을 대략이라도 알려 주시면 구성과 견적을 더 빨리 드릴 수 있습니다.</p>\n  <ol class="check">'
               + "".join(f"<li>{inline(c)}</li>" for c in d["check"]) + "</ol>\n</div></section>\n")
    others = "".join(f'<a href="{o["slug"]}.html">{esc(o["name"])}</a>' for o in all_items if o["slug"] != d["slug"])
    out.append('<section class="s"><div class="wrap">\n  <span class="kicker">FAQ</span>\n  <h2>자주 묻는 질문</h2>\n  <div class="faq">'
               + "".join(f"<details><summary>{esc(q)}</summary><p>{inline(a)}</p></details>" for q, a in d["faq"])
               + f'</div>\n  <h2 style="font-size:22px;margin-top:72px">다른 취급 분야</h2>\n  <div class="chips">{others}</div>\n</div></section>\n')
    out.append(cta(f"{d['name']}, 예산에 맞춰 제안해 드립니다", contact))
    graph = [
        {
            "@type": "Service",
            "name": d["name"],
            "description": d["lead"],
            "url": page_url(f"solutions/{d['slug']}.html"),
            "provider": {"@type": "Organization", "name": "(주)에코프리넷", "url": f"{SITE}/"},
        }
    ]
    if d["faq"]:
        graph.append(
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in d["faq"]
                ],
            }
        )
    return page(
        f"solutions/{d['slug']}.html",
        f"{d['name']} | (주)에코프리넷",
        d["lead"],
        "".join(out),
        {"@context": "https://schema.org", "@graph": graph},
    )


def core_cards(items: list[dict]) -> str:
    cards = []
    for i, d in enumerate([x for x in items if x["core"]], 1):
        lis = "".join(f"<li>{esc(name)}<span>{esc(tag)}</span></li>"
                      for name, tag in bullets(d["bullets"]))
        cards.append(f'    <a class="cc" href="solutions/{d["slug"]}.html"><span class="no">{i:02d}</span><h3>{esc(d["name"])}</h3>'
                     f'<div class="en">{esc(d["en"])}</div>\n      <p>{esc(d["intro"])}</p>\n      <ul>{lis}</ul>'
                     f'<span class="more">자세히 보기 →</span></a>')
    return '  <div class="core">\n' + "\n".join(cards) + "\n  </div>\n"


def all_cards(items: list[dict]) -> str:
    cards = []
    for d in items:
        if d["core"]:
            continue
        badge = f'<em class="badge">{esc(d["badge"])}</em>' if d.get("badge") else ""
        if d.get("accent") == "wide":
            desc = d.get("wide_desc") or d["card"]
            cards.append(
                f'    <a class="mini hl-wide" href="solutions/{d["slug"]}.html">'
                f'<div class="wide-main">{badge}<b>{esc(d["name"])}</b><span>{esc(desc)}</span></div>'
                f'<span class="go">자세히 보기 →</span></a>'
            )
        else:
            cls = {"blue": "mini hl-b", "green": "mini hl-g"}.get(d.get("accent", ""), "mini")
            cards.append(
                f'    <a class="{cls}" href="solutions/{d["slug"]}.html"><i class="dot"></i><div>{badge}'
                f'<b>{esc(d["name"])}</b><span>{esc(d["card"])}</span></div></a>'
            )
    return '  <div class="all">\n' + "\n".join(cards) + "\n  </div>\n"


def news_section() -> str:
    items = json.loads(NEWS_JSON.read_text(encoding="utf-8"))["items"][:NEWS_SHOW] if NEWS_JSON.exists() else []
    if not items:
        return ""
    lis = "".join(f'<li><a href="{esc(i["url"])}" target="_blank" rel="noopener"><time>{i["date"].replace("-", ".")}</time>'
                  f'<span class="src">{esc(i["source"])}</span><b>{esc(i["title"])}</b></a></li>' for i in items)
    return f"""<section class="s tint" id="news"><div class="wrap">
  <span class="kicker">NEWS</span>
  <h2>최근 보안 소식</h2>
  <p class="sub">보안뉴스의 사건·사고·정책 기사와 지디넷코리아 보안 기사 가운데 매일 두 건까지 골라 올립니다. 제목을 누르면 기사 원문이 새 창으로 열립니다.</p>
  <ul class="news">{lis}</ul>
</div></section>
"""


def contact_page(items: list[dict]) -> str:
    opts = "".join(f'<option value="{esc(d["name"])}" data-slug="{d["slug"]}">{esc(d["name"])}</option>' for d in items)
    budgets = "".join(f"<option>{esc(b)}</option>" for b in BUDGETS)
    body = phero('<a href="./">홈</a> › 도입 문의', "도입 문의",
                 "관심 있는 분야와 예산을 남겨 주시면, 담당자가 확인하고 환경에 맞는 구성을 제안해 드립니다.", "CONTACT")
    body += f"""<section class="s"><div class="wrap">
  <form class="form" id="inquiry" novalidate data-mail="{MAIL}" data-tel="{TEL}" data-key="{esc(FORM_KEY)}">
    <div class="full"><label for="f-item">관심 분야</label><select id="f-item" name="관심 분야"><option value="">선택해 주세요</option>{opts}<option value="기타">기타</option></select></div>
    <div><label for="f-company">회사명<em>*</em></label><input id="f-company" name="회사명" required autocomplete="organization"></div>
    <div><label for="f-biz">사업자등록번호<small>선택</small></label><input id="f-biz" name="사업자등록번호" inputmode="numeric" placeholder="000-00-00000" maxlength="12"></div>
    <div><label for="f-name">담당자 이름<em>*</em></label><input id="f-name" name="담당자" required autocomplete="name"></div>
    <div><label for="f-tel">연락처<em>*</em></label><input id="f-tel" name="연락처" required type="tel" inputmode="tel" autocomplete="tel" placeholder="010-0000-0000"></div>
    <div><label for="f-email">이메일<small>선택</small></label><input id="f-email" name="이메일" type="email" autocomplete="email"></div>
    <div><label for="f-budget">예산</label><select id="f-budget" name="예산">{budgets}</select></div>
    <div class="full"><label for="f-msg">문의 내용<em>*</em></label><textarea id="f-msg" name="문의 내용" required placeholder="지금 환경(사용자 수, 쓰고 있는 장비 등)과 고민을 적어 주세요."></textarea></div>
    <div class="full agree">
      <dl>
        <dt>수집 항목</dt><dd>{REQUIRED} (선택: {OPTIONAL})</dd>
        <dt>이용 목적</dt><dd>문의 확인과 답변, 견적·제안</dd>
        <dt>보유 기간</dt><dd>문의 처리 후 {RETENTION}이 지나면 파기합니다</dd>
      </dl>
      <p style="margin:0 0 12px">동의하지 않으셔도 되지만 그러면 이 양식으로는 문의하실 수 없습니다. 전화({TEL})나 메일({MAIL})로 문의해 주세요. 자세한 내용은 <a href="privacy.html" style="text-decoration:underline">개인정보처리방침</a>에 있습니다.</p>
      <label><input type="checkbox" id="f-agree" required> 개인정보 수집·이용에 동의합니다 (필수)</label>
    </div>
    <div class="hp" aria-hidden="true"><input type="checkbox" name="botcheck" tabindex="-1" autocomplete="off"></div>
    <div class="full"><button class="btn btn-g" type="submit">문의 보내기</button></div>
    <p class="form-msg" id="f-msg-out" role="status" aria-live="polite"></p>
  </form>
</div></section>
<script src="assets/form.js"></script>
"""
    return page("contact.html", "도입 문의 | (주)에코프리넷", "정보보안 솔루션 도입·견적 문의를 남겨 주시면 담당자가 연락드립니다.", body)


def privacy_page() -> str:
    form_row = ('    <tr><td>Web3Forms (Web3Creative)</td><td>문의 양식 내용을 회사 메일로 전달</td><td>인도(운영사) · 미국(서버)</td>'
                f'<td>양식에 적은 내용 전부. 회사 메일로 보낸 뒤 Web3Forms 계정에도 기록이 남으며 {FORM_RETENTION}이 지나면 자동으로 지워집니다.</td></tr>\n') if FORM_KEY else ""
    form_note = ("문의 양식에 적은 내용은 Web3Forms를 거쳐 회사 메일로 전달됩니다." if FORM_KEY
                 else "문의 양식은 적은 내용을 담아 방문자의 메일 프로그램을 열고, 메일은 방문자가 직접 보냅니다.")
    body = phero('<a href="./">홈</a> › 개인정보처리방침', "개인정보처리방침",
                 "(주)에코프리넷은 홈페이지로 문의를 받을 때 꼭 필요한 정보만 받고 「개인정보 보호법」에 따라 아래와 같이 처리합니다.")
    body += fill(body_of("privacy.html"),
                 {"required": REQUIRED, "optional": OPTIONAL, "retention": RETENTION, "tel": TEL, "mail": MAIL,
                  "form_row": form_row, "form_note": form_note})
    return page("privacy.html", "개인정보처리방침 | (주)에코프리넷", "(주)에코프리넷 홈페이지 개인정보처리방침", body)


def index_page(items: list[dict]) -> str:
    body = fill(body_of("index.html"),
                {"n_core": str(sum(d["core"] for d in items)), "n_all": str(len(items)),
                 "core_cards": core_cards(items), "all_cards": all_cards(items), "news": news_section()})
    body += cta("우리 회사 보안, 어디서부터 시작할까요?", "contact.html")
    org_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Organization",
                "name": "(주)에코프리넷",
                "url": f"{SITE}/",
                "logo": f"{SITE}/assets/logo-color.png",
                "email": MAIL,
                "telephone": TEL,
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": "서울특별시 구로구 디지털로33길 48, 601호 (대륭포스트타워7차)",
                    "addressCountry": "KR",
                },
            },
            {
                "@type": "WebSite",
                "name": "(주)에코프리넷",
                "url": f"{SITE}/",
                "inLanguage": "ko-KR",
            },
        ],
    }
    return page("index.html", "(주)에코프리넷 | 정보보안 솔루션 공급 · 구축",
                "정보유출방지(DLP)·방화벽·스토리지를 중심으로 정보보안 솔루션을 공급하고, 구축부터 운영 지원까지 함께합니다.", body, org_ld)


def main() -> None:
    items = [parse(p) for p in sorted((CONTENT / "solutions").glob("*.md"))]
    (ROOT / "solutions").mkdir(exist_ok=True)
    written = {ROOT / "solutions" / f"{d['slug']}.html": solution_page(d, items) for d in items}
    written[ROOT / "index.html"] = index_page(items)
    written[ROOT / "contact.html"] = contact_page(items)
    written[ROOT / "privacy.html"] = privacy_page()
    if NOINDEX:  # 임시 주소 — 검색 전체 차단, 사이트맵 없음
        written[ROOT / "robots.txt"] = "User-agent: *\nDisallow: /\n"
        (ROOT / "sitemap.xml").unlink(missing_ok=True)
    else:
        urls = sorted(page_url(p.relative_to(ROOT).as_posix()) for p in written)
        written[ROOT / "robots.txt"] = f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n\n{DAUM_WEBMASTER}\n"
        written[ROOT / "sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                                         '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                         + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
        llms_lines = [
            "# (주)에코프리넷 (EcoFreeNet)",
            "",
            "> 정보유출방지(DLP)·방화벽·스토리지를 중심으로 기업 정보보안 솔루션을 공급하고 구축부터 운영 지원까지 수행합니다.",
            "",
            "## 주요 페이지",
            f"- 홈: {SITE}/",
            f"- 도입 문의: {SITE}/contact.html",
            f"- 개인정보처리방침: {SITE}/privacy.html",
            "",
            "## 취급 분야",
            *[f"- {d['name']}: {page_url('solutions/' + d['slug'] + '.html')} — {d['card']}" for d in items],
            "",
            "## 연락처",
            "- 상호: (주)에코프리넷 · 사업자등록번호 135-86-14594",
            "- 주소: 서울특별시 구로구 디지털로33길 48, 601호 (대륭포스트타워7차)",
            f"- 전화: {TEL} · 이메일: {MAIL}",
            "",
        ]
        written[ROOT / "llms.txt"] = "\n".join(llms_lines)
    bad = [(p.name, w) for p, t in written.items() for w in BANNED if w.lower() in t.lower()]
    if bad:
        sys.exit("쓰면 안 되는 이름이 들어 있습니다: " + ", ".join(f"{n}:{w}" for n, w in bad))
    for p, t in written.items():
        p.write_text(t, encoding="utf-8", newline="\n")
    for old in set((ROOT / "solutions").glob("*.html")) - set(written):
        old.unlink()
        print(f"원고에 없는 옛 페이지를 지웠습니다: solutions/{old.name}")
    print(f"분야 {len(items)}개 · 파일 {len(written)}개를 만들었습니다")


if __name__ == "__main__":
    main()
