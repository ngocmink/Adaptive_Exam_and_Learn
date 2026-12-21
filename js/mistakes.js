(() => {
  const cfg = window.notebookConfig || {};
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";

  const els = {
    kpiTotal: document.getElementById("kpi-total"),
    kpiNeeds: document.getElementById("kpi-needs"),
    kpiMastered: document.getElementById("kpi-mastered"),
    kpiDue: document.getElementById("kpi-due"),
    kpiNew: document.getElementById("kpi-new"),
    kpiReviewing: document.getElementById("kpi-reviewing"),
    kpiWrongAttempts: document.getElementById("kpi-wrong-attempts"),
    progressLabel: document.getElementById("progress-label"),
    progressTrack: document.getElementById("progress-track"),
    progressFill: document.getElementById("progress-fill"),
    topicPanel: document.getElementById("topic-panel"),
    multiLessonNote: document.getElementById("multi-lesson-note"),
    topicTableBody: document.querySelector("#topic-table tbody"),
    topicChartCanvas: document.getElementById("topic-chart"),

    fSearch: document.getElementById("f-search"),
    fSubject: document.getElementById("f-subject"),
    fLesson: document.getElementById("f-lesson"),
    fStatus: document.getElementById("f-status"),
    fSort: document.getElementById("f-sort"),
    fDue: document.getElementById("f-due"),
    fDifficulty: document.getElementById("f-difficulty"),
    filterCount: document.getElementById("filter-count"),
    btnClearFilters: document.getElementById("btn-clear-filters"),

    selectionBar: document.getElementById("selection-bar"),
    selectedCount: document.getElementById("selected-count"),
    btnSelectPage: document.getElementById("btn-select-page"),
    btnClearSelection: document.getElementById("btn-clear-selection"),
    btnPracticeSelected: document.getElementById("btn-practice-selected"),

    globalAlert: document.getElementById("global-alert"),
    list: document.getElementById("mistakes-list"),
    pagination: document.getElementById("mistakes-pagination"),

    btnReviewToday: document.getElementById("btn-review-today"),
    btnRetryMistakes: document.getElementById("btn-retry-mistakes"),

    modalBackdrop: document.getElementById("rem-modal-backdrop"),
    modalClose: document.getElementById("rem-modal-close"),
    modalCancel: document.getElementById("m-btn-cancel"),
    modalStart: document.getElementById("m-btn-start"),
    modalSelectedNote: document.getElementById("rem-modal-selected-note"),
    mMode: document.getElementById("m-mode"),
    mSubject: document.getElementById("m-subject"),
    mLesson: document.getElementById("m-lesson"),
    mCriterion: document.getElementById("m-criterion"),
    mCount: document.getElementById("m-count"),
    mCustomWrap: document.getElementById("m-custom-wrap"),
    mCountCustom: document.getElementById("m-count-custom"),
    mIncludeMastered: document.getElementById("m-include-mastered"),
    mPreviewBox: document.getElementById("m-preview-box"),

    toast: document.getElementById("nb-toast"),
  };

  let filtersData = { subjects: [], lessons: [] };
  let activeAttemptId = cfg.initialAttemptId || "";
  let currentPage = 1;
  let currentItems = [];
  let lastPagination = { page: 1, limit: 10, total_records: 0, total_pages: 0 };
  let selectedIds = new Set();
  let selectedMeta = new Map(); // qid -> { subject_id }
  let expandedId = null;
  let listSeq = 0;
  let summarySeq = 0;
  let previewSeq = 0;
  let topicChart = null;
  let lastFocusedEl = null;
  let startingSession = false;
  let searchTimer = null;
  const IDEM_STORAGE_KEY = "vise_nb_pending_start_idem";

  const STATUS_LABEL = {
    NEW: "Mới sai",
    REVIEWING: "Đang ôn",
    MASTERED: "Đã thành thạo",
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

  function formatDate(iso) {
    if (!iso) return "—";
    try {
      return new Intl.DateTimeFormat("vi-VN", {
        day: "2-digit", month: "2-digit", year: "numeric",
        timeZone: "Asia/Ho_Chi_Minh",
      }).format(new Date(iso));
    } catch {
      return iso.slice(0, 10);
    }
  }

  function showToast(message) {
    els.toast.textContent = message;
    els.toast.hidden = false;
    clearTimeout(showToast._t);
    showToast._t = setTimeout(() => { els.toast.hidden = true; }, 3200);
  }

  function showAlert(msg) {
    if (!msg) {
      els.globalAlert.hidden = true;
      els.globalAlert.textContent = "";
      return;
    }
    els.globalAlert.textContent = msg;
    els.globalAlert.hidden = false;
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
      err.data = body?.data || {};
      throw err;
    }
    return body;
  }

  function buildFilterParams({ includePaging = true } = {}) {
    const p = new URLSearchParams();
    const search = els.fSearch.value.trim();
    if (search) p.set("search", search);
    if (els.fSubject.value) p.set("subject_id", els.fSubject.value);
    if (els.fLesson.value) p.set("lesson_id", els.fLesson.value);
    if (els.fStatus.value) p.set("status", els.fStatus.value);
    if (els.fDue.checked) p.set("due_only", "true");
    if (els.fDifficulty.value.trim()) p.set("difficulty", els.fDifficulty.value.trim());
    if (activeAttemptId) p.set("attempt_id", activeAttemptId);
    if (includePaging) {
      p.set("sort", els.fSort.value || "recent");
      p.set("page", String(currentPage));
      p.set("per_page", "10");
    }
    return p;
  }

  function populateLessonSelect(selectEl, subjectId) {
    const prev = selectEl.value;
    selectEl.replaceChildren(new Option("Tất cả bài học", ""));
    const list = subjectId
      ? filtersData.lessons.filter((l) => String(l.subject_id) === String(subjectId))
      : filtersData.lessons;
    list.forEach((l) => selectEl.append(new Option(`${l.code}: ${l.title} (${l.mistake_count})`, String(l.id))));
    if (list.some((l) => String(l.id) === prev)) selectEl.value = prev;
  }

  async function loadFilters() {
    const res = await apiJson("/api/mistakes/filters");
    filtersData = res.data || { subjects: [], lessons: [] };

    els.fSubject.replaceChildren(new Option("Tất cả môn", ""));
    els.mSubject.replaceChildren();
    filtersData.subjects.forEach((s) => {
      els.fSubject.append(new Option(`${s.name} (${s.mistake_count})`, String(s.id)));
      els.mSubject.append(new Option(`${s.name} (${s.mistake_count} câu sai)`, String(s.id)));
    });
    if (cfg.initialSubjectId && filtersData.subjects.some((s) => String(s.id) === String(cfg.initialSubjectId))) {
      els.fSubject.value = String(cfg.initialSubjectId);
      els.mSubject.value = String(cfg.initialSubjectId);
    }
    populateLessonSelect(els.fLesson, els.fSubject.value);
    populateLessonSelect(els.mLesson, els.mSubject.value);
  }

  function renderSummary(d) {
    els.kpiTotal.textContent = d.total_unique_mistakes;
    els.kpiNeeds.textContent = d.needs_remediation;
    els.kpiMastered.textContent = d.mastered_count;
    els.kpiDue.textContent = d.due_count;
    els.kpiNew.textContent = d.new_count;
    els.kpiReviewing.textContent = d.reviewing_count;
    els.kpiWrongAttempts.textContent = d.total_wrong_attempts;

    const pct = Number(d.progress_percent || 0);
    els.progressLabel.textContent = `${d.mastered_count} / ${d.total_unique_mistakes} câu (${pct}%)`;
    els.progressFill.style.width = `${Math.max(0, Math.min(100, pct))}%`;
    els.progressTrack.setAttribute("aria-valuenow", String(pct));

    const topics = d.topic_breakdown || [];
    if (!topics.length) {
      els.topicPanel.hidden = true;
      return;
    }
    els.topicPanel.hidden = false;
    els.multiLessonNote.textContent = d.multi_lesson_note || "";

    els.topicTableBody.replaceChildren();
    topics.forEach((t) => {
      els.topicTableBody.append(
        el("tr", {},
          el("td", { text: t.label }),
          el("td", { text: String(t.needs_remediation) }),
          el("td", { text: String(t.mastered) }),
          el("td", { text: String(t.wrong_attempts) }),
        )
      );
    });

    if (typeof window.Chart === "function" && els.topicChartCanvas) {
      els.topicChartCanvas.parentElement.hidden = false;
      const labels = topics.map((t) => t.label.length > 26 ? `${t.label.slice(0, 26)}…` : t.label);
      const needsData = topics.map((t) => t.needs_remediation);
      const masteredData = topics.map((t) => t.mastered);
      if (topicChart) topicChart.destroy();
      topicChart = new window.Chart(els.topicChartCanvas, {
        type: "bar",
        data: {
          labels,
          datasets: [
            { label: "Cần khắc phục", data: needsData, backgroundColor: "#d97706" },
            { label: "Đã thành thạo", data: masteredData, backgroundColor: "#1b8a4b" },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            x: { stacked: true },
            y: { stacked: true, beginAtZero: true, ticks: { precision: 0 } },
          },
          plugins: { legend: { position: "bottom" } },
        },
      });
    } else if (els.topicChartCanvas) {
      // L04: Hide empty canvas when Chart.js CDN is unavailable; table fallback stays visible
      els.topicChartCanvas.parentElement.hidden = true;
    }
  }

  async function refreshSummary() {
    const seq = ++summarySeq;
    try {
      const p = buildFilterParams({ includePaging: false });
      const res = await apiJson(`/api/mistakes/summary?${p}`);
      if (seq !== summarySeq) return;
      renderSummary(res.data);
    } catch (err) {
      if (seq !== summarySeq) return;
      showAlert(err.message);
    }
  }

  function updateSelectionBar() {
    const count = selectedIds.size;
    els.selectedCount.textContent = String(count);
    els.selectionBar.hidden = count === 0 && currentItems.length === 0;
    els.btnPracticeSelected.disabled = count === 0;
    els.btnClearSelection.disabled = count === 0;
  }

  function renderEmptyState() {
    const hasFilter = Boolean(
      els.fSearch.value.trim() || els.fSubject.value || els.fLesson.value ||
      els.fStatus.value || els.fDue.checked || els.fDifficulty.value.trim()
    );
    const totalAll = Number(els.kpiTotal.textContent || 0);
    let title = "Chưa có câu sai nào";
    let desc = "Khi bạn hoàn thành bài kiểm tra hoặc luyện tập có câu trả lời sai, chúng sẽ xuất hiện tại đây để ôn tập.";
    if (hasFilter) {
      title = "Không tìm thấy câu phù hợp bộ lọc";
      desc = "Hãy thử bỏ bớt điều kiện lọc hoặc đổi từ khóa tìm kiếm.";
    } else if (totalAll > 0 && els.fDue.checked) {
      title = "Không có câu nào đến hạn ôn";
      desc = "Tuyệt vời! Bạn đã xử lý xong các câu đến hạn. Bạn có thể bỏ lọc đến hạn để ôn duy trì.";
    } else if (totalAll > 0 && els.fStatus.value === "NEW") {
      title = "Không còn câu mới sai";
      desc = "Tất cả câu sai đều đã được ôn tập hoặc đánh dấu thành thạo.";
    }
    els.list.replaceChildren(
      el("div", { className: "nb-panel nb-empty" },
        el("h3", { text: title }),
        el("p", { text: desc })
      )
    );
  }

  function buildDetailNode(detail, cardEl) {
    const container = el("div", { className: "nb-detail" });
    if (detail.snapshot_notice) {
      container.append(el("div", { className: "nb-alert nb-alert-info", text: detail.snapshot_notice }));
    }
    if (detail.last_wrong_option_missing) {
      container.append(el("div", { className: "nb-alert nb-alert-warn", text: "Phương án bạn đã chọn trước đây không còn tồn tại trong câu hỏi hiện tại." }));
    }

    const optsWrap = el("div", { className: "nb-options" });
    (detail.options || []).forEach((o) => {
      const cls = ["nb-option"];
      const labels = [];
      if (o.is_correct) { cls.push("is-correct"); labels.push("Đáp án đúng"); }
      if (o.is_last_wrong_selected) { cls.push("is-wrong"); labels.push("Bạn đã chọn sai gần nhất"); }
      optsWrap.append(
        el("div", { className: cls.join(" ") },
          el("span", { text: o.content }),
          labels.length ? el("span", { className: "nb-badge", text: labels.join(" · ") }) : null
        )
      );
    });
    container.append(optsWrap);

    container.append(
      el("div", { className: "nb-explanation" },
        el("strong", { text: "Giải thích: " }),
        el("span", { text: detail.explanation || "Câu hỏi này chưa có lời giải chi tiết." })
      )
    );

    // Note editor with strict optimistic version check (H03: unsaved starts at 0)
    let currentNoteVersion = detail.note_version ?? 0;
    let savedNoteText = detail.note || "";
    const textarea = el("textarea", {
      className: "nb-textarea",
      rows: "3",
      maxlength: "2000",
      placeholder: "Ghi chú lại công thức, bẫy dễ nhầm hoặc ý chính cần nhớ...",
    });
    textarea.value = savedNoteText;
    const counter = el("span", { text: `${textarea.value.length} / 2000` });
    const dirtyHint = el("span", { style: "color:var(--nb-warning);", text: "" });
    const noteMsg = el("div", { className: "nb-alert", hidden: "hidden" });

    textarea.addEventListener("input", () => {
      counter.textContent = `${textarea.value.length} / 2000`;
      dirtyHint.textContent = textarea.value !== savedNoteText ? "Chưa lưu thay đổi" : "";
    });

    const saveBtn = el("button", {
      type: "button",
      className: "nb-btn nb-btn-primary nb-btn-sm",
      text: "Lưu ghi chú",
      onClick: async () => {
        saveBtn.disabled = true;
        noteMsg.hidden = true;
        try {
          const res = await apiJson(`/api/mistakes/${detail.question_id}/note`, {
            method: "PATCH",
            body: JSON.stringify({ note: textarea.value, note_version: currentNoteVersion }),
          });
          savedNoteText = res.data.note || "";
          currentNoteVersion = res.data.note_version;
          dirtyHint.textContent = "";
          showToast("Đã lưu ghi chú.");
        } catch (err) {
          noteMsg.className = "nb-alert nb-alert-error";
          noteMsg.textContent = err.message;
          noteMsg.hidden = false;
        } finally {
          saveBtn.disabled = false;
        }
      },
    });
    const cancelBtn = el("button", {
      type: "button",
      className: "nb-btn nb-btn-sm",
      text: "Hủy",
      onClick: () => {
        textarea.value = savedNoteText;
        counter.textContent = `${textarea.value.length} / 2000`;
        dirtyHint.textContent = "";
        noteMsg.hidden = true;
      },
    });
    const deleteBtn = el("button", {
      type: "button",
      className: "nb-btn nb-btn-sm nb-btn-danger",
      text: "Xóa ghi chú",
      onClick: async () => {
        deleteBtn.disabled = true;
        try {
          const res = await apiJson(`/api/mistakes/${detail.question_id}/note`, {
            method: "PATCH",
            body: JSON.stringify({ note: "", note_version: currentNoteVersion }),
          });
          textarea.value = "";
          savedNoteText = "";
          currentNoteVersion = res.data.note_version;
          counter.textContent = "0 / 2000";
          dirtyHint.textContent = "";
          showToast("Đã xóa ghi chú.");
        } catch (err) {
          noteMsg.className = "nb-alert nb-alert-error";
          noteMsg.textContent = err.message;
          noteMsg.hidden = false;
        } finally {
          deleteBtn.disabled = false;
        }
      },
    });

    container.append(
      el("div", { className: "nb-note-box" },
        el("strong", { text: "Ghi chú cá nhân" }),
        noteMsg,
        textarea,
        el("div", { className: "nb-note-footer" },
          el("div", {}, counter, " · ", dirtyHint),
          el("div", { style: "display:flex;gap:6px;flex-wrap:wrap;" }, saveBtn, cancelBtn, deleteBtn)
        )
      )
    );

    // L05: Paginated history timeline inside detail drawer
    const historyWrap = el("div", { style: "margin-top:12px;" });
    function renderHistorySection(histData, histPag) {
      historyWrap.replaceChildren(
        el("strong", { style: "font-size:13.5px;", text: "Lịch sử làm câu này" })
      );
      if (!histData || !histData.length) {
        historyWrap.append(el("div", { style: "font-size:13px;color:var(--nb-muted);margin-top:4px;", text: "Chưa có lịch sử." }));
        return;
      }
      const ul = el("ul", { className: "nb-history-list" });
      histData.forEach((h) => {
        const tag = h.is_remediation ? "Ôn tập" : (h.is_adaptive ? "Thích ứng" : "Bài thi");
        ul.append(
          el("li", { className: "nb-history-item" },
            el("span", { text: `${formatDate(h.submitted_at)} · ${tag}: ${h.assessment_title}` }),
            el("span", {
              className: `nb-badge ${h.is_correct ? "nb-badge-mastered" : "nb-badge-new"}`,
              text: h.is_correct ? "Đúng" : "Sai",
            })
          )
        );
      });
      historyWrap.append(ul);
      if (histPag && histPag.total_pages > 1) {
        const hPrev = el("button", {
          type: "button",
          className: "nb-btn nb-btn-sm",
          text: "Trước",
          disabled: histPag.page <= 1 ? "disabled" : null,
          onClick: async () => {
            const res = await apiJson(`/api/mistakes/${detail.question_id}?page=${histPag.page - 1}&per_page=${histPag.limit || 10}`);
            renderHistorySection(res.data.history, res.data.history_pagination);
          },
        });
        const hNext = el("button", {
          type: "button",
          className: "nb-btn nb-btn-sm",
          text: "Sau",
          disabled: histPag.page >= histPag.total_pages ? "disabled" : null,
          onClick: async () => {
            const res = await apiJson(`/api/mistakes/${detail.question_id}?page=${histPag.page + 1}&per_page=${histPag.limit || 10}`);
            renderHistorySection(res.data.history, res.data.history_pagination);
          },
        });
        historyWrap.append(
          el("div", { className: "nb-pagination", style: "margin-top:8px;" },
            hPrev,
            el("span", { style: "font-size:12.5px;color:var(--nb-muted);", text: `Trang ${histPag.page} / ${histPag.total_pages} (${histPag.total_records} lượt)` }),
            hNext
          )
        );
      }
    }
    renderHistorySection(detail.history || [], detail.history_pagination);
    container.append(historyWrap);

    typeset(cardEl);
    return container;
  }

  function renderList(items, pag) {
    currentItems = items || [];
    if (pag) lastPagination = pag;
    els.filterCount.textContent = lastPagination ? `${lastPagination.total_records} câu` : "";
    if (!currentItems.length) {
      renderEmptyState();
      els.pagination.replaceChildren();
      updateSelectionBar();
      return;
    }

    const frag = document.createDocumentFragment();
    currentItems.forEach((item) => {
      const isSelected = selectedIds.has(item.question_id);
      const card = el("article", { className: `nb-card${isSelected ? " is-selected" : ""}` });

      const cb = el("input", {
        type: "checkbox",
        className: "nb-card-check",
        "aria-label": `Chọn câu #${item.question_id}`,
      });
      cb.checked = isSelected;
      cb.addEventListener("change", () => {
        if (cb.checked) {
          selectedIds.add(item.question_id);
          selectedMeta.set(item.question_id, { subject_id: item.subject_id });
          card.classList.add("is-selected");
        } else {
          selectedIds.delete(item.question_id);
          selectedMeta.delete(item.question_id);
          card.classList.remove("is-selected");
        }
        updateSelectionBar();
      });

      const badges = el("div", { className: "nb-badges" },
        el("span", { className: "nb-badge", text: item.subject_name }),
        el("span", { className: `nb-badge nb-badge-${item.status.toLowerCase()}`, text: STATUS_LABEL[item.status] || item.status }),
        item.is_due && item.can_practice ? el("span", { className: "nb-badge nb-badge-due", text: "Đến hạn ôn" }) : null,
        !item.is_active ? el("span", { className: "nb-badge nb-badge-inactive", text: "Đã ngừng hoạt động" }) : null,
        item.has_note ? el("span", { className: "nb-badge", text: "Có ghi chú" }) : null
      );

      const lessonText = (item.lessons || []).map((l) => `${l.code}`).join(", ") || item.topic || "Chưa gán bài học";
      const meta = el("div", { className: "nb-card-meta" },
        el("span", { text: `Bài học: ${lessonText}` }),
        el("span", { text: `Độ khó: ${item.difficulty}/10` }),
        el("span", { text: `Sai: ${item.wrong_count} lần` }),
        el("span", { text: `Lần sai cuối: ${formatDate(item.last_wrong_at)}` }),
        el("span", { text: `Chuỗi đúng: ${item.correct_streak} ngày` }),
        el("span", { text: `Ôn tiếp: ${formatDate(item.next_review_at)}` })
      );

      const detailSlot = el("div", {});
      const toggleBtn = el("button", {
        type: "button",
        className: "nb-btn nb-btn-sm",
        text: expandedId === item.question_id ? "Ẩn chi tiết" : "Xem chi tiết & ghi chú",
        onClick: async () => {
          if (detailSlot.childElementCount > 0) {
            detailSlot.replaceChildren();
            expandedId = null;
            toggleBtn.textContent = "Xem chi tiết & ghi chú";
            return;
          }
          toggleBtn.disabled = true;
          toggleBtn.textContent = "Đang tải…";
          try {
            const res = await apiJson(`/api/mistakes/${item.question_id}`);
            detailSlot.replaceChildren(buildDetailNode(res.data, card));
            expandedId = item.question_id;
            toggleBtn.textContent = "Ẩn chi tiết";
          } catch (err) {
            showToast(err.message);
            toggleBtn.textContent = "Xem chi tiết & ghi chú";
          } finally {
            toggleBtn.disabled = false;
          }
        },
      });

      const isMastered = item.status === "MASTERED";
      const masteryBtn = el("button", {
        type: "button",
        className: `nb-btn nb-btn-sm ${isMastered ? "" : "nb-btn-success"}`,
        text: isMastered ? "Bỏ đánh dấu thành thạo" : "Đánh dấu thành thạo",
        onClick: async () => {
          masteryBtn.disabled = true;
          try {
            await apiJson(`/api/mistakes/${item.question_id}/mastery`, {
              method: "PATCH",
              body: JSON.stringify({ mastered: !isMastered }),
            });
            showToast(!isMastered ? "Đã đánh dấu thành thạo." : "Đã đưa câu về danh sách cần ôn.");
            await Promise.all([refreshSummary(), refreshList()]);
          } catch (err) {
            showToast(err.message);
            masteryBtn.disabled = false;
          }
        },
      });

      const practiceOneBtn = item.can_practice ? el("button", {
        type: "button",
        className: "nb-btn nb-btn-sm nb-btn-primary",
        text: "Luyện câu này",
        onClick: () => {
          openModal({
            mode: "mistakes_only",
            subjectId: item.subject_id,
            criterion: "selected",
            selectedOverride: [item.question_id],
            trigger: practiceOneBtn,
          });
        },
      }) : null;

      // Báo lỗi câu hỏi (js/question_report.js handles the click)
      const reportBtn = window.QuestionReport ? el("button", {
        type: "button",
        className: "nb-btn nb-btn-sm",
        "data-report-question": item.question_id,
        title: "Báo lỗi câu hỏi này cho giáo viên",
        text: "⚑ Báo lỗi",
      }) : null;

      const body = el("div", { className: "nb-card-body" },
        badges,
        el("h3", { className: "nb-card-title", text: item.content }),
        meta,
        el("div", { className: "nb-card-actions" }, toggleBtn, masteryBtn, practiceOneBtn, reportBtn),
        detailSlot
      );

      card.append(el("div", { className: "nb-card-head" }, cb, body));
      frag.append(card);
    });
    if (window.QuestionReport?.markPending) setTimeout(() => window.QuestionReport.markPending(), 0);

    els.list.replaceChildren(frag);
    typeset(els.list);
    renderPagination(pag);
    updateSelectionBar();
  }

  function renderPagination(pag) {
    els.pagination.replaceChildren();
    if (!pag || pag.total_pages <= 1) return;
    const prevBtn = el("button", {
      type: "button", className: "nb-btn nb-btn-sm", text: "Trước",
      disabled: pag.page <= 1 ? "disabled" : null,
      onClick: () => { currentPage = Math.max(1, pag.page - 1); refreshList(); },
    });
    const info = el("span", { style: "font-size:13.5px;color:var(--nb-muted);", text: `Trang ${pag.page} / ${pag.total_pages}` });
    const nextBtn = el("button", {
      type: "button", className: "nb-btn nb-btn-sm", text: "Sau",
      disabled: pag.page >= pag.total_pages ? "disabled" : null,
      onClick: () => { currentPage = Math.min(pag.total_pages, pag.page + 1); refreshList(); },
    });
    els.pagination.append(prevBtn, info, nextBtn);
  }

  async function refreshList() {
    const seq = ++listSeq;
    showAlert("");
    try {
      const p = buildFilterParams({ includePaging: true });
      const res = await apiJson(`/api/mistakes?${p}`);
      if (seq !== listSeq) return;
      renderList(res.data, res.pagination);
    } catch (err) {
      if (seq !== listSeq) return;
      showAlert(err.message);
    }
  }

  // ---------- Modal & Preview ----------
  let modalSelectedOverride = null;

  function getSelectedOptionState() {
    const selectedOpt = els.mCriterion.querySelector('option[value="selected"]');
    const chosenIds = modalSelectedOverride || Array.from(selectedIds);
    if (selectedOpt) {
      selectedOpt.disabled = chosenIds.length === 0;
    }
    return chosenIds;
  }

  function getOrCreateIdemKey(payload) {
    const sig = JSON.stringify(payload);
    try {
      const raw = window.sessionStorage.getItem(IDEM_STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && parsed.sig === sig && parsed.key) return parsed.key;
      }
      const key = `nb-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
      window.sessionStorage.setItem(IDEM_STORAGE_KEY, JSON.stringify({ sig, key }));
      return key;
    } catch {
      return `nb-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
    }
  }

  function clearIdemKey() {
    try { window.sessionStorage.removeItem(IDEM_STORAGE_KEY); } catch {}
  }

  function getModalPayload() {
    const countVal = els.mCount.value === "custom"
      ? Number(els.mCountCustom.value || 10)
      : Number(els.mCount.value || 10);
    const chosenIds = getSelectedOptionState();
    const useSelected = els.mCriterion.value === "selected" || Boolean(modalSelectedOverride);
    return {
      mode: els.mMode.value,
      subject_id: Number(els.mSubject.value),
      lesson_id: els.mLesson.value ? Number(els.mLesson.value) : null,
      count: Math.max(1, Math.min(50, Math.round(countVal || 10))),
      criterion: useSelected ? "selected" : els.mCriterion.value,
      include_mastered: els.mIncludeMastered.checked,
      selected_question_ids: useSelected ? chosenIds : [],
    };
  }

  async function refreshPreview() {
    if (!els.mSubject.value) {
      els.mPreviewBox.textContent = "Chưa có môn học nào có câu sai để luyện tập.";
      els.modalStart.disabled = true;
      return;
    }
    const payload = getModalPayload();
    if (payload.criterion === "selected" && (!payload.selected_question_ids || payload.selected_question_ids.length === 0)) {
      els.mPreviewBox.textContent = "Bạn chưa chọn câu hỏi nào. Hãy chọn ít nhất 1 câu hoặc đổi tiêu chí chọn câu.";
      els.modalStart.disabled = true;
      return;
    }
    const seq = ++previewSeq;
    els.mPreviewBox.textContent = "Đang tính toán số câu khả dụng…";
    els.modalStart.disabled = true;
    try {
      const res = await apiJson("/api/remediation/preview", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      if (seq !== previewSeq) return;
      const d = res.data;
      const lines = [
        `Trình độ ước lượng: ${d.level}/10 (${d.level_tier})`,
        `Số câu sẽ luyện: ${d.available_total} / ${d.requested_count} câu`,
      ];
      if (d.mode === "adaptive_remediation") {
        const q = d.planned_quota;
        lines.push(`Phân bổ dự kiến: ${q.mistake} câu sai · ${q.weak_topic} chủ đề yếu · ${q.challenge} thử thách`);
      }
      const box = el("div", {}, ...lines.map((l) => el("div", { text: l })));
      (d.warnings || []).forEach((w) => box.append(el("div", { style: "color:var(--nb-warning);margin-top:4px;", text: w })));
      els.mPreviewBox.replaceChildren(box);
      els.modalStart.disabled = !d.can_start;
    } catch (err) {
      if (seq !== previewSeq) return;
      els.mPreviewBox.textContent = err.message;
      els.modalStart.disabled = true;
    }
  }

  function openModal({ mode = "adaptive_remediation", subjectId = null, criterion = "due", selectedOverride = null, trigger = null } = {}) {
    lastFocusedEl = trigger || document.activeElement;
    modalSelectedOverride = selectedOverride;
    els.mMode.value = mode;
    if (subjectId && filtersData.subjects.some((s) => String(s.id) === String(subjectId))) {
      els.mSubject.value = String(subjectId);
    } else if (els.fSubject.value) {
      els.mSubject.value = els.fSubject.value;
    }
    populateLessonSelect(els.mLesson, els.mSubject.value);
    const countSel = (selectedOverride || Array.from(selectedIds)).length;
    const selectedOpt = els.mCriterion.querySelector('option[value="selected"]');
    if (selectedOpt) selectedOpt.disabled = countSel === 0;
    if (criterion === "selected" && countSel === 0) {
      els.mCriterion.value = "due";
    } else {
      els.mCriterion.value = criterion;
    }
    if (countSel > 0 && (selectedOverride || criterion === "selected")) {
      els.modalSelectedNote.textContent = `Đang sử dụng ${countSel} câu đã chọn làm giới hạn/hạt giống cho phiên này.`;
      els.modalSelectedNote.hidden = false;
    } else {
      els.modalSelectedNote.hidden = true;
    }
    els.modalBackdrop.hidden = false;
    els.mMode.focus();
    refreshPreview();
  }

  function closeModal() {
    els.modalBackdrop.hidden = true;
    modalSelectedOverride = null;
    if (lastFocusedEl && typeof lastFocusedEl.focus === "function") lastFocusedEl.focus();
  }

  async function startSession() {
    if (startingSession) return;
    startingSession = true;
    els.modalStart.disabled = true;
    els.modalStart.textContent = "Đang tạo phiên…";
    try {
      const payload = getModalPayload();
      const idemKey = getOrCreateIdemKey(payload);
      const res = await apiJson("/api/remediation/start", {
        method: "POST",
        headers: { "Idempotency-Key": idemKey },
        body: JSON.stringify(payload),
      });
      clearIdemKey();
      window.location.href = res.data.session_url;
    } catch (err) {
      els.mPreviewBox.textContent = err.message;
      els.modalStart.disabled = false;
      els.modalStart.textContent = "Bắt đầu luyện tập";
      startingSession = false;
    }
  }

  // ---------- Events ----------
  function onFilterChange() {
    currentPage = 1;
    Promise.all([refreshSummary(), refreshList()]);
  }

  els.fSearch.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(onFilterChange, 300);
  });
  els.fSubject.addEventListener("change", () => {
    populateLessonSelect(els.fLesson, els.fSubject.value);
    onFilterChange();
  });
  els.fLesson.addEventListener("change", onFilterChange);
  els.fStatus.addEventListener("change", onFilterChange);
  els.fSort.addEventListener("change", () => { currentPage = 1; refreshList(); });
  els.fDue.addEventListener("change", onFilterChange);
  els.fDifficulty.addEventListener("change", onFilterChange);

  els.btnClearFilters.addEventListener("click", () => {
    els.fSearch.value = "";
    els.fSubject.value = "";
    populateLessonSelect(els.fLesson, "");
    els.fLesson.value = "";
    els.fStatus.value = "";
    els.fSort.value = "recent";
    els.fDue.checked = false;
    els.fDifficulty.value = "";
    activeAttemptId = "";
    try {
      const url = new URL(window.location.href);
      if (url.searchParams.has("attempt_id")) {
        url.searchParams.delete("attempt_id");
        window.history.replaceState({}, "", url.toString());
      }
    } catch {}
    onFilterChange();
  });

  els.btnSelectPage.addEventListener("click", () => {
    currentItems.forEach((it) => {
      if (it.can_practice) {
        selectedIds.add(it.question_id);
        selectedMeta.set(it.question_id, { subject_id: it.subject_id });
      }
    });
    renderList(currentItems, lastPagination);
  });
  els.btnClearSelection.addEventListener("click", () => {
    selectedIds.clear();
    selectedMeta.clear();
    refreshList();
  });
  els.btnPracticeSelected.addEventListener("click", () => {
    const subjects = new Set(Array.from(selectedMeta.values()).map((m) => m.subject_id));
    if (subjects.size > 1) {
      showToast("Các câu đã chọn thuộc nhiều môn học. Vui lòng lọc và chọn câu trong cùng 1 môn trước khi luyện.");
      return;
    }
    const sid = subjects.values().next().value || null;
    openModal({ mode: "mistakes_only", subjectId: sid, criterion: "selected", trigger: els.btnPracticeSelected });
  });

  els.btnReviewToday.addEventListener("click", () => openModal({ mode: "adaptive_remediation", criterion: "due", trigger: els.btnReviewToday }));
  els.btnRetryMistakes.addEventListener("click", () => openModal({ mode: "mistakes_only", criterion: "most_wrong", trigger: els.btnRetryMistakes }));

  els.modalClose.addEventListener("click", closeModal);
  els.modalCancel.addEventListener("click", closeModal);
  els.modalBackdrop.addEventListener("click", (e) => { if (e.target === els.modalBackdrop) closeModal(); });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !els.modalBackdrop.hidden) closeModal();
  });

  els.mSubject.addEventListener("change", () => {
    populateLessonSelect(els.mLesson, els.mSubject.value);
    refreshPreview();
  });
  els.mMode.addEventListener("change", refreshPreview);
  els.mLesson.addEventListener("change", refreshPreview);
  els.mCriterion.addEventListener("change", refreshPreview);
  els.mIncludeMastered.addEventListener("change", refreshPreview);
  els.mCount.addEventListener("change", () => {
    els.mCustomWrap.hidden = els.mCount.value !== "custom";
    refreshPreview();
  });
  els.mCountCustom.addEventListener("change", refreshPreview);
  els.modalStart.addEventListener("click", startSession);

  // ---------- Init ----------
  (async () => {
    try {
      await loadFilters();
      await Promise.all([refreshSummary(), refreshList()]);
    } catch (err) {
      showAlert(err.message);
    }
  })();
})();
