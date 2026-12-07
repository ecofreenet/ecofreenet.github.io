# (주)에코프리넷 홈페이지

https://ecofreenet.com (GitHub Pages, 도메인은 후이즈에서 관리. `CNAME` 파일이 도메인 설정이므로 지우지 않는다)

| 경로 | 내용 |
|---|---|
| `content/index.html` | 첫 페이지 본문 — **문구는 여기서 고친다** |
| `content/solutions/*.md` | 취급 분야 11개 원고 — **문구는 여기서 고친다** |
| `content/privacy.html` | 개인정보처리방침 본문 |
| `content/news.json` | 첫 페이지 '최근 보안 소식' (자동으로 쌓인다) |
| `tools/build.py` | 원고 → 페이지. 연락처·주소·검색 노출·폼 메일 키도 여기 한 곳에 있다 |
| `tools/news.py` | 보안 소식 고르기 (하루 지디넷코리아 1건 + 보안뉴스 1건까지) |
| `.github/workflows/news.yml` | 매일 7시에 소식을 올린다. 못 채운 출처는 12시·17시에 다시 찾는다 |
| `index.html` `solutions/` `contact.html` `privacy.html` | 빌드 결과물 — 직접 고치지 않는다 |
| `assets/` | 공용 스타일(`site.css`), 문의 폼 동작(`form.js`), 로고, 파비콘, 공유 미리보기 이미지(`og.png`) |

## 고치는 법

```
python tools/build.py
```

고치기 전에 `git pull` 부터 한다 — 매일 봇이 소식과 첫 페이지를 올리므로 받지 않고 고치면 첫 페이지가 충돌한다. 원고를 고친 뒤 위 명령으로 다시 만들고 올린다. GitHub Pages가 `main` 브랜치를 그대로 서비스하므로 1~2분 뒤 반영된다.

- **업체명·제품명은 쓰지 않는다.** 분야만 안내하고 제품은 문의가 오면 예산에 맞춰 제안한다. `build.py` 의 `BANNED` 에 있는 이름이 섞이면 빌드가 멈추고, 소식도 그 이름이 들어간 기사는 고르지 않는다.
- **도메인 (2026-12-07 연결)**: 후이즈 네임서버 고급설정에 A 4개(185.199.108~111.153)와 www CNAME(ecofreenet.github.io). 회사 메일(MX·TXT)은 손대지 않는다. Settings → Pages 의 **Enforce HTTPS** 는 켜 둔다 (개인정보처리방침에 "HTTPS로만 열립니다"라고 적혀 있다).
- **문의 폼을 회사 메일로 바로 받으려면** Web3Forms 키를 `build.py` 의 `FORM_KEY` 에 넣고 다시 빌드한다. 개인정보처리방침의 처리 위탁 표도 함께 바뀐다. 키가 비어 있으면 폼은 방문자의 메일 프로그램을 연다.
