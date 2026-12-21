(() => {
  const config = window.accountDashboardConfig;
  const subjectFilter = document.querySelector("#subject-filter");
  const subjectMessage = document.querySelector("#subject-message");
  const searchInput = document.querySelector("#content-search");
  const paginationNav = document.querySelector("#account-pagination");
  const cards = document.querySelector("#account-cards");
  const message = document.querySelector("#account-message");
  const tabs = Array.from(document.querySelectorAll(".learner-tab[data-kind]"));
  const logoutButton = document.querySelector("#logout-button");
  if (!config || !subjectFilter || !cards || !message) return;

  const PAGE_SIZE = 8;
  let kind = "materials";
  let recordsRequestId = 0;
  let currentPage = 1;
  let searchQuery = "";
  let searchDebounceTimer = null;
  let miniChartInstance = null;
  const canFavorite = config.canFavorite === true && Boolean(config.favoritesUrl);
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";

  const EMPTY_SVG = `
    <svg class="ds-empty-illustration" viewBox="0 0 160 112" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <rect x="20" y="18" width="120" height="80" rx="12" fill="#EFF3FA" stroke="#C9D2E0" stroke-width="2"/>
      <rect x="36" y="34" width="52" height="8" rx="4" fill="#1A3667" fill-opacity="0.85"/>
      <rect x="36" y="48" width="84" height="6" rx="3" fill="#C9D2E0"/>
      <rect x="36" y="60" width="68" height="6" rx="3" fill="#C9D2E0"/>
      <circle cx="118" cy="76" r="18" fill="#FDEEF5" stroke="#C81D67" stroke-width="2"/>
      <path d="M112 76.5L116.5 81L125 72" stroke="#C81D67" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
  `;

  async function getJson(url, { method = "GET", headers = {} } = {}) {
    const response = await fetch(url, { method, headers: { Accept: "application/json", ...headers } });
    let body;
    try {
      body = await response.json();
    } catch {
      throw new Error("Máy chủ trả về dữ liệu không hợp lệ.");
    }
    if (!response.ok || !body?.success) {
      throw new Error(body?.message || "Không thể tải nội dung lúc này.");
    }
    return body;
  }

  async function getAllPages(endpoint, filters = {}) {
    const records = [];
    let page = 1;
    let totalPages = 1;

    while (page <= totalPages) {
      const url = new URL(endpoint, window.location.origin);
      url.searchParams.set("page", String(page));
      url.searchParams.set("limit", "100");
      Object.entries(filters).forEach(([key, value]) => {
        if (value !== "" && value !== null && value !== undefined) {
          url.searchParams.set(key, String(value));
        }
      });

      const body = await getJson(url);
      if (!Array.isArray(body.data)) {
        throw new Error("Dữ liệu trả về không đúng định dạng.");
      }
      records.push(...body.data);

      const receivedPages = Number(body.pagination?.total_pages ?? 1);
      if (!Number.isInteger(receivedPages) || receivedPages < 0) {
        throw new Error("Thông tin phân trang không hợp lệ.");
      }
      totalPages = receivedPages;
      page += 1;
    }

    return records;
  }

  async function fetchPage(endpoint, filters = {}, page = 1, limit = PAGE_SIZE) {
    const url = new URL(endpoint, window.location.origin);
    url.searchParams.set("page", String(page));
    url.searchParams.set("limit", String(limit));
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== "" && value !== null && value !== undefined) {
        url.searchParams.set(key, String(value));
      }
    });

    const body = await getJson(url);
    if (!Array.isArray(body.data)) {
      throw new Error("Dữ liệu trả về không đúng định dạng.");
    }
    return {
      records: body.data,
      pagination: body.pagination || { page: 1, limit, total_records: body.data.length, total_pages: 1 }
    };
  }

  function appendText(parent, tagName, text, className) {
    const element = document.createElement(tagName);
    element.textContent = text;
    if (className) element.className = className;
    parent.append(element);
    return element;
  }

  function renderSkeletons(count = 6) {
    cards.setAttribute("aria-busy", "true");
    cards.replaceChildren();
    for (let i = 0; i < count; i++) {
      const sk = document.createElement("div");
      sk.className = "learner-card ds-skeleton-card";
      sk.setAttribute("aria-hidden", "true");
      sk.innerHTML = `
        <div class="ds-skeleton ds-skeleton-line sm"></div>
        <div class="ds-skeleton ds-skeleton-line lg"></div>
        <div class="ds-skeleton ds-skeleton-line" style="width:92%"></div>
        <div class="ds-skeleton ds-skeleton-line" style="width:70%"></div>
        <div class="ds-skeleton ds-skeleton-pill"></div>
      `;
      cards.append(sk);
    }
  }

  function renderEmptyState(titleText, bodyText, actionLabel, onAction) {
    cards.setAttribute("aria-busy", "false");
    cards.replaceChildren();
    const box = document.createElement("div");
    box.className = "ds-empty";
    box.innerHTML = EMPTY_SVG;
    appendText(box, "h3", titleText, "ds-empty-title");
    appendText(box, "p", bodyText, "ds-empty-text");
    if (actionLabel && typeof onAction === "function") {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "ds-btn ds-btn-primary";
      btn.textContent = actionLabel;
      btn.addEventListener("click", onAction);
      box.append(btn);
    }
    cards.append(box);
  }


  function setFavoriteState(button, isFavorite) {
    button.setAttribute("aria-pressed", String(isFavorite));
    button.textContent = isFavorite ? "♥ Đã yêu thích" : "♡ Yêu thích";
  }

  function createFavoriteButton(record, recordKind) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "learner-favorite-btn";
    setFavoriteState(button, record.is_favorite === true);
    button.addEventListener("click", () => toggleFavorite(record, button, recordKind));
    return button;
  }

  async function toggleFavorite(record, button, recordKind) {
    if (button.disabled) return;
    const errorLine = button.closest(".learner-card")?.querySelector(".learner-favorite-error");
    const wasFavorite = button.getAttribute("aria-pressed") === "true";
    button.disabled = true;
    if (errorLine) errorLine.textContent = "";
    try {
      const body = await getJson(`${config.favoritesUrl}/${encodeURIComponent(record.id)}`, {
        method: wasFavorite ? "DELETE" : "POST",
        headers: { "X-CSRF-Token": csrfToken },
      });
      const isFavorite = body.data?.is_favorite === true;
      record.is_favorite = isFavorite;
      if (recordKind === "favorites") {
        if (kind === "favorites") await loadRecords(currentPage);
        return;
      }
      setFavoriteState(button, isFavorite);
    } catch (error) {
      if (errorLine) errorLine.textContent = error.message || "Không thể cập nhật yêu thích lúc này.";
    } finally {
      button.disabled = false;
    }
  }

  function createCard(record, recordKind) {
    const card = document.createElement("article");
    card.className = "learner-card";

    if (recordKind === "history") {
      const top = document.createElement("div");
      top.className = "learner-card-top";
      if (record.subject_name) {
        appendText(top, "span", record.subject_name, "ds-badge ds-badge-primary");
      }
      if (record.status === "completed") {
        appendText(
          top,
          "span",
          `${record.score}% · ${record.is_passed ? "Đạt" : "Chưa đạt"}`,
          "ds-badge " + (record.is_passed ? "ds-badge-success" : "ds-badge-danger")
        );
      } else if (record.status === "in_progress") {
        appendText(top, "span", "Đang làm dở", "ds-badge ds-badge-info");
      } else {
        appendText(top, "span", "Đã bỏ qua", "ds-badge");
      }
      card.append(top);

      appendText(card, "h3", record.assessment_title || "Bài kiểm tra", "learner-card-title");

      const meta = document.createElement("p");
      meta.className = "learner-card-meta";
      const parts = [];
      if (record.status === "completed") {
        parts.push(`Đúng ${record.correct_answers}/${record.total_questions} câu`);
      }
      if (record.start_time) {
        parts.push(new Date(record.start_time).toLocaleString("vi-VN"));
      }
      meta.textContent = parts.filter(Boolean).join(" · ");
      card.append(meta);

      const footer = document.createElement("div");
      footer.className = "learner-card-footer";

      if (record.status === "in_progress") {
        const contLink = document.createElement("a");
        contLink.href = record.quiz_url;
        contLink.className = "learner-card-link learner-card-btn-quiz";
        contLink.textContent = "Tiếp tục làm bài →";
        footer.append(contLink);
      } else {
        const resLink = document.createElement("a");
        resLink.href = record.results_url;
        resLink.className = "learner-card-link";
        resLink.textContent = "Xem chi tiết";
        footer.append(resLink);

        const retakeLink = document.createElement("a");
        retakeLink.href = record.quiz_url + "&retake=1";
        retakeLink.className = "learner-card-link learner-card-btn-quiz";
        retakeLink.textContent = "Làm lại";
        footer.append(retakeLink);
      }
      card.append(footer);
      return card;
    }

    const top = document.createElement("div");
    top.className = "learner-card-top";
    appendText(
      top,
      "span",
      (recordKind === "materials" || recordKind === "favorites") ? "Tài liệu PDF" : (record.type === "exam" ? "Đề kiểm tra" : "Đề ôn tập"),
      (recordKind === "materials" || recordKind === "favorites") ? "ds-badge ds-badge-primary" : "ds-badge ds-badge-accent"
    );
    if ((recordKind === "materials" || recordKind === "favorites") && record.difficulty !== null && record.difficulty !== undefined) {
      appendText(top, "span", `Độ khó ${record.difficulty}/10`, "ds-badge ds-badge-outline");
    } else if (recordKind === "assessments" && record.duration_minutes) {
      appendText(top, "span", `${record.duration_minutes} phút`, "ds-badge ds-badge-outline");
    }
    card.append(top);

    appendText(card, "h3", record.title || "Nội dung chưa có tiêu đề", "learner-card-title");

    const metadata = document.createElement("p");
    metadata.className = "learner-card-meta";
    const facts = [];
    if (record.lesson_code) facts.push(record.lesson_code);
    if (record.subject_name) facts.push(record.subject_name);
    if (recordKind === "assessments") {
      if (record.topic) facts.push("Chủ đề: " + record.topic);
      if (record.question_count !== null && record.question_count !== undefined) {
        facts.push(String(record.question_count) + " câu hỏi");
      }
      if (record.pass_score !== null && record.pass_score !== undefined) {
        facts.push("Điểm đạt " + record.pass_score + "%");
      }
    }
    metadata.textContent = facts.filter(Boolean).join(" · ");
    card.append(metadata);

    if (record.description) {
      appendText(card, "p", record.description, "learner-card-description");
    }

    if (recordKind === "assessments" && Array.isArray(record.materials) && record.materials.length) {
      const matRow = document.createElement("div");
      matRow.className = "learner-card-tags";
      appendText(matRow, "span", "📚 Ôn tập:");
      record.materials.forEach((m) => {
        const ml = document.createElement("a");
        ml.href = m.reading_url;
        ml.textContent = m.title;
        matRow.append(ml);
      });
      card.append(matRow);
    }

    if (recordKind === "assessments" && Array.isArray(record.related_topics) && record.related_topics.length) {
      const relRow = document.createElement("div");
      relRow.className = "learner-card-tags";
      appendText(relRow, "span", "Liên quan:");
      record.related_topics.slice(0, 3).forEach((rt) => {
        const chip = document.createElement("a");
        chip.href = rt.filter_url;
        chip.textContent = rt.title;
        relRow.append(chip);
      });
      card.append(relRow);
    }

    const footer = document.createElement("div");
    footer.className = "learner-card-footer";

    if (recordKind === "materials" || recordKind === "favorites") {
      const link = document.createElement("a");
      const readerUrl = new URL(config.readingUrl, window.location.origin);
      readerUrl.searchParams.set("id", String(record.id));
      link.href = readerUrl.pathname + readerUrl.search;
      link.className = "learner-card-link";
      link.textContent = "Mở tài liệu →";
      footer.append(link);
      if (canFavorite) {
        footer.append(createFavoriteButton(record, recordKind));
      }
    } else {
      const link = document.createElement("a");
      const quizUrl = new URL(config.quizUrl, window.location.origin);
      quizUrl.searchParams.set("id", String(record.id));
      link.href = quizUrl.pathname + quizUrl.search;
      link.className = "learner-card-link learner-card-btn-quiz";
      link.textContent = "Làm bài ngay →";
      footer.append(link);
    }
    card.append(footer);
    if ((recordKind === "materials" || recordKind === "favorites") && canFavorite) {
      appendText(card, "p", "", "learner-favorite-error").setAttribute("role", "alert");
    }

    return card;
  }

  function renderPagination(pagination) {
    if (!paginationNav) return;
    paginationNav.replaceChildren();

    const totalPages = Number(pagination.total_pages) || 1;
    if (totalPages <= 1) return;

    const page = Number(pagination.page) || 1;

    function createButton(text, targetPage, disabled = false, isActive = false, ariaLabel = "") {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "learner-page-btn" + (isActive ? " active" : "");
      btn.textContent = text;
      if (ariaLabel) btn.setAttribute("aria-label", ariaLabel);
      if (isActive) btn.setAttribute("aria-current", "page");
      if (disabled) {
        btn.disabled = true;
      } else if (!isActive) {
        btn.addEventListener("click", () => {
          document.querySelector("#courses")?.scrollIntoView({ behavior: "auto", block: "start" });
          loadRecords(targetPage);
        });
      }
      return btn;
    }

    paginationNav.append(createButton("« Trước", page - 1, page <= 1, false, "Trang trước"));

    const maxVisible = 5;
    let startPage = Math.max(1, page - 2);
    let endPage = Math.min(totalPages, startPage + maxVisible - 1);
    if (endPage - startPage < maxVisible - 1) {
      startPage = Math.max(1, endPage - maxVisible + 1);
    }

    if (startPage > 1) {
      paginationNav.append(createButton("1", 1, false, page === 1, "Trang 1"));
      if (startPage > 2) {
        const dots = document.createElement("span");
        dots.className = "learner-page-dots";
        dots.textContent = "…";
        paginationNav.append(dots);
      }
    }

    for (let i = startPage; i <= endPage; i++) {
      paginationNav.append(createButton(String(i), i, false, page === i, "Trang " + i));
    }

    if (endPage < totalPages) {
      if (endPage < totalPages - 1) {
        const dots = document.createElement("span");
        dots.className = "learner-page-dots";
        dots.textContent = "…";
        paginationNav.append(dots);
      }
      paginationNav.append(createButton(String(totalPages), totalPages, false, page === totalPages, "Trang " + totalPages));
    }

    paginationNav.append(createButton("Sau »", page + 1, page >= totalPages, false, "Trang sau"));
  }

  async function loadOverviewAndChart() {
    const kpiStrip = document.querySelector("#account-kpi-strip");
    const skEl = document.querySelector("#acc-chart-skeleton");
    const canvas = document.querySelector("#account-progress-chart");
    const emptyEl = document.querySelector("#acc-chart-empty");

    try {
      const [sumRes, attRes] = await Promise.all([
        config.summaryUrl ? getJson(config.summaryUrl) : Promise.resolve(null),
        config.attemptsUrl ? getJson(`${config.attemptsUrl}?status=completed&limit=8`) : Promise.resolve(null),
      ]);

      if (sumRes?.data) {
        const d = sumRes.data;
        const setTxt = (sel, val) => {
          const el = document.querySelector(sel);
          if (el) el.textContent = val;
        };
        setTxt("#acc-kpi-completed", String(d.completed_attempts ?? 0));
        setTxt("#acc-kpi-avg", `${d.average_score ?? 0}%`);
        setTxt("#acc-kpi-pass", `${d.pass_rate ?? 0}%`);
        setTxt("#acc-kpi-best", `${d.best_score ?? 0}%`);
      }
      kpiStrip?.setAttribute("aria-busy", "false");

      const completedRows = (attRes?.data || []).filter((r) => r.status === "completed" && r.score !== null).reverse();
      if (skEl) skEl.style.display = "none";

      if (!completedRows.length || !canvas || !window.Chart) {
        if (emptyEl) emptyEl.style.display = "flex";
        return;
      }

      if (window.viseChartTheme) window.viseChartTheme.apply();
      const theme = window.viseChartTheme;
      const navy = theme ? theme.css("--ds-chart-1", "#1a3667") : "#1a3667";
      const rose = theme ? theme.css("--ds-chart-2", "#ed2d7e") : "#ed2d7e";

      canvas.style.display = "block";
      if (miniChartInstance) miniChartInstance.destroy();
      miniChartInstance = new window.Chart(canvas, {
        type: "bar",
        data: {
          labels: completedRows.map((_, i) => `Lần ${i + 1}`),
          datasets: [
            {
              label: "Điểm số (%)",
              data: completedRows.map((r) => r.score),
              backgroundColor: completedRows.map((r) => (r.is_passed ? navy : rose)),
              maxBarThickness: 26,
              borderRadius: 5,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          animation: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                title: (items) => {
                  const row = completedRows[items[0]?.dataIndex];
                  return row ? row.assessment_title : "";
                },
                label: (item) => {
                  const row = completedRows[item.dataIndex];
                  if (!row) return `${item.formattedValue}%`;
                  return `Điểm: ${row.score}% (${row.is_passed ? "Đạt" : "Chưa đạt"} · ${row.correct_answers}/${row.total_questions} câu)`;
                },
              },
            },
          },
          scales: {
            y: {
              min: 0,
              max: 100,
              ticks: { stepSize: 50, callback: (v) => `${v}%` },
            },
            x: {
              grid: { display: false },
            },
          },
        },
      });
    } catch {
      kpiStrip?.setAttribute("aria-busy", "false");
      if (skEl) skEl.style.display = "none";
      if (emptyEl) emptyEl.style.display = "flex";
    }
  }

  document.querySelector("#acc-start-first-quiz")?.addEventListener("click", () => {
    document.querySelector("#assessments-tab")?.click();
    document.querySelector("#courses")?.scrollIntoView({ behavior: "auto", block: "start" });
  });

  async function loadLessons() {
    try {
      const [subjects, lessons] = await Promise.all([
        config.subjectsUrl ? getAllPages(config.subjectsUrl) : Promise.resolve([]),
        config.lessonsUrl ? getAllPages(config.lessonsUrl) : Promise.resolve([]),
      ]);
      const optgroups = {};

      subjects.forEach((subj) => {
        const groupName = `${subj.code} - ${subj.name}`;
        const optgroup = document.createElement("optgroup");
        optgroup.label = groupName;
        const allSubjOpt = document.createElement("option");
        allSubjOpt.value = `subject:${subj.id}`;
        allSubjOpt.textContent = `Tất cả môn ${subj.name}`;
        optgroup.append(allSubjOpt);
        subjectFilter.append(optgroup);
        optgroups[subj.id] = optgroup;
      });

      lessons.forEach((item) => {
        if (item.code && item.title) {
          let optgroup = optgroups[item.subject_id];
          if (!optgroup) {
            const groupName = item.subject_name || "Môn học";
            optgroup = document.createElement("optgroup");
            optgroup.label = groupName;
            subjectFilter.append(optgroup);
            optgroups[item.subject_id || groupName] = optgroup;
          }
          const option = document.createElement("option");
          option.value = String(item.id);
          option.textContent = `${item.code} - ${item.title}`;
          optgroup.append(option);
        }
      });
      if (subjectMessage) subjectMessage.textContent = "";
      const params = new URLSearchParams(window.location.search);
      const qLid = params.get("lesson_id");
      const qSid = params.get("subject_id");
      if (qLid && [...subjectFilter.options].some((o) => o.value === String(qLid))) {
        subjectFilter.value = String(qLid);
      } else if (qSid && [...subjectFilter.options].some((o) => o.value === `subject:${qSid}`)) {
        subjectFilter.value = `subject:${qSid}`;
      }
    } catch (error) {
      subjectFilter.disabled = true;
      if (subjectMessage) subjectMessage.textContent = "Không tải được danh sách môn và bài học. " + error.message;
    }
  }

  async function loadRecords(targetPage = 1) {
    currentPage = targetPage;
    const requestId = ++recordsRequestId;
    const requestedKind = kind;
    const requestedFilter = subjectFilter.value;
    const requestedSearch = searchQuery;
    message.textContent = "";
    renderSkeletons(4);
    if (paginationNav) paginationNav.replaceChildren();

    const endpoint =
      requestedKind === "materials"
        ? config.materialsUrl
      : requestedKind === "favorites"
        ? config.favoritesUrl
        : requestedKind === "assessments"
        ? config.assessmentsUrl
        : config.attemptsUrl;
    const filters = {};
    if (requestedFilter) {
      if (requestedFilter.startsWith("subject:")) {
        filters.subject_id = requestedFilter.slice("subject:".length);
      } else if (requestedKind !== "history") {
        filters.lesson_id = requestedFilter;
      }
    }
    if (requestedKind !== "history" && requestedSearch) {
      filters.search = requestedSearch;
    }

    try {
      const { records, pagination } = await fetchPage(endpoint, filters, currentPage, PAGE_SIZE);
      if (requestId !== recordsRequestId) return;
      const lastPage = Math.max(1, Number(pagination.total_pages) || 1);
      if (requestedKind === "favorites" && !records.length && currentPage > lastPage) {
        await loadRecords(lastPage);
        return;
      }
      cards.setAttribute("aria-busy", "false");
      cards.replaceChildren();

      if (!records.length) {
        if (requestedKind === "history") {
          renderEmptyState(
            "Chưa có lịch sử làm bài",
            "Hãy chọn một đề ôn tập hoặc bài kiểm tra để bắt đầu đánh giá năng lực của bạn.",
            "Làm đề ôn tập ngay",
            () => document.querySelector("#assessments-tab")?.click()
          );
        } else if (requestedSearch) {
          renderEmptyState(
            `Không tìm thấy kết quả cho "${requestedSearch}"`,
            "Hãy thử từ khóa ngắn gọn hơn hoặc xóa bộ lọc chủ đề để tìm trên toàn bộ kho học tập.",
            "Xóa tìm kiếm",
            () => {
              if (searchInput) searchInput.value = "";
              searchQuery = "";
              loadRecords(1);
            }
          );
        } else {
          renderEmptyState(
            requestedKind === "favorites" ? "Chưa có tài liệu yêu thích" : requestedKind === "materials" ? "Chưa có tài liệu trong chủ đề này" : "Chưa có đề ôn tập trong chủ đề này",
            "Vui lòng chọn môn học hoặc chủ đề khác trong bộ lọc phía trên.",
            requestedFilter ? "Xem tất cả chủ đề" : "",
            requestedFilter
              ? () => {
                  subjectFilter.value = "";
                  loadRecords(1);
                }
              : null
          );
        }
        return;
      }
      records.forEach((record) => cards.append(createCard(record, requestedKind)));
      message.textContent = "";
      renderPagination(pagination);
    } catch (error) {
      if (requestId !== recordsRequestId) return;
      cards.setAttribute("aria-busy", "false");
      cards.replaceChildren();
      message.textContent = error.message || "Không thể tải nội dung lúc này.";
    }
  }

  if (searchInput) {
    searchInput.addEventListener("input", () => {
      clearTimeout(searchDebounceTimer);
      searchDebounceTimer = setTimeout(() => {
        searchQuery = searchInput.value.trim();
        loadRecords(1);
      }, 350);
    });

    searchInput.addEventListener("search", () => {
      searchQuery = searchInput.value.trim();
      loadRecords(1);
    });

    searchInput.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        clearTimeout(searchDebounceTimer);
        searchQuery = searchInput.value.trim();
        loadRecords(1);
      }
    });
  }

  subjectFilter.addEventListener("change", () => loadRecords(1));

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const rawKind = tab.dataset.kind;
      kind = rawKind === "assessments" ? "assessments" : rawKind === "history" ? "history" : (rawKind === "favorites" && canFavorite) ? "favorites" : "materials";
      tabs.forEach((item) => {
        const active = item === tab;
        item.classList.toggle("active", active);
        item.setAttribute("aria-selected", String(active));
      });
      loadRecords(1);
    });
  });

  if (logoutButton) {
    logoutButton.addEventListener("click", async () => {
      logoutButton.disabled = true;
      message.textContent = "Đang đăng xuất…";
      try {
        const response = await fetch(config.logoutUrl, {
          method: "POST",
          headers: {
            Accept: "application/json",
            "X-CSRF-Token": document.querySelector('meta[name="csrf-token"]')?.content || "",
          },
        });
        const body = await response.json();
        if (!response.ok || !body?.success) {
          throw new Error(body?.message || "Không thể đăng xuất lúc này.");
        }
        window.location.assign(config.loginUrl);
      } catch (error) {
        message.textContent = error.message || "Không thể kết nối với máy chủ.";
        logoutButton.disabled = false;
      }
    });
  }

  loadOverviewAndChart();
  loadLessons().then(() => loadRecords(1));
})();
