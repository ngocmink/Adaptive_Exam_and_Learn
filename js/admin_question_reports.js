(() => {
  // Staff review queue for learner question reports.
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";
  const listEl = document.querySelector("#report-list");
  const msgEl = document.querySelector("#page-message");
  const statusSel = document.querySelector("#f-status");
  const subjectSel = document.querySelector("#f-subject");
  const categorySel = document.querySelector("#f-category");
  const prevBtn = document.querySelector("#btn-prev");
  const nextBtn = document.querySelector("#btn-next");
  const pagerInfo = document.querySelector("#pager-info");
  const LETTERS = ["A", "B", "C", "D"];

  let page = 1;
  let totalPages = 1;

  async function apiJson(url, options = {}) {
    const res = await fetch(url, {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        "X-CSRF-Token": csrfToken,
      },
    });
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

  async function loadSummary(firstLoad = false) {
    const res = await apiJson("/api/admin/question-reports/summary");
    const d = res.data;
    document.querySelector("#stat-pending").textContent = d.by_status.pending;
    document.querySelector("#stat-resolved").textContent = d.by_status.resolved;
    document.querySelector("#stat-rejected").textContent = d.by_status.rejected;
    if (firstLoad) {
      d.subjects.forEach((s) => subjectSel.append(new Option(`${s.code} — ${s.name}`, String(s.id))));
      d.categories.forEach((c) => categorySel.append(new Option(c.label, c.value)));
    }
  }

  function render(r) {
    const card = el("article", "report");

    const head = el("div", "report-head");
    const badges = el("div", "badges");
    badges.append(el("span", `badge ${r.status}`, r.status_label));
    badges.append(el("span", "badge", r.category_label));
    badges.append(el("span", "badge", r.subject.code));
    if (r.topic) badges.append(el("span", "badge", r.topic));
    badges.append(el("span", "badge", `Độ khó ${r.difficulty}/10`));
    if (r.pending_reports_for_question > 1) {
      badges.append(el("span", "badge hot", `${r.pending_reports_for_question} học viên đang báo lỗi câu này`));
    }
    if (!r.question_active) badges.append(el("span", "badge", "Câu đã vô hiệu hóa"));
    head.append(badges, el("span", "meta", `Câu #${r.question_id}`));
    card.append(head);

    card.append(el("div", "q-text", r.question_content));
    const opts = el("div", "opts");
    r.options.forEach((o, i) => {
      const row = el("div", `opt${o.is_correct ? " correct" : ""}`);
      row.append(el("span", "letter", LETTERS[i] || String(i + 1)), el("span", null, o.content));
      if (o.is_correct) row.append(el("span", "tag", "✓ Đáp án đang đặt"));
      opts.append(row);
    });
    card.append(opts);
    if (r.explanation) card.append(el("div", "meta", `💡 Lời giải hiện tại: ${r.explanation}`));

    const who = `${r.reporter.full_name} · ${fmt(r.created_at)}`;
    card.append(el("div", "quote", r.description ? `${who}: “${r.description}”` : `${who} (không ghi mô tả)`));

    if (r.status !== "pending") {
      const resp = el("div", `response ${r.status}`);
      resp.append(el("strong", null, `${r.status_label} bởi ${r.handled_by || "—"} · ${fmt(r.handled_at)}`));
      if (r.staff_response) resp.append(document.createElement("br"), document.createTextNode(r.staff_response));
      card.append(resp);
    }

    // Handling controls
    const field = el("div", "field");
    const taId = `resp-${r.id}`;
    const lbl = el("label", null, r.status === "pending" ? "Phản hồi cho học viên" : "Cập nhật phản hồi");
    lbl.setAttribute("for", taId);
    const ta = el("textarea");
    ta.id = taId;
    ta.maxLength = 1000;
    ta.placeholder = "Ví dụ: Đã sửa đáp án đúng thành C. Cảm ơn em!";
    ta.value = r.staff_response || "";
    field.append(lbl, ta);
    card.append(field);

    const actions = el("div", "actions");
    let applyAll = null;
    if (r.status === "pending" && r.pending_reports_for_question > 1) {
      const chk = el("label", "chk");
      applyAll = el("input");
      applyAll.type = "checkbox";
      applyAll.checked = true;
      chk.append(applyAll, document.createTextNode(`Áp dụng cho cả ${r.pending_reports_for_question} báo lỗi của câu này`));
      actions.append(chk);
    }
    const rowMsg = el("span", "row-msg");
    const buttons = [];
    const addBtn = (label, cls, status) => {
      const b = el("button", `btn btn-sm ${cls}`, label);
      b.type = "button";
      b.addEventListener("click", async () => {
        if (status === "rejected" && !ta.value.trim()) {
          rowMsg.className = "row-msg err";
          rowMsg.textContent = "Ghi lý do trước khi từ chối.";
          ta.focus();
          return;
        }
        buttons.forEach((x) => (x.disabled = true));
        try {
          const res = await apiJson(`/api/admin/question-reports/${r.id}`, {
            method: "PATCH",
            body: JSON.stringify({
              status,
              staff_response: ta.value.trim(),
              apply_to_all_pending: Boolean(applyAll?.checked),
            }),
          });
          rowMsg.className = "row-msg ok";
          rowMsg.textContent = res.message;
          await loadSummary();
          setTimeout(load, 600);
        } catch (err) {
          rowMsg.className = "row-msg err";
          rowMsg.textContent = err.message;
          buttons.forEach((x) => (x.disabled = false));
        }
      });
      buttons.push(b);
      actions.append(b);
    };
    if (r.status === "pending") {
      addBtn("✓ Đã sửa", "btn-success", "resolved");
      addBtn("✗ Từ chối", "btn-danger", "rejected");
    } else {
      addBtn("Lưu phản hồi", "btn-outline", r.status);
      addBtn("↺ Mở lại", "btn-outline", "pending");
    }
    actions.append(rowMsg);
    card.append(actions);
    return card;
  }

  async function load() {
    msgEl.textContent = "";
    const params = new URLSearchParams({ status: statusSel.value, page, limit: 10 });
    if (subjectSel.value) params.set("subject_id", subjectSel.value);
    if (categorySel.value) params.set("category", categorySel.value);
    try {
      const res = await apiJson(`/api/admin/question-reports?${params}`);
      totalPages = Math.max(1, res.pagination?.total_pages || 1);
      if (page > totalPages) {
        page = totalPages;
        return load();
      }
      listEl.replaceChildren();
      if (!res.data.length) {
        listEl.append(
          el("div", "card empty", statusSel.value === "pending" ? "🎉 Không còn báo lỗi nào chờ xử lý." : "Không có báo lỗi phù hợp.")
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

  [statusSel, subjectSel, categorySel].forEach((sel) =>
    sel.addEventListener("change", () => {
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

  loadSummary(true)
    .then(load)
    .catch((err) => {
      msgEl.textContent = err.message;
    });
})();
