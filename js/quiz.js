(() => {
  const config = window.quizConfig;
  const form = document.querySelector("#quiz-form");
  if (!config || !form || !config.totalQuestions) return;

  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";
  const cards = Array.from(document.querySelectorAll(".question-card[data-index]"));
  const navPills = Array.from(document.querySelectorAll("#question-nav-grid .nav-pill"));
  const timerDisplay = document.querySelector("#time-left");
  const timerBadge = document.querySelector("#quiz-timer");
  const timeTrack = document.querySelector("#time-track");
  const timeTrackFill = document.querySelector("#time-track-fill");
  const timeWarningBanner = document.querySelector("#time-warning-banner");
  const autosaveStatus = document.querySelector("#autosave-status");
  const progressText = document.querySelector("#answered-progress-text");
  const progressBar = document.querySelector("#answered-progress-bar");
  const modeButtons = Array.from(document.querySelectorAll("[data-view-mode]"));
  const submitModal = document.querySelector("#submit-modal");
  const timeoutOverlay = document.querySelector("#timeout-overlay");

  // Mobile sticky bar elements
  const mbPrev = document.querySelector("#mb-prev");
  const mbNext = document.querySelector("#mb-next");
  const mbPalette = document.querySelector("#mb-palette");
  const mbSubmit = document.querySelector("#mb-submit");
  const mbCurrent = document.querySelector("#mb-current");
  const mbAnswered = document.querySelector("#mb-answered");
  const sidebarEl = document.querySelector("#quiz-sidebar");

  let currentIndex = 0;
  let viewMode = "single"; // 'single' | 'all'
  let remainingSeconds = Math.max(0, Number(config.remainingSeconds) || 0);
  const totalDurationSeconds = Math.max(
    remainingSeconds,
    Number(config.durationSeconds) || remainingSeconds || 1
  );
  let isSubmitting = false;
  let timerInterval = null;
  const flaggedSet = new Set();
  const localAnswers = { ...(config.savedAnswers || {}) };
  const localBackupKey = config.attemptId ? `vise_attempt_${config.attemptId}` : null;
  const localFlagsKey = config.attemptId ? `vise_flags_${config.attemptId}` : null;

  function setAutosaveState(state, text) {
    if (!autosaveStatus) return;
    autosaveStatus.className = `autosave-pill ${state}`;
    autosaveStatus.textContent = text;
  }

  function backupToLocalStorage() {
    if (!localBackupKey) return;
    try {
      window.localStorage.setItem(localBackupKey, JSON.stringify(localAnswers));
    } catch {}
  }

  function backupFlagsToLocalStorage() {
    if (!localFlagsKey) return;
    try {
      window.localStorage.setItem(localFlagsKey, JSON.stringify(Array.from(flaggedSet)));
    } catch {}
  }

  function getSelectedOptionForQuestion(qid) {
    const checked = form.querySelector(`input[name="question_${qid}"]:checked`);
    return checked ? Number(checked.value) : null;
  }

  function collectAllAnswers() {
    const result = {};
    cards.forEach((card) => {
      const qid = Number(card.dataset.questionId);
      const val = getSelectedOptionForQuestion(qid);
      if (val !== null) result[qid] = val;
    });
    return result;
  }

  function syncCardSelectionStyles(qid) {
    document.querySelectorAll(`.option-label[data-question-id="${qid}"]`).forEach((lbl) => {
      const radio = lbl.querySelector('input[type="radio"]');
      const isChecked = Boolean(radio && radio.checked);
      lbl.classList.toggle("selected", isChecked);
    });
  }

  function syncFlagButtonUI(idx) {
    const btn = document.querySelector(`.flag-btn[data-flag-index="${idx}"]`);
    if (!btn) return;
    const isFlagged = flaggedSet.has(idx);
    btn.classList.toggle("flagged", isFlagged);
    btn.setAttribute("aria-pressed", String(isFlagged));
    const labelSpan = btn.querySelector(".flag-label");
    if (labelSpan) {
      labelSpan.textContent = isFlagged ? "Đã đánh dấu" : "Đánh dấu";
    } else {
      btn.textContent = isFlagged ? "🚩 Đã đánh dấu" : "🚩 Đánh dấu";
    }
  }

  function toggleFlag(idx) {
    if (idx < 0 || idx >= cards.length) return;
    if (flaggedSet.has(idx)) {
      flaggedSet.delete(idx);
    } else {
      flaggedSet.add(idx);
    }
    syncFlagButtonUI(idx);
    backupFlagsToLocalStorage();
    updateProgressAndNavigator();
  }

  function updateProgressAndNavigator() {
    let answeredCount = 0;
    cards.forEach((card, idx) => {
      const qid = Number(card.dataset.questionId);
      const isAnswered = getSelectedOptionForQuestion(qid) !== null;
      const isCurrent = idx === currentIndex;
      const isFlagged = flaggedSet.has(idx);
      if (isAnswered) answeredCount += 1;

      card.classList.toggle("is-current-all", viewMode === "all" && isCurrent);

      const pill = navPills[idx];
      if (pill) {
        pill.classList.toggle("answered", isAnswered);
        pill.classList.toggle("current", isCurrent);
        pill.classList.toggle("flagged", isFlagged);
        const stateParts = [`Câu ${idx + 1}`];
        stateParts.push(isAnswered ? "đã trả lời" : "chưa trả lời");
        if (isFlagged) stateParts.push("đã đánh dấu");
        if (isCurrent) stateParts.push("đang xem");
        pill.setAttribute("aria-label", stateParts.join(", "));
        if (isCurrent) {
          pill.setAttribute("aria-current", "step");
        } else {
          pill.removeAttribute("aria-current");
        }
      }
    });

    if (progressText) {
      progressText.textContent = `${answeredCount} / ${config.totalQuestions}`;
    }
    if (progressBar) {
      const pct = config.totalQuestions > 0 ? Math.round((answeredCount / config.totalQuestions) * 100) : 0;
      progressBar.style.width = `${pct}%`;
    }
    if (mbCurrent) {
      mbCurrent.textContent = `Câu ${currentIndex + 1} / ${config.totalQuestions}`;
    }
    if (mbAnswered) {
      mbAnswered.textContent = `${answeredCount}/${config.totalQuestions} đã làm`;
    }
    if (mbPrev) {
      mbPrev.disabled = currentIndex <= 0;
    }
    if (mbNext) {
      mbNext.disabled = currentIndex >= cards.length - 1;
    }
  }

  function showQuestion(index) {
    if (index < 0 || index >= cards.length) return;
    if (document.activeElement && document.activeElement.closest?.(".question-card")) {
      document.activeElement.blur();
    }
    currentIndex = index;

    if (viewMode === "single") {
      cards.forEach((card, idx) => {
        card.classList.toggle("hidden", idx !== currentIndex);
      });
      window.scrollTo({ top: 0, behavior: "auto" });
    } else {
      cards.forEach((card) => card.classList.remove("hidden"));
      cards[currentIndex]?.scrollIntoView({ behavior: "auto", block: "center" });
    }
    updateProgressAndNavigator();
  }

  function setViewMode(mode) {
    viewMode = mode === "all" ? "all" : "single";
    modeButtons.forEach((btn) => {
      const isActive = btn.dataset.viewMode === viewMode;
      btn.classList.toggle("active", isActive);
      btn.setAttribute("aria-pressed", String(isActive));
    });
    if (viewMode === "all") {
      cards.forEach((card) => card.classList.remove("hidden"));
      updateProgressAndNavigator();
    } else {
      showQuestion(currentIndex);
    }
  }

  modeButtons.forEach((btn) => {
    btn.addEventListener("click", () => setViewMode(btn.dataset.viewMode));
  });

  // Track active card on click when in "all" view mode so keyboard shortcuts target it
  cards.forEach((card, idx) => {
    card.addEventListener("click", () => {
      if (viewMode === "all" && currentIndex !== idx) {
        currentIndex = idx;
        updateProgressAndNavigator();
      }
    });
  });

  // Restore any localStorage answers not yet reflected if network previously dropped
  if (localBackupKey) {
    try {
      const raw = window.localStorage.getItem(localBackupKey);
      if (raw) {
        const parsed = JSON.parse(raw);
        Object.entries(parsed).forEach(([qid, optId]) => {
          if (localAnswers[qid] === undefined && optId !== null) {
            const radio = form.querySelector(`input[name="question_${qid}"][value="${optId}"]`);
            if (radio) {
              radio.checked = true;
              localAnswers[qid] = Number(optId);
              syncCardSelectionStyles(qid);
            }
          }
        });
      }
    } catch {}
  }

  // Restore flagged questions for this attempt
  if (localFlagsKey) {
    try {
      const rawFlags = window.localStorage.getItem(localFlagsKey);
      if (rawFlags) {
        const arr = JSON.parse(rawFlags);
        if (Array.isArray(arr)) {
          arr.forEach((idx) => {
            const n = Number(idx);
            if (Number.isInteger(n) && n >= 0 && n < cards.length) {
              flaggedSet.add(n);
              syncFlagButtonUI(n);
            }
          });
        }
      }
    } catch {}
  }

  // Auto-save to server with offline queue & retry
  const offlineBanner = document.querySelector("#offline-banner");
  const dirtyAnswers = {};

  function setOfflineUi(isOffline) {
    if (offlineBanner) offlineBanner.classList.toggle("show", isOffline);
    if (isOffline) setAutosaveState("offline", "📡 Mất mạng · Đã lưu tạm");
  }

  async function flushDirtyAnswers() {
    const entries = Object.entries(dirtyAnswers);
    if (!entries.length || !config.saveUrl || isSubmitting || !navigator.onLine) return;
    setAutosaveState("saving", "↻ Đang đồng bộ...");
    try {
      const response = await fetch(config.saveUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          "X-CSRF-Token": csrfToken,
        },
        body: JSON.stringify({
          answers: entries.map(([qid, optId]) => ({
            question_id: Number(qid),
            selected_option_id: optId !== null ? Number(optId) : null,
          })),
        }),
      });
      const body = await response.json();
      if (body?.data?.expired && body?.data?.redirect_url) {
        isSubmitting = true;
        clearInterval(timerInterval);
        window.location.assign(body.data.redirect_url);
        return;
      }
      if (!response.ok || !body?.success) throw new Error(body?.message || "Lỗi đồng bộ.");
      entries.forEach(([qid]) => delete dirtyAnswers[qid]);
      const nowTime = new Date().toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
      setAutosaveState("saved", `✓ Đã lưu lúc ${nowTime}`);
    } catch {
      setAutosaveState("error", "⚠ Lưu lỗi · Bấm thử lại");
    }
  }

  window.addEventListener("offline", () => setOfflineUi(true));
  window.addEventListener("online", () => {
    setOfflineUi(false);
    flushDirtyAnswers();
  });
  if (!navigator.onLine) setOfflineUi(true);
  autosaveStatus?.addEventListener("click", () => {
    if (autosaveStatus.classList.contains("error") || Object.keys(dirtyAnswers).length) {
      flushDirtyAnswers();
    }
  });

  async function saveAnswerToServer(questionId, selectedOptionId) {
    if (!config.saveUrl || isSubmitting) return;
    dirtyAnswers[questionId] = selectedOptionId;
    if (!navigator.onLine) {
      setOfflineUi(true);
      return;
    }
    setAutosaveState("saving", "↻ Đang lưu...");
    try {
      const response = await fetch(config.saveUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          "X-CSRF-Token": csrfToken,
        },
        body: JSON.stringify({
          question_id: Number(questionId),
          selected_option_id: selectedOptionId !== null ? Number(selectedOptionId) : null,
        }),
      });
      const body = await response.json();
      if (body?.data?.expired && body?.data?.redirect_url) {
        isSubmitting = true;
        clearInterval(timerInterval);
        window.location.assign(body.data.redirect_url);
        return;
      }
      if (!response.ok || !body?.success) {
        if (response.status === 409 && body?.data?.redirect_url) {
          window.location.assign(body.data.redirect_url);
          return;
        }
        throw new Error(body?.message || "Lỗi lưu tạm.");
      }
      delete dirtyAnswers[questionId];
      const nowTime = new Date().toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
      setAutosaveState("saved", `✓ Đã lưu lúc ${nowTime}`);
    } catch {
      if (!navigator.onLine) {
        setOfflineUi(true);
      } else {
        setAutosaveState("error", "⚠ Lưu lỗi · Bấm thử lại");
      }
    }
  }

  function selectRadioOption(radio) {
    if (!radio) return;
    radio.checked = true;
    radio.dispatchEvent(new Event("change"));
  }

  // Option selection listener
  document.querySelectorAll(".option-label").forEach((label) => {
    const input = label.querySelector('input[type="radio"]');
    if (!input) return;
    input.addEventListener("change", () => {
      const qid = Number(label.dataset.questionId);
      const optId = Number(input.value);
      localAnswers[qid] = optId;
      backupToLocalStorage();
      syncCardSelectionStyles(qid);
      updateProgressAndNavigator();
      saveAnswerToServer(qid, optId);
    });
  });

  // Clear selection button
  document.querySelectorAll(".btn-clear-choice").forEach((btn) => {
    btn.addEventListener("click", () => {
      const qid = Number(btn.dataset.questionId);
      const radios = form.querySelectorAll(`input[name="question_${qid}"]`);
      const hadSelection = Array.from(radios).some((r) => r.checked);
      if (!hadSelection) return;
      radios.forEach((r) => (r.checked = false));
      delete localAnswers[qid];
      backupToLocalStorage();
      syncCardSelectionStyles(qid);
      updateProgressAndNavigator();
      saveAnswerToServer(qid, null);
    });
  });

  // Prev / Next buttons & Navigator pills
  document.querySelectorAll(".btn-prev-q").forEach((btn) => {
    btn.addEventListener("click", () => showQuestion(currentIndex - 1));
  });
  document.querySelectorAll(".btn-next-q").forEach((btn) => {
    btn.addEventListener("click", () => showQuestion(currentIndex + 1));
  });
  navPills.forEach((pill) => {
    pill.addEventListener("click", () => showQuestion(Number(pill.dataset.navIndex)));
  });

  // Mobile sticky bar controls
  mbPrev?.addEventListener("click", () => showQuestion(currentIndex - 1));
  mbNext?.addEventListener("click", () => showQuestion(currentIndex + 1));
  mbPalette?.addEventListener("click", () => {
    sidebarEl?.scrollIntoView({ behavior: "auto", block: "start" });
  });
  mbSubmit?.addEventListener("click", () => openSubmitModal());

  // Flag for review buttons
  document.querySelectorAll(".flag-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.dataset.flagIndex);
      toggleFlag(idx);
    });
  });

  // Keyboard shortcuts: 1-4 or A-D select options, ArrowLeft/Right switch question, ArrowUp/Down cycle options, F flags
  const optionKeyMap = {
    "1": 0, "2": 1, "3": 2, "4": 3,
    a: 0, b: 1, c: 2, d: 3,
    A: 0, B: 1, C: 2, D: 3,
  };

  document.addEventListener("keydown", (e) => {
    if (isSubmitting) return;
    if (e.key === "Escape" && submitModal?.classList.contains("open")) {
      e.preventDefault();
      submitModal.classList.remove("open");
      return;
    }
    if (submitModal?.classList.contains("open")) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const activeTag = document.activeElement?.tagName;
    if (["TEXTAREA", "SELECT"].includes(activeTag)) return;
    if (activeTag === "INPUT" && document.activeElement?.type !== "radio") return;

    if (e.key === "ArrowLeft") {
      e.preventDefault();
      showQuestion(currentIndex - 1);
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      showQuestion(currentIndex + 1);
    } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      const activeCard = cards[currentIndex];
      const radios = Array.from(activeCard?.querySelectorAll('input[type="radio"]') || []);
      if (!radios.length) return;
      e.preventDefault();
      const curIdx = radios.findIndex((r) => r.checked);
      let nextIdx;
      if (curIdx === -1) {
        nextIdx = e.key === "ArrowDown" ? 0 : radios.length - 1;
      } else {
        nextIdx = (curIdx + (e.key === "ArrowDown" ? 1 : -1) + radios.length) % radios.length;
      }
      selectRadioOption(radios[nextIdx]);
    } else if (Object.prototype.hasOwnProperty.call(optionKeyMap, e.key)) {
      const activeCard = cards[currentIndex];
      const radios = activeCard?.querySelectorAll('input[type="radio"]');
      const target = radios?.[optionKeyMap[e.key]];
      if (target) {
        e.preventDefault();
        selectRadioOption(target);
      }
    } else if (e.key === "f" || e.key === "F") {
      e.preventDefault();
      toggleFlag(currentIndex);
    }
  });

  // Submit logic
  async function performSubmit(autoSubmitted = false) {
    if (isSubmitting) return;
    isSubmitting = true;
    clearInterval(timerInterval);
    if (submitModal) submitModal.classList.remove("open");

    const confirmBtn = document.querySelector("#confirm-submit-btn");
    if (confirmBtn) {
      confirmBtn.disabled = true;
      confirmBtn.textContent = "Đang chấm điểm...";
    }

    const answersPayload = collectAllAnswers();
    if (config.submitUrl) {
      try {
        const res = await fetch(config.submitUrl, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
            "X-CSRF-Token": csrfToken,
          },
          body: JSON.stringify({
            answers: answersPayload,
            auto_submitted: autoSubmitted,
          }),
        });
        const body = await res.json();
        if (res.ok && body?.success && body?.data?.redirect_url) {
          if (localBackupKey) {
            try { window.localStorage.removeItem(localBackupKey); } catch {}
          }
          if (localFlagsKey) {
            try { window.localStorage.removeItem(localFlagsKey); } catch {}
          }
          window.location.assign(body.data.redirect_url);
          return;
        }
      } catch {}
    }
    // Fallback to standard HTML form POST
    if (localBackupKey) {
      try { window.localStorage.removeItem(localBackupKey); } catch {}
    }
    if (localFlagsKey) {
      try { window.localStorage.removeItem(localFlagsKey); } catch {}
    }
    form.submit();
  }

  // Pre-submit verification modal
  function openSubmitModal() {
    const unansweredIndices = [];
    let answeredCount = 0;
    cards.forEach((card, idx) => {
      const qid = Number(card.dataset.questionId);
      if (getSelectedOptionForQuestion(qid) !== null) {
        answeredCount += 1;
      } else {
        unansweredIndices.push(idx);
      }
    });

    document.querySelector("#modal-answered-count").textContent = String(answeredCount);
    document.querySelector("#modal-unanswered-count").textContent = String(unansweredIndices.length);
    document.querySelector("#modal-flagged-count").textContent = String(flaggedSet.size);

    const unWrap = document.querySelector("#modal-unanswered-wrap");
    const unChips = document.querySelector("#modal-unanswered-chips");
    unChips.replaceChildren();
    if (unansweredIndices.length) {
      unWrap.style.display = "block";
      unansweredIndices.forEach((idx) => {
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = "jump-chip";
        chip.textContent = `Câu ${idx + 1}`;
        chip.addEventListener("click", () => {
          submitModal.classList.remove("open");
          showQuestion(idx);
        });
        unChips.append(chip);
      });
    } else {
      unWrap.style.display = "none";
    }

    const flagWrap = document.querySelector("#modal-flagged-wrap");
    const flagChips = document.querySelector("#modal-flagged-chips");
    flagChips.replaceChildren();
    if (flaggedSet.size) {
      flagWrap.style.display = "block";
      Array.from(flaggedSet)
        .sort((a, b) => a - b)
        .forEach((idx) => {
          const chip = document.createElement("button");
          chip.type = "button";
          chip.className = "jump-chip";
          chip.textContent = `Câu ${idx + 1}`;
          chip.addEventListener("click", () => {
            submitModal.classList.remove("open");
            showQuestion(idx);
          });
          flagChips.append(chip);
        });
    } else {
      flagWrap.style.display = "none";
    }

    submitModal.classList.add("open");
    document.querySelector("#confirm-submit-btn")?.focus();
  }

  document.querySelector("#open-submit-modal-btn")?.addEventListener("click", openSubmitModal);
  document.querySelector("#cancel-submit-btn")?.addEventListener("click", () => {
    submitModal.classList.remove("open");
  });
  submitModal?.addEventListener("click", (e) => {
    if (e.target === submitModal) submitModal.classList.remove("open");
  });
  document.querySelector("#confirm-submit-btn")?.addEventListener("click", () => performSubmit(false));

  // Countdown Timer (< 2 minutes visual warning + time track bar)
  function formatTime(secs) {
    const mins = Math.floor(secs / 60);
    const rem = secs % 60;
    return `${String(mins).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
  }

  function updateTimerDisplay() {
    if (!timerDisplay) return;
    timerDisplay.textContent = formatTime(remainingSeconds);

    const pct = Math.max(0, Math.min(100, (remainingSeconds / totalDurationSeconds) * 100));
    if (timeTrackFill) {
      timeTrackFill.style.width = `${pct}%`;
    }

    // Visual warning when < 2 minutes (< 120s) remain
    if (remainingSeconds > 0 && remainingSeconds < 120) {
      timerBadge?.classList.remove("warning");
      timerBadge?.classList.add("danger");
      timeTrack?.classList.remove("warning");
      timeTrack?.classList.add("danger");
      timeWarningBanner?.classList.add("show");
    } else if (remainingSeconds <= 300) {
      timerBadge?.classList.remove("danger");
      timerBadge?.classList.add("warning");
      timeTrack?.classList.remove("danger");
      timeTrack?.classList.add("warning");
      timeWarningBanner?.classList.remove("show");
    } else {
      timerBadge?.classList.remove("warning", "danger");
      timeTrack?.classList.remove("warning", "danger");
      timeWarningBanner?.classList.remove("show");
    }
  }

  updateTimerDisplay();
  if (remainingSeconds <= 0) {
    timeoutOverlay?.classList.add("open");
    performSubmit(true);
  } else {
    timerInterval = setInterval(() => {
      remainingSeconds -= 1;
      if (remainingSeconds <= 0) {
        remainingSeconds = 0;
        updateTimerDisplay();
        timeoutOverlay?.classList.add("open");
        performSubmit(true);
        return;
      }
      updateTimerDisplay();
    }, 1000);
  }

  updateProgressAndNavigator();
})();
