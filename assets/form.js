// 문의 폼 — Web3Forms(https://web3forms.com)가 입력 내용을 회사 메일로 보내 준다.
// 키·받는 메일·전화번호는 tools/build.py(FORM_KEY·MAIL·TEL)가 폼의 data-key·data-mail·data-tel 에 넣는다.
// 키가 비어 있는 동안은 방문자의 메일 프로그램을 열어 같은 내용을 보내게 한다.
(() => {
  const form = document.getElementById("inquiry");
  const { key: ACCESS_KEY, mail: TO, tel: TEL } = form.dataset;
  const out = document.getElementById("f-msg-out");
  const btn = form.querySelector("button[type=submit]");

  // 품목 페이지에서 ?item=slug 로 들어오면 관심 분야를 미리 고른다
  const slug = new URLSearchParams(location.search).get("item");
  if (slug) {
    const opt = [...form.elements["관심 분야"].options].find((o) => o.dataset.slug === slug);
    if (opt) opt.selected = true;
  }

  // 사업자등록번호는 숫자만 받아 000-00-00000 꼴로 맞춘다
  // 서식을 다시 입혀도 커서는 같은 숫자 뒤에 둔다 (가운데를 고칠 때 끝으로 튀지 않게)
  const biz = form.elements["사업자등록번호"];
  biz.addEventListener("input", () => {
    const before = biz.value.slice(0, biz.selectionStart).replace(/\D/g, "").length;
    const d = biz.value.replace(/\D/g, "").slice(0, 10);
    biz.value = d.length > 5 ? `${d.slice(0, 3)}-${d.slice(3, 5)}-${d.slice(5)}` : d.length > 3 ? `${d.slice(0, 3)}-${d.slice(3)}` : d;
    let pos = 0;
    for (let seen = 0; pos < biz.value.length && seen < before; pos++) if (/\d/.test(biz.value[pos])) seen++;
    biz.setSelectionRange(pos, pos);
  });

  const say = (msg, ok) => {
    out.textContent = msg;
    out.className = `form-msg ${ok ? "ok" : "err"}`;
  };

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!form.reportValidity()) return;
    const fd = new FormData(form);
    if (fd.get("botcheck")) return; // 사람 눈에 안 보이는 칸을 채웠으면 스팸으로 본다
    fd.delete("botcheck");
    const data = {};
    for (const [k, v] of fd) if (String(v).trim()) data[k] = String(v).trim();
    const subject = `[홈페이지 문의] ${data["관심 분야"] || "일반"} - ${data["회사명"]}`;

    if (!ACCESS_KEY) {
      // 메일 프로그램은 주소가 길면(한글은 한 글자가 9자로 늘어난다) 열리지 않거나 본문을 자른다.
      // 그래서 내용을 클립보드에도 복사해 두고, 길면 본문 자리에 붙여 넣으라는 안내만 담는다
      const body = Object.entries(data).map(([k, v]) => `${k}: ${v}`).join("\n");
      const copied = navigator.clipboard ? navigator.clipboard.writeText(body).then(() => true, () => false) : Promise.resolve(false);
      const full = `mailto:${TO}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
      const long = full.length > 1800;
      const hint = navigator.clipboard
        ? "(복사해 둔 문의 내용을 여기에 붙여 넣어 주세요)"
        : "(문의 내용이 길어 다 담지 못했습니다. 홈페이지 양식에 적은 내용을 여기에 옮겨 적어 주세요)";
      location.href = long ? `mailto:${TO}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(hint)}` : full;
      copied.then((ok) =>
        say(
          long
            ? ok
              ? "메일 프로그램이 열리면 본문에 붙여 넣기(Ctrl+V)를 하고 보내기를 눌러 주세요. 적은 내용은 복사해 두었습니다."
              : `내용이 길어 메일에 다 담지 못했습니다. 적은 내용을 복사해 ${TO} 로 보내 주세요.`
            : `메일 프로그램이 열리면 보내기를 눌러 주세요. 열리지 않으면 ${TO} 로 보내 주세요.${ok ? " 적은 내용은 복사해 두었습니다." : ""}`,
          true,
        ),
      );
      return;
    }

    btn.disabled = true;
    say("보내는 중입니다…", true);
    try {
      const res = await fetch("https://api.web3forms.com/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          access_key: ACCESS_KEY,
          subject,
          from_name: "에코프리넷 홈페이지",
          ...(data["이메일"] ? { replyto: data["이메일"] } : {}),
          ...data,
        }),
      });
      const json = await res.json().catch(() => ({}));
      if (!res.ok || !json.success) throw new Error(json.message || json.body?.message || String(res.status));
      form.reset();
      say("문의가 접수되었습니다. 확인하고 연락드리겠습니다.", true);
    } catch {
      say(`보내지 못했습니다. 잠시 뒤 다시 보내 주시거나 전화(${TEL})·메일(${TO})로 문의해 주세요.`, false);
    } finally {
      btn.disabled = false;
    }
  });
})();
