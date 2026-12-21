/* Báo lỗi câu hỏi — shared report dialog.
 * Usage: <button data-report-question="QID" data-report-attempt="AID">…</button>
 * or window.QuestionReport.open({ questionId, attemptId, onDone }).
 */
(() => {
  if (window.QuestionReport) return;

  const CATEGORIES = [
    ["wrong_answer", "Sai đáp án", "Đáp án được đánh dấu đúng là sai, hoặc có nhiều hơn một đáp án đúng."],
    ["unclear", "Đề không rõ ràng", "Câu hỏi mơ hồ, thiếu dữ kiện hoặc có lỗi chính tả gây hiểu sai."],
    ["display_error", "Lỗi hiển thị", "Công thức, ký hiệu hoặc hình ảnh hiển thị không đúng."],
    ["other", "Khác", "Vấn đề khác (vui lòng mô tả)."],
  ];

  const css = `
  .qr-backdrop{position:fixed;inset:0;background:rgba(20,20,40,.45);display:flex;align-items:center;justify-content:center;z-index:1000;padding:16px}
  .qr-dialog{background:#fff;border-radius:16px;max-width:520px;width:100%;padding:24px;box-shadow:0 20px 50px rgba(0,0,0,.25);font-family:'Work Sans',system-ui,sans-serif;color:#24233a}
  .qr-dialog h2{font-size:20px;margin:0 0 4px;color:#26264a}
  .qr-dialog p.qr-sub{font-size:14px;color:#55536f;margin:0 0 16px}
  .qr-opt{display:flex;gap:10px;align-items:flex-start;border:1px solid #e2e1ef;border-radius:10px;padding:10px 12px;margin-bottom:8px;cursor:pointer;font-size:14.5px}
  .qr-opt:has(input:checked){border-color:#4d4ca2;background:#f0f0fa}
  .qr-opt input{margin-top:4px}
  .qr-opt small{display:block;color:#55536f;font-size:12.5px}
  .qr-dialog textarea{width:100%;min-height:90px;border:1px solid #e2e1ef;border-radius:10px;padding:10px;font:inherit;font-size:14px;margin-top:6px;resize:vertical;box-sizing:border-box}
  .qr-count{font-size:12px;color:#55536f;text-align:right}
  .qr-msg{min-height:1.2em;font-size:14px;font-weight:600;margin:8px 0}
  .qr-msg.err{color:#d32f2f}.qr-msg.ok{color:#1b8a4b}
  .qr-actions{display:flex;justify-content:flex-end;gap:10px}
  .qr-btn{padding:9px 18px;border-radius:10px;border:1px solid #e2e1ef;background:#fff;font:inherit;font-weight:600;cursor:pointer}
  .qr-btn.primary{background:#4d4ca2;border-color:#4d4ca2;color:#fff}
  .qr-btn:disabled{opacity:.55;cursor:default}
  .qr-trigger{background:none;border:1px solid #e2e1ef;border-radius:8px;padding:4px 10px;font:inherit;font-size:13px;font-weight:600;color:#b45309;cursor:pointer}
  .qr-trigger:hover{background:#fffbeb}
  .qr-trigger:disabled{color:#1b8a4b;border-color:#bfe5cd;background:#e7f6ed;cursor:default}`;

  function injectStyles() {
    if (document.getElementById("qr-styles")) return;
    const style = document.createElement("style");
    style.id = "qr-styles";
    style.textContent = css;
    document.head.append(style);
  }

  function csrfToken() {
    return document.querySelector('meta[name="csrf-token"]')?.content || "";
  }

  function el(tag, attrs = {}, text) {
    const node = document.createElement(tag);
    Object.entries(attrs).forEach(([k, v]) => {
      if (k === "className") node.className = v;
      else node.setAttribute(k, v);
    });
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function open({ questionId, attemptId = null, onDone = null }) {
    injectStyles();
    const backdrop = el("div", { className: "qr-backdrop", role: "dialog", "aria-modal": "true", "aria-labelledby": "qr-title" });
    const dialog = el("div", { className: "qr-dialog" });
    dialog.append(el("h2", { id: "qr-title" }, "⚑ Báo lỗi câu hỏi"));
    dialog.append(el("p", { className: "qr-sub" }, "Giáo viên sẽ kiểm tra và phản hồi. Bạn theo dõi kết quả ở trang “Báo lỗi của tôi”."));

    const form = el("form");
    CATEGORIES.forEach(([value, label, hint], idx) => {
      const opt = el("label", { className: "qr-opt" });
      const radio = el("input", { type: "radio", name: "qr-category", value });
      if (idx === 0) radio.checked = true;
      const text = el("span");
      text.append(el("strong", {}, label), el("small", {}, hint));
      opt.append(radio, text);
      form.append(opt);
    });
    const descLabel = el("label", { for: "qr-desc", style: "font-size:13.5px;font-weight:600;display:block;margin-top:10px" }, "Mô tả thêm");
    const textarea = el("textarea", { id: "qr-desc", maxlength: "1000", placeholder: "Ví dụ: Theo giáo trình trang 45, đáp án đúng phải là C vì…" });
    const counter = el("div", { className: "qr-count" }, "0 / 1000");
    textarea.addEventListener("input", () => (counter.textContent = `${textarea.value.length} / 1000`));
    const msg = el("div", { className: "qr-msg", "aria-live": "polite" });
    const actions = el("div", { className: "qr-actions" });
    const cancel = el("button", { type: "button", className: "qr-btn" }, "Hủy");
    const submit = el("button", { type: "submit", className: "qr-btn primary" }, "Gửi báo lỗi");
    actions.append(cancel, submit);
    form.append(descLabel, textarea, counter, msg, actions);
    dialog.append(form);
    backdrop.append(dialog);
    document.body.append(backdrop);
    form.querySelector("input")?.focus();

    const close = () => {
      backdrop.remove();
      document.removeEventListener("keydown", onKey);
    };
    const onKey = (e) => {
      if (e.key === "Escape") close();
    };
    document.addEventListener("keydown", onKey);
    cancel.addEventListener("click", close);
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) close();
    });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const category = form.querySelector('input[name="qr-category"]:checked')?.value;
      const description = textarea.value.trim();
      if (category === "other" && !description) {
        msg.className = "qr-msg err";
        msg.textContent = "Vui lòng mô tả lỗi khi chọn “Khác”.";
        textarea.focus();
        return;
      }
      submit.disabled = true;
      msg.className = "qr-msg";
      msg.textContent = "Đang gửi…";
      try {
        const res = await fetch(`/api/questions/${questionId}/reports`, {
          method: "POST",
          headers: { Accept: "application/json", "Content-Type": "application/json", "X-CSRF-Token": csrfToken() },
          body: JSON.stringify({ category, description, attempt_id: attemptId }),
        });
        const body = await res.json().catch(() => ({}));
        if (!res.ok || !body.success) {
          const err = new Error(body.message || "Không gửi được báo lỗi.");
          err.status = res.status;
          throw err;
        }
        msg.className = "qr-msg ok";
        msg.textContent = body.message || "Đã gửi báo lỗi. Cảm ơn bạn!";
        if (onDone) onDone("sent");
        setTimeout(close, 1100);
      } catch (err) {
        msg.className = "qr-msg err";
        msg.textContent = err.message;
        if (err.status === 409 && onDone) onDone("duplicate");
        submit.disabled = err.status === 409;
      }
    });
  }

  function markSent(button) {
    button.disabled = true;
    button.textContent = "✓ Đã báo lỗi";
  }

  document.addEventListener("click", (e) => {
    const button = e.target.closest("[data-report-question]");
    if (!button || button.disabled) return;
    open({
      questionId: Number(button.dataset.reportQuestion),
      attemptId: button.dataset.reportAttempt ? Number(button.dataset.reportAttempt) : null,
      onDone: () => markSent(button),
    });
  });

  // Keep "Đã báo lỗi" state across page reloads for questions with a pending report.
  async function markPendingButtons() {
    const buttons = document.querySelectorAll("[data-report-question]");
    if (!buttons.length) return;
    try {
      const res = await fetch("/api/my/question-reports?status=pending&limit=100", { headers: { Accept: "application/json" } });
      const body = await res.json();
      if (!res.ok || !body.success) return;
      const pending = new Set(body.data.map((r) => String(r.question_id)));
      buttons.forEach((b) => {
        if (pending.has(b.dataset.reportQuestion)) markSent(b);
      });
    } catch (_) {
      /* non-critical */
    }
  }

  injectStyles();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", markPendingButtons);
  else markPendingButtons();
  window.QuestionReport = { open, markSent, markPending: markPendingButtons };
})();
