(() => {
  // Báo lỗi của tôi — learner view of submitted question reports.
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";
  const listEl = document.querySelector("#report-list");
  const msgEl = document.querySelector("#page-message");
  const tabs = Array.from(document.querySelectorAll(".tab"));
  const prevBtn = document.querySelector("#btn-prev");
  const nextBtn = document.querySelector("#btn-next");
  const pagerInfo = document.querySelector("#pager-info");

  let status = "";
  let page = 1;
  let totalPages = 1;

  async function apiJson(url) {
    const res = await fetch(url, { headers: { Accept: "application/json", "X-CSRF-Token": csrfToken } });
    const body = await res.json();
    if (!res.ok || !body?.success) throw new Error(body?.message || "Yêu cầu thất bại.");
    return body;
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  const fmt = (iso) => (iso ? new Date(iso).toLocaleString("vi-VN", { dateStyle: "short", timeStyle: "short" }) : "");

  function render(r) {
    const card = el("article", "report");
    const head = el("div", "report-head");
    const badges = el("div", "badges");
    badges.append(el("span", `badge ${r.status}`, r.status_label));
    badges.append(el("span", "badge", r.category_label));
    badges.append(el("span", "badge", r.subject.code));
    if (r.topic) badges.append(el("span", "badge", r.topic));
    head.append(badges, el("span", "meta", `Gửi lúc ${fmt(r.created_at)}`));
    card.append(head);
    card.append(el("div", "q-text", r.question_content));
    if (r.description) card.append(el("div", "quote", `Bạn đã viết: ${r.description}`));
    if (r.status === "pending") {
      card.append(el("div", "meta", "⏳ Giáo viên chưa xử lý báo lỗi này."));
    } else {
      const label = r.status === "resolved" ? "✓ Giáo viên đã sửa câu hỏi" : "✗ Báo lỗi không được chấp nhận";
      const resp = el("div", `response ${r.status}`);
      resp.append(el("strong", null, `${label} (${fmt(r.handled_at)})`));
      if (r.staff_response) resp.append(document.createElement("br"), document.createTextNode(r.staff_response));
      card.append(resp);
    }
    return card;
  }

  async function load() {
    msgEl.textContent = "";
    const params = new URLSearchParams({ page, limit: 10 });
    if (status) params.set("status", status);
    try {
      const res = await apiJson(`/api/my/question-reports?${params}`);
      totalPages = Math.max(1, res.pagination?.total_pages || 1);
      listEl.replaceChildren();
      if (!res.data.length) {
        listEl.append(
          el("div", "card empty", status ? "Không có báo lỗi nào ở trạng thái này." : "Bạn chưa gửi báo lỗi nào.")
        );
      } else {
        res.data.forEach((r) => listEl.append(render(r)));
      }
      pagerInfo.textContent = `Trang ${page} / ${totalPages} · ${res.pagination?.total_records ?? 0} báo lỗi`;
      prevBtn.disabled = page <= 1;
      nextBtn.disabled = page >= totalPages;
    } catch (err) {
      msgEl.textContent = err.message;
    }
  }

  tabs.forEach((tab) =>
    tab.addEventListener("click", () => {
      status = tab.dataset.status;
      tabs.forEach((t) => t.setAttribute("aria-selected", String(t === tab)));
      page = 1;
      load();
    })
  );
  prevBtn.addEventListener("click", () => {
    if (page > 1) {
      page -= 1;
      load();
    }
  });
  nextBtn.addEventListener("click", () => {
    if (page < totalPages) {
      page += 1;
      load();
    }
  });
  load();
})();
