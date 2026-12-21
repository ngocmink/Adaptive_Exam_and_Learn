(() => {
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";
  const SOURCE_LABELS = {
    mistake: "Câu từng sai",
    weak_topic: "Chủ đề yếu (câu mới)",
    challenge: "Thử thách nâng cao",
  };

  function el(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (k === "className") node.className = v;
      else if (k === "text") node.textContent = v;
      else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2).toLowerCase(), v);
      else if (v !== null && v !== undefined && v !== false) node.setAttribute(k, String(v));
    }
    for (const child of children) {
      if (child === null || child === undefined || child === false) continue;
      node.append(typeof child === "string" ? document.createTextNode(child) : child);
    }
    return node;
  }

  function typeset(node) {
    if (window.MathJax && typeof window.MathJax.typesetPromise === "function" && node) {
      window.MathJax.typesetPromise([node]).catch(() => {});
    }
  }

  async function apiJson(url, options = {}) {
    const headers = {
      Accept: "application/json",
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(options.method && options.method !== "GET" ? { "X-CSRF-Token": csrfToken } : {}),
      ...(options.headers || {}),
    };
    const res = await fetch(url, { ...options, headers });
    let body = null;
    try { body = await res.json(); } catch { body = null; }
    if (!res.ok || !body?.success) {
      const err = new Error(body?.message || `Yêu cầu thất bại (${res.status}).`);
      err.status = res.status;
      throw err;
    }
    return body;
  }

  // ---------- Runner page ----------
  if (window.remediationConfig) {
    const sessionId = window.remediationConfig.sessionId;
    const alertBox = document.getElementById("runner-alert");
    const counterEl = document.getElementById("r-counter");
    const levelEl = document.getElementById("r-level");
    const progressFill = document.getElementById("r-progress-fill");
    const badgesEl = document.getElementById("r-badges");
    const qContentEl = document.getElementById("r-question-content");
    const optionsEl = document.getElementById("r-options");
    const feedbackEl = document.getElementById("r-feedback");
    const fbBanner = document.getElementById("r-feedback-banner");
    const expEl = document.getElementById("r-explanation");
    const checkBtn = document.getElementById("r-btn-check");
    const nextBtn = document.getElementById("r-btn-next");
    const resultsBtn = document.getElementById("r-btn-results");
    const finishEarlyBtn = document.getElementById("r-btn-finish-early");
    const abandonBtn = document.getElementById("r-btn-abandon");

    let sessionState = null;
    let activeQuestion = null;
    let chosenOptionId = null;
    let pendingNextQuestion = null;
    let resultsUrl = `/remediation/${sessionId}/results`;
    let answeredCount = 0;

    function showErr(msg) {
      alertBox.textContent = msg;
      alertBox.hidden = !msg;
    }

    function renderQuestion(q, totalPlanned, level, tier) {
      activeQuestion = q;
      chosenOptionId = null;
      pendingNextQuestion = null;
      feedbackEl.hidden = true;
      checkBtn.hidden = false;
      checkBtn.disabled = true;
      nextBtn.hidden = true;
      resultsBtn.hidden = true;

      counterEl.textContent = `Câu ${q.order_num} / ${totalPlanned}`;
      levelEl.textContent = `Mức: ${level}/10 · ${tier}`;
      const pct = totalPlanned > 0 ? Math.round(((q.order_num - 1) / totalPlanned) * 100) : 0;
      progressFill.style.width = `${pct}%`;

      badgesEl.replaceChildren(
        el("span", { className: `nb-badge nb-badge-source-${q.source}`, text: SOURCE_LABELS[q.source] || q.source }),
        el("span", { className: "nb-badge", text: `Độ khó ${q.difficulty}/10` }),
        q.topic ? el("span", { className: "nb-badge", text: q.topic }) : null
      );
      qContentEl.textContent = q.content;

      optionsEl.replaceChildren();
      (q.options || []).forEach((o, idx) => {
        const letter = String.fromCharCode(65 + idx);
        const btn = el("button", {
          type: "button",
          className: "nb-runner-option",
          "data-option-id": String(o.id),
          onClick: () => {
            if (!feedbackEl.hidden) return;
            chosenOptionId = o.id;
            optionsEl.querySelectorAll(".nb-runner-option").forEach((b) => b.classList.remove("is-chosen"));
            btn.classList.add("is-chosen");
            checkBtn.disabled = false;
          },
        },
          el("strong", { text: `${letter}.` }),
          el("span", { text: o.content })
        );
        optionsEl.append(btn);
      });

      typeset(document.getElementById("runner-card"));
    }

    async function loadSession() {
      try {
        const res = await apiJson(`/api/remediation/${sessionId}`);
        sessionState = res.data;
        resultsUrl = sessionState.results_url || resultsUrl;
        answeredCount = sessionState.answered_count || 0;
        if (sessionState.is_completed) {
          window.location.href = resultsUrl;
          return;
        }
        if (sessionState.is_abandoned) {
          showErr("Phiên ôn tập này đã được bỏ dở.");
          document.getElementById("runner-card").hidden = true;
          return;
        }
        renderQuestion(
          sessionState.current_question,
          sessionState.actual_count,
          sessionState.current_level,
          sessionState.level_tier
        );
      } catch (err) {
        showErr(err.message);
      }
    }

    checkBtn.addEventListener("click", async () => {
      if (!activeQuestion || !chosenOptionId) return;
      checkBtn.disabled = true;
      showErr("");
      try {
        const res = await apiJson(`/api/remediation/${sessionId}/answer`, {
          method: "POST",
          body: JSON.stringify({
            question_id: activeQuestion.question_id,
            selected_option_id: chosenOptionId,
          }),
        });
        const d = res.data;
        resultsUrl = d.results_url || resultsUrl;
        answeredCount += 1;

        optionsEl.querySelectorAll(".nb-runner-option").forEach((b) => {
          b.disabled = true;
          const oid = Number(b.getAttribute("data-option-id"));
          if (oid === d.correct_option_id) b.classList.add("is-correct");
          else if (oid === chosenOptionId && !d.is_correct) b.classList.add("is-wrong");
        });

        feedbackEl.hidden = false;
        fbBanner.className = `nb-alert ${d.is_correct ? "nb-alert-success" : "nb-alert-error"}`;
        fbBanner.textContent = d.is_correct ? "Chính xác!" : "Chưa chính xác. Hãy xem giải thích bên dưới.";
        expEl.textContent = d.explanation ? `Giải thích: ${d.explanation}` : "Câu hỏi này chưa có lời giải chi tiết.";
        expEl.hidden = false;
        levelEl.textContent = `Mức: ${d.current_level}/10 · ${d.level_tier}`;

        checkBtn.hidden = true;
        if (d.session_completed) {
          progressFill.style.width = "100%";
          resultsBtn.hidden = false;
        } else {
          pendingNextQuestion = d.next_question;
          nextBtn.hidden = false;
        }
        typeset(feedbackEl);
      } catch (err) {
        showErr(err.message);
        checkBtn.disabled = false;
      }
    });

    nextBtn.addEventListener("click", () => {
      if (pendingNextQuestion && sessionState) {
        renderQuestion(
          pendingNextQuestion,
          sessionState.actual_count,
          levelEl.textContent.replace("Mức: ", "").split("/")[0] || sessionState.current_level,
          levelEl.textContent.split("·")[1]?.trim() || sessionState.level_tier
        );
      }
    });

    resultsBtn.addEventListener("click", () => {
      window.location.href = resultsUrl;
    });

    finishEarlyBtn.addEventListener("click", async () => {
      if (answeredCount === 0) {
        showErr("Bạn cần trả lời ít nhất 1 câu trước khi kết thúc sớm. Nếu muốn thoát, hãy chọn 'Bỏ dở phiên'.");
        return;
      }
      if (!window.confirm(`Bạn đã trả lời ${answeredCount} câu. Kết thúc sớm và tính tiến độ dựa trên các câu đã làm?`)) return;
      try {
        const res = await apiJson(`/api/remediation/${sessionId}/finish`, {
          method: "POST",
          body: JSON.stringify({ abandon: false }),
        });
        window.location.href = res.data.results_url || resultsUrl;
      } catch (err) {
        showErr(err.message);
      }
    });

    abandonBtn.addEventListener("click", async () => {
      if (!window.confirm("Bỏ dở phiên này? Tiến độ trong sổ tay sẽ không được cập nhật.")) return;
      try {
        const res = await apiJson(`/api/remediation/${sessionId}/finish`, {
          method: "POST",
          body: JSON.stringify({ abandon: true }),
        });
        window.location.href = res.data.notebook_url || "/mistakes";
      } catch (err) {
        showErr(err.message);
      }
    });

    loadSession();
  }

  // ---------- Results page ----------
  if (window.remediationResultsConfig) {
    const sessionId = window.remediationResultsConfig.sessionId;
    const alertBox = document.getElementById("res-alert");
    const summaryEl = document.getElementById("res-summary");
    const itemsEl = document.getElementById("res-items");

    (async () => {
      try {
        const res = await apiJson(`/api/remediation/${sessionId}/results`);
        const d = res.data;
        summaryEl.hidden = false;

        const modeText = d.mode === "mistakes_only" ? "Chỉ luyện câu sai" : "Ôn thích ứng";
        document.getElementById("res-meta").textContent =
          `${modeText} · Mức đầu phiên ${d.initial_level}/10 → cuối phiên ${d.final_level}/10 (${d.level_tier})`;
        document.getElementById("res-acc").textContent = `${d.accuracy_percent}%`;
        document.getElementById("res-counts").textContent =
          `${d.correct_count} / ${d.wrong_count} / ${d.unanswered_count}`;
        document.getElementById("res-newly-mastered").textContent = String(d.newly_mastered_count || 0);
        document.getElementById("res-still-review").textContent = String(d.still_needs_review_count || 0);

        const sb = d.source_breakdown || {};
        document.getElementById("res-source-summary").textContent =
          `Cơ cấu đã làm — Câu sai: ${sb.mistake?.total || 0} (đúng ${sb.mistake?.correct || 0}) · ` +
          `Chủ đề yếu: ${sb.weak_topic?.total || 0} (đúng ${sb.weak_topic?.correct || 0}) · ` +
          `Thử thách: ${sb.challenge?.total || 0} (đúng ${sb.challenge?.correct || 0}). ` +
          "Lưu ý: đây là thống kê riêng của phiên này, không ảnh hưởng điểm thi chính thức.";

        const frag = document.createDocumentFragment();
        (d.items || []).forEach((it) => {
          const card = el("article", { className: "nb-card" },
            el("div", { className: "nb-badges" },
              el("span", { className: `nb-badge nb-badge-source-${it.source}`, text: SOURCE_LABELS[it.source] || it.source }),
              el("span", { className: `nb-badge ${it.is_correct ? "nb-badge-mastered" : "nb-badge-new"}`, text: it.is_correct ? "Đúng" : "Sai" }),
              el("span", { className: "nb-badge", text: `Độ khó ${it.difficulty}/10` })
            ),
            el("h3", { className: "nb-card-title", text: `Câu ${it.order_num}: ${it.content}` }),
            el("div", { className: "nb-options" },
              ...(it.options || []).map((o) => {
                const cls = ["nb-option"];
                const tags = [];
                if (o.id === it.correct_option_id) { cls.push("is-correct"); tags.push("Đáp án đúng"); }
                if (o.id === it.selected_option_id && !it.is_correct) { cls.push("is-wrong"); tags.push("Bạn đã chọn"); }
                return el("div", { className: cls.join(" ") },
                  el("span", { text: o.content }),
                  tags.length ? el("span", { className: "nb-badge", text: tags.join(" · ") }) : null
                );
              })
            ),
            el("div", { className: "nb-explanation", text: it.explanation ? `Giải thích: ${it.explanation}` : "Câu hỏi chưa có lời giải chi tiết." })
          );
          frag.append(card);
        });
        itemsEl.replaceChildren(frag);
        typeset(itemsEl);
      } catch (err) {
        alertBox.textContent = err.message;
        alertBox.hidden = false;
      }
    })();
  }
})();
