(() => {
  const cfg = window.practiceConfig || {};
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";

  const setupCard = document.querySelector("#practice-setup-card");
  const sessionCard = document.querySelector("#practice-session-card");
  const subjectSel = document.querySelector("#prac-subject");
  const lessonSel = document.querySelector("#prac-lesson");
  const topicSel = document.querySelector("#prac-topic");
  const countSel = document.querySelector("#prac-count");
  const levelBadge = document.querySelector("#setup-level-badge");
  const availEl = document.querySelector("#setup-available-count");
  const setupMsg = document.querySelector("#setup-message");
  const startBtn = document.querySelector("#btn-start-practice");

  const qCounterEl = document.querySelector("#sess-q-counter");
  const sessLevelEl = document.querySelector("#sess-level-badge");
  const sessDiffEl = document.querySelector("#sess-diff-badge");
  const sessTopicEl = document.querySelector("#sess-topic-badge");
  const fallbackEl = document.querySelector("#sess-fallback-notice");
  const qTextEl = document.querySelector("#sess-question-text");
  const optsGridEl = document.querySelector("#sess-options-grid");
  const feedbackEl = document.querySelector("#sess-feedback");
  const fbTitleEl = document.querySelector("#sess-feedback-title");
  const fbLevelEl = document.querySelector("#sess-feedback-level");
  const fbExpEl = document.querySelector("#sess-feedback-exp");
  const liveScoreEl = document.querySelector("#sess-score-live");
  const checkBtn = document.querySelector("#btn-check-answer");
  const nextBtn = document.querySelector("#btn-next-question");
  const viewResultsBtn = document.querySelector("#btn-view-results");
  const finishEarlyBtn = document.querySelector("#btn-finish-early");

  let activeAttemptId = null;
  let activeQuestion = null;
  let selectedOptionId = null;
  let targetCount = 10;
  let pendingNextQuestion = null;
  let pendingQuestionNumber = 1;
  let pendingFallback = false;
  let pendingNewLevel = 5.0;
  let pendingLevelTier = "Trung bình";

  function typeset(el) {
    if (window.MathJax && typeof window.MathJax.typesetPromise === "function" && el) {
      window.MathJax.typesetPromise([el]).catch(() => {});
    }
  }

  async function apiJson(url, options = {}) {
    const res = await fetch(url, {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        "X-CSRF-Token": csrfToken,
        ...options.headers,
      },
    });
    const body = await res.json();
    if (!res.ok || !body?.success) throw new Error(body?.message || "Yêu cầu thất bại.");
    return body;
  }

  async function loadSubjects() {
    try {
      const res = await apiJson("/api/subjects?limit=100");
      const list = res.data || [];
      subjectSel.replaceChildren();
      list.forEach((s) => subjectSel.append(new Option(`${s.code} — ${s.name}`, String(s.id))));
      if (cfg.initialSubjectId && list.some((s) => String(s.id) === String(cfg.initialSubjectId))) {
        subjectSel.value = String(cfg.initialSubjectId);
      }
      await refreshProfile(true);
    } catch (err) {
      setupMsg.textContent = err.message;
      startBtn.disabled = true;
    }
  }

  async function refreshProfile(applyInitial = false) {
    const sid = subjectSel.value;
    if (!sid) return;
    setupMsg.textContent = "";
    const params = new URLSearchParams({ subject_id: sid });
    if (!applyInitial) {
      if (lessonSel.value) params.set("lesson_id", lessonSel.value);
      if (topicSel.value) params.set("topic", topicSel.value);
    } else {
      if (cfg.initialLessonId) params.set("lesson_id", cfg.initialLessonId);
      if (cfg.initialTopic) params.set("topic", cfg.initialTopic);
    }

    try {
      const res = await apiJson(`/api/practice/profile?${params}`);
      const d = res.data;
      levelBadge.textContent = `${d.level} / 10 · ${d.tier} (${d.answered_count} câu lịch sử)`;
      availEl.textContent = `${d.available_questions} câu`;
      startBtn.disabled = d.available_questions <= 0;
      if (d.available_questions <= 0) {
        setupMsg.textContent = "Bộ lọc hiện tại chưa có câu hỏi khả dụng. Hãy chọn tất cả chủ đề hoặc môn khác.";
      }

      if (applyInitial || lessonSel.dataset.loadedFor !== sid) {
        lessonSel.dataset.loadedFor = sid;
        lessonSel.replaceChildren(new Option("Tất cả bài học", ""));
        (d.lessons || []).forEach((l) => lessonSel.append(new Option(`${l.code} - ${l.title}`, String(l.id))));
        if (applyInitial && cfg.initialLessonId) lessonSel.value = String(cfg.initialLessonId);

        topicSel.replaceChildren(new Option("Tất cả chủ đề", ""));
        (d.topics || []).forEach((t) => topicSel.append(new Option(`${t.topic} (${t.count} câu)`, t.topic)));
        if (applyInitial && cfg.initialTopic) topicSel.value = cfg.initialTopic;
      }
    } catch (err) {
      setupMsg.textContent = err.message;
    }
  }

  function renderQuestion(q, qNumber, totalTarget, level, tier, fallbackUsed) {
    activeQuestion = q;
    selectedOptionId = null;
    pendingNextQuestion = null;

    qCounterEl.textContent = `Câu ${qNumber} / ${totalTarget}`;
    sessLevelEl.textContent = `Trình độ: ${level}/10 · ${tier}`;
    sessLevelEl.className = "badge";
    sessDiffEl.textContent = `Độ khó câu: ${q.difficulty}/10`;
    if (q.topic) {
      sessTopicEl.textContent = q.topic;
      sessTopicEl.classList.remove("hidden");
    } else {
      sessTopicEl.classList.add("hidden");
    }
    fallbackEl.classList.toggle("hidden", !fallbackUsed);

    qTextEl.textContent = q.content;
    optsGridEl.replaceChildren();
    const letters = ["A", "B", "C", "D"];
    (q.options || []).forEach((opt, idx) => {
      const label = document.createElement("label");
      label.className = "opt-card";
      label.dataset.optId = String(opt.id);
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = "practice_opt";
      radio.value = String(opt.id);
      const letter = document.createElement("span");
      letter.className = "opt-letter";
      letter.textContent = letters[idx] || String(idx + 1);
      const content = document.createElement("span");
      content.textContent = opt.content;

      radio.addEventListener("change", () => {
        if (!checkBtn || checkBtn.classList.contains("hidden")) return;
        selectedOptionId = opt.id;
        checkBtn.disabled = false;
        optsGridEl.querySelectorAll(".opt-card").forEach((c) => {
          c.classList.toggle("selected", Number(c.dataset.optId) === opt.id);
        });
      });

      label.append(radio, letter, content);
      optsGridEl.append(label);
    });

    feedbackEl.classList.add("hidden");
    feedbackEl.querySelectorAll(".qr-trigger").forEach((b) => b.remove());
    checkBtn.classList.remove("hidden");
    checkBtn.disabled = true;
    nextBtn.classList.add("hidden");
    viewResultsBtn.classList.add("hidden");
    typeset(sessionCard);
  }

  startBtn?.addEventListener("click", async () => {
    startBtn.disabled = true;
    setupMsg.textContent = "";
    try {
      targetCount = Number(countSel.value) || 10;
      const res = await apiJson("/api/practice/start", {
        method: "POST",
        body: JSON.stringify({
          subject_id: Number(subjectSel.value),
          lesson_id: lessonSel.value ? Number(lessonSel.value) : null,
          topic: topicSel.value || null,
          target_count: targetCount,
        }),
      });
      const d = res.data;
      activeAttemptId = d.attempt_id;
      liveScoreEl.textContent = "Đúng: 0 câu";
      setupCard.classList.add("hidden");
      sessionCard.classList.remove("hidden");
      renderQuestion(d.question, d.question_number, d.target_count, d.current_level, d.level_tier, d.fallback_used);
    } catch (err) {
      setupMsg.textContent = err.message;
      startBtn.disabled = false;
    }
  });

  checkBtn?.addEventListener("click", async () => {
    if (!activeAttemptId || !activeQuestion || selectedOptionId === null) return;
    checkBtn.disabled = true;
    try {
      const res = await apiJson(`/api/practice/${activeAttemptId}/answer`, {
        method: "POST",
        body: JSON.stringify({
          question_id: activeQuestion.id,
          selected_option_id: selectedOptionId,
        }),
      });
      const d = res.data;
      optsGridEl.querySelectorAll(".opt-card").forEach((c) => {
        const oid = Number(c.dataset.optId);
        if (oid === d.correct_option_id) c.classList.add("correct");
        else if (oid === selectedOptionId && !d.is_correct) c.classList.add("wrong");
      });

      feedbackEl.className = "feedback-box " + (d.is_correct ? "correct" : "wrong");
      fbTitleEl.textContent = d.is_correct ? "✓ Chính xác!" : "✗ Chưa chính xác";
      const deltaSign = d.level_delta >= 0 ? `+${d.level_delta}` : String(d.level_delta);
      fbLevelEl.textContent = `Trình độ cập nhật: ${d.previous_level} → ${d.new_level}/10 (${deltaSign} · ${d.level_tier})`;
      fbExpEl.textContent = d.explanation ? `💡 Giải thích: ${d.explanation}` : "";
      if (window.QuestionReport) {
        const reportBtn = document.createElement("button");
        reportBtn.type = "button";
        reportBtn.className = "qr-trigger";
        reportBtn.style.marginTop = "8px";
        reportBtn.textContent = "⚑ Báo lỗi câu này";
        reportBtn.dataset.reportQuestion = String(d.question_id);
        reportBtn.dataset.reportAttempt = String(activeAttemptId);
        fbExpEl.after(reportBtn);
      }
      liveScoreEl.textContent = `Đúng: ${d.correct_answers} / ${d.answered_count} câu`;

      sessLevelEl.textContent = `Trình độ: ${d.new_level}/10 (${deltaSign})`;
      sessLevelEl.className = "badge " + (d.is_correct ? "badge-delta-up" : "badge-delta-down");

      checkBtn.classList.add("hidden");
      if (d.session_completed) {
        if (d.completion_reason === "pool_exhausted") {
          fbTitleEl.textContent += " · Đã hoàn thành tất cả câu hỏi phù hợp trong ngân hàng câu hỏi!";
        }
        viewResultsBtn.href = d.results_url;
        viewResultsBtn.classList.remove("hidden");
      } else {
        pendingNextQuestion = d.next_question;
        pendingQuestionNumber = d.question_number;
        pendingFallback = d.fallback_used;
        pendingNewLevel = d.new_level;
        pendingLevelTier = d.level_tier;
        nextBtn.classList.remove("hidden");
      }
      typeset(feedbackEl);
    } catch (err) {
      setupMsg.textContent = err.message;
      checkBtn.disabled = false;
    }
  });

  nextBtn?.addEventListener("click", () => {
    if (!pendingNextQuestion) return;
    renderQuestion(
      pendingNextQuestion,
      pendingQuestionNumber,
      targetCount,
      pendingNewLevel,
      pendingLevelTier,
      pendingFallback
    );
  });

  finishEarlyBtn?.addEventListener("click", async () => {
    if (!activeAttemptId) return;
    finishEarlyBtn.disabled = true;
    try {
      const res = await apiJson(`/api/practice/${activeAttemptId}/finish`, { method: "POST" });
      window.location.assign(res.data.results_url || res.data.redirect_url);
    } catch (err) {
      finishEarlyBtn.disabled = false;
    }
  });

  subjectSel?.addEventListener("change", () => {
    lessonSel.value = "";
    topicSel.value = "";
    refreshProfile(false);
  });
  lessonSel?.addEventListener("change", () => refreshProfile(false));
  topicSel?.addEventListener("change", () => refreshProfile(false));

  loadSubjects();
})();
