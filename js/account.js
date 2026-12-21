(() => {
  const config = window.accountDashboardConfig;
  const subjectFilter = document.querySelector("#subject-filter");
  const subjectMessage = document.querySelector("#subject-message");
  const searchInput = document.querySelector("#content-search");
  const paginationNav = document.querySelector("#account-pagination");
  const cards = document.querySelector("#account-cards");
  const message = document.querySelector("#account-message");
  const tabs = Array.from(document.querySelectorAll(".learner-tab"));
  const logoutButton = document.querySelector("#logout-button");
  if (!config || !subjectFilter || !cards || !message) return;

  const PAGE_SIZE = 8;
  let kind = "materials";
  let recordsRequestId = 0;
  let currentPage = 1;
  let searchQuery = "";
  let searchDebounceTimer = null;
  const canFavorite = config.canFavorite === true && Boolean(config.favoritesUrl);
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";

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
        // Un-favoriting here: reload from the server (falls back to the last page if this one is now empty).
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
      appendText(card, "h2", record.assessment_title || "Bài kiểm tra", "learner-card-title");
      const meta = document.createElement("p");
      meta.className = "learner-card-meta";
      const parts = [];
      if (record.subject_name) parts.push(record.subject_name);
      if (record.status === "completed") {
        parts.push(`Điểm: ${record.score}% (${record.is_passed ? "Đạt" : "Chưa đạt"})`);
        parts.push(`Đúng ${record.correct_answers}/${record.total_questions} câu`);
      } else if (record.status === "in_progress") {
        parts.push("Đang làm dở");
      } else {
        parts.push("Đã bỏ qua");
      }
      if (record.start_time) {
        parts.push(new Date(record.start_time).toLocaleString("vi-VN"));
      }
      meta.textContent = parts.filter(Boolean).join(" · ");
      card.append(meta);

      const actionWrap = document.createElement("div");
      actionWrap.style.display = "flex";
      actionWrap.style.gap = "8px";
      actionWrap.style.flexWrap = "wrap";
      actionWrap.style.marginTop = "auto";

      if (record.status === "in_progress") {
        const contLink = document.createElement("a");
        contLink.href = record.quiz_url;
        contLink.className = "learner-card-link learner-card-btn-quiz";
        contLink.textContent = "Tiếp tục làm bài";
        actionWrap.append(contLink);
      } else {
        const resLink = document.createElement("a");
        resLink.href = record.results_url;
        resLink.className = "learner-card-link";
        resLink.textContent = "Xem chi tiết";
        actionWrap.append(resLink);

        const retakeLink = document.createElement("a");
        retakeLink.href = record.quiz_url + "&retake=1";
        retakeLink.className = "learner-card-link learner-card-btn-quiz";
        retakeLink.textContent = "Làm lại";
        actionWrap.append(retakeLink);
      }
      card.append(actionWrap);
      return card;
    }

    const isMaterial = recordKind === "materials" || recordKind === "favorites";
    appendText(card, "h2", record.title || "Nội dung chưa có tiêu đề", "learner-card-title");

    const metadata = document.createElement("p");
    metadata.className = "learner-card-meta";
    const facts = [];
    if (record.lesson_code) facts.push(record.lesson_code);
    if (record.subject_name) facts.push(record.subject_name);
    if (isMaterial) {
      if (record.difficulty !== null && record.difficulty !== undefined) {
        facts.push("Độ khó " + record.difficulty + "/10");
      }
    } else {
      if (record.type) facts.push(record.type);
      if (record.topic) facts.push("Chủ đề: " + record.topic);
      if (record.question_count !== null && record.question_count !== undefined) {
        facts.push(String(record.question_count) + " câu hỏi");
      }
      if (record.duration_minutes !== null && record.duration_minutes !== undefined) {
        facts.push(String(record.duration_minutes) + " phút");
      }
      if (record.pass_score !== null && record.pass_score !== undefined) {
        facts.push("Điểm đạt " + record.pass_score);
      }
      if (record.author_name) {
        facts.push("Tác giả: " + record.author_name);
      }
    }
    metadata.textContent = facts.filter(Boolean).join(" · ");
    card.append(metadata);

    if (record.description) {
      appendText(card, "p", record.description, "learner-card-description");
    }

    if (recordKind === "assessments" && Array.isArray(record.materials) && record.materials.length) {
      const matRow = document.createElement("div");
      matRow.style.cssText = "font-size:13px;color:#4d4ca2;margin-bottom:8px;display:flex;flex-wrap:wrap;gap:6px;";
      const lbl = document.createElement("span");
      lbl.textContent = "📚 Tài liệu kèm:";
      lbl.style.fontWeight = "600";
      matRow.append(lbl);
      record.materials.forEach((m) => {
        const ml = document.createElement("a");
        ml.href = m.reading_url;
        ml.textContent = m.title;
        ml.style.cssText = "color:#4d4ca2;text-decoration:underline;";
        matRow.append(ml);
      });
      card.append(matRow);
    }

    if (recordKind === "assessments" && Array.isArray(record.related_topics) && record.related_topics.length) {
      const relRow = document.createElement("div");
      relRow.style.cssText = "font-size:12.5px;color:#55536f;margin-bottom:10px;display:flex;flex-wrap:wrap;gap:5px;align-items:center;";
      const lbl = document.createElement("span");
      lbl.textContent = "Liên quan:";
      relRow.append(lbl);
      record.related_topics.slice(0, 3).forEach((rt) => {
        const chip = document.createElement("a");
        chip.href = rt.filter_url;
        chip.textContent = rt.title;
        chip.style.cssText = "padding:2px 8px;border-radius:999px;background:#eef2f6;color:#26264a;text-decoration:none;";
        relRow.append(chip);
      });
      card.append(relRow);
    }

    if (isMaterial) {
      const link = document.createElement("a");
      const readerUrl = new URL(config.readingUrl, window.location.origin);
      readerUrl.searchParams.set("id", String(record.id));
      link.href = readerUrl.pathname + readerUrl.search;
      link.className = "learner-card-link";
      link.textContent = "Mở tài liệu";
      if (canFavorite) {
        const actions = document.createElement("div");
        actions.className = "learner-card-actions";
        actions.append(link, createFavoriteButton(record, recordKind));
        card.append(actions);
        appendText(card, "p", "", "learner-favorite-error").setAttribute("role", "alert");
      } else {
        card.append(link);
      }
    } else {
      const link = document.createElement("a");
      const quizUrl = new URL(config.quizUrl, window.location.origin);
      quizUrl.searchParams.set("id", String(record.id));
      link.href = quizUrl.pathname + quizUrl.search;
      link.className = "learner-card-link learner-card-btn-quiz";
      link.textContent = "Làm bài";
      card.append(link);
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
          document.querySelector("#courses")?.scrollIntoView({ behavior: "smooth", block: "start" });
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
    message.textContent = "Đang tải nội dung học tập…";
    cards.replaceChildren();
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
      if (requestedKind === "favorites" && currentPage > lastPage) {
        // The page emptied after un-favoriting: go back to the last page that still has data.
        loadRecords(lastPage);
        return;
      }
      if (!records.length) {
        if (requestedKind === "history") {
          message.textContent = "";
          const emptyCard = document.createElement("article");
          emptyCard.className = "learner-card";
          emptyCard.style.gridColumn = "1 / -1";
          appendText(emptyCard, "h2", "Chưa có lịch sử làm bài", "learner-card-title");
          appendText(
            emptyCard,
            "p",
            "Hãy chọn một đề ôn tập hoặc bài kiểm tra để bắt đầu đánh giá năng lực của bạn.",
            "learner-card-description"
          );
          const cta = document.createElement("button");
          cta.type = "button";
          cta.className = "learner-card-link learner-card-btn-quiz";
          cta.textContent = "Làm đề ôn tập ngay";
          cta.addEventListener("click", () => {
            document.querySelector("#assessments-tab")?.click();
          });
          emptyCard.append(cta);
          cards.append(emptyCard);
        } else if (requestedSearch) {
          message.textContent = `Không tìm thấy nội dung phù hợp với "${requestedSearch}".`;
        } else if (requestedKind === "favorites") {
          message.textContent = requestedFilter
            ? "Chủ đề này chưa có tài liệu yêu thích."
            : "Bạn chưa có tài liệu yêu thích nào. Hãy nhấn \"♡ Yêu thích\" ở tab Tài liệu để lưu lại.";
        } else {
          message.textContent = requestedKind === "materials"
            ? "Chủ đề này chưa có tài liệu phù hợp."
            : "Chủ đề này chưa có đề ôn tập phù hợp.";
        }
        return;
      }
      records.forEach((record) => cards.append(createCard(record, requestedKind)));
      message.textContent = "";
      renderPagination(pagination);
    } catch (error) {
      if (requestId !== recordsRequestId) return;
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
      kind = rawKind === "assessments" ? "assessments"
        : rawKind === "history" ? "history"
        : rawKind === "favorites" && canFavorite ? "favorites"
        : "materials";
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

  loadLessons().then(() => loadRecords(1));
})();
