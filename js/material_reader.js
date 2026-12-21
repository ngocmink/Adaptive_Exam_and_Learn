(() => {
  const cfg = window.materialReaderConfig;
  if (!cfg || !cfg.fileUrl) return;

  const viewerShell = document.querySelector("#pdf-viewer-shell");
  const frame = document.querySelector("#pdf-frame");
  const loadingOverlay = document.querySelector("#pdf-loading-overlay");
  const errorPanel = document.querySelector("#pdf-error-state");
  const errorCodeEl = document.querySelector("#pdf-error-code");
  const errorTitleEl = document.querySelector("#pdf-error-title");
  const errorMessageEl = document.querySelector("#pdf-error-message");
  const errorHintEl = document.querySelector("#pdf-error-hint");
  const statusPill = document.querySelector("#pdf-status-pill");
  const retryBtn = document.querySelector("#btn-retry-pdf");
  const reloadBtn = document.querySelector("#btn-reload-pdf");
  const fullscreenBtn = document.querySelector("#btn-fullscreen");
  const errorLoginBtn = document.querySelector("#btn-error-login");
  const errorOpenTabBtn = document.querySelector("#btn-error-open-tab");

  let frameLoaded = false;
  let verifySequence = 0;

  function describeHttpError(status, serverMessage) {
    if (status === 401) {
      return {
        status: 401,
        codeText: "HTTP 401",
        badgeClass: "http-code-401",
        pillClass: "error-503",
        pillText: "⚠ Hết phiên đăng nhập",
        title: "Phiên đăng nhập đã hết hạn",
        message: serverMessage || "Bạn cần đăng nhập lại để tiếp tục truy cập tài liệu PDF bảo mật.",
        hint: "Nhấn Đăng nhập lại để làm mới phiên học tập của bạn.",
        showLogin: true,
      };
    }
    if (status === 404) {
      return {
        status: 404,
        codeText: "HTTP 404",
        badgeClass: "http-code-404",
        pillClass: "error-404",
        pillText: "✕ Lỗi HTTP 404",
        title: "Không tìm thấy tệp PDF (404)",
        message: "Tệp PDF của tài liệu này không tồn tại trên hệ thống lưu trữ hoặc tài liệu đã bị tạm ẩn.",
        hint: "Hãy quay lại kho học tập để chọn tài liệu khác hoặc chuyển ngay sang phần luyện tập thích ứng.",
        showLogin: false,
      };
    }
    if (status === 503) {
      return {
        status: 503,
        codeText: "HTTP 503",
        badgeClass: "http-code-503",
        pillClass: "error-503",
        pillText: "⚠ Lỗi HTTP 503",
        title: "Dịch vụ lưu trữ PDF chưa sẵn sàng (503)",
        message: "Hệ thống lưu trữ tài liệu PDF hiện chưa được cấu hình hoặc đang tạm thời gián đoạn.",
        hint: "Bạn vẫn có thể xem metadata, đề kiểm tra liên quan và bắt đầu luyện tập, hoặc bấm Thử tải lại sau ít phút.",
        showLogin: false,
      };
    }
    if (status >= 500) {
      return {
        status,
        codeText: `HTTP ${status}`,
        badgeClass: "http-code-502",
        pillClass: "error-503",
        pillText: `⚠ Lỗi HTTP ${status}`,
        title: "Không thể kết nối kho lưu trữ PDF",
        message: `Máy chủ lưu trữ PDF đang tạm thời không phản hồi (HTTP ${status}).`,
        hint: "Vui lòng chờ vài giây rồi bấm Thử tải lại PDF hoặc thử mở tài liệu ở tab mới.",
        showLogin: false,
      };
    }
    return {
      status: status || 503,
      codeText: status ? `HTTP ${status}` : "Mất kết nối",
      badgeClass: "http-code-503",
      pillClass: "error-503",
      pillText: "⚠ Không thể tải PDF",
      title: "Không thể tải tài liệu PDF",
      message: serverMessage || "Kết nối tới máy chủ bị gián đoạn khi kiểm tra tệp PDF.",
      hint: "Kiểm tra kết nối mạng rồi bấm Thử tải lại PDF.",
      showLogin: false,
    };
  }

  function setStatusPill(text, extraClass = "") {
    if (!statusPill) return;
    statusPill.textContent = text;
    statusPill.className = "status-pill" + (extraClass ? ` ${extraClass}` : "");
  }

  function showLoading() {
    loadingOverlay?.classList.remove("hidden");
    errorPanel?.classList.add("hidden");
    setStatusPill("Đang kiểm tra tệp...");
  }

  function hideLoading() {
    loadingOverlay?.classList.add("hidden");
  }

  function showError(info) {
    hideLoading();
    if (frame) {
      frame.classList.add("hidden");
      frame.removeAttribute("src");
    }
    if (errorCodeEl) {
      errorCodeEl.textContent = info.codeText;
      errorCodeEl.className = `http-code-badge ${info.badgeClass}`;
    }
    if (errorTitleEl) errorTitleEl.textContent = info.title;
    if (errorMessageEl) errorMessageEl.textContent = info.message;
    if (errorHintEl) errorHintEl.textContent = info.hint;
    if (errorLoginBtn) errorLoginBtn.classList.toggle("hidden", !info.showLogin);
    if (errorOpenTabBtn) errorOpenTabBtn.classList.toggle("hidden", Boolean(info.showLogin));
    errorPanel?.classList.remove("hidden");
    setStatusPill(info.pillText, info.pillClass);
  }

  function showHealthyFrame(forceReload) {
    errorPanel?.classList.add("hidden");
    if (!frame) return;
    frame.classList.remove("hidden");
    const currentSrc = frame.getAttribute("src");
    if (forceReload || !currentSrc) {
      frameLoaded = false;
      frame.setAttribute("src", "about:blank");
      window.requestAnimationFrame(() => {
        frame.setAttribute("src", cfg.fileUrl);
      });
    } else if (frameLoaded) {
      hideLoading();
    }
    setStatusPill("✓ Sẵn sàng", "ready");
    window.setTimeout(() => {
      if (!errorPanel || errorPanel.classList.contains("hidden")) {
        hideLoading();
      }
    }, 1800);
  }

  async function probePdfEndpoint() {
    try {
      const response = await fetch(cfg.fileUrl, {
        method: "GET",
        redirect: "manual",
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      });
      if (response.type === "opaqueredirect" || (response.status >= 200 && response.status < 400)) {
        return { ok: true };
      }
      let message = "";
      try {
        const body = await response.json();
        if (body && typeof body.message === "string") {
          message = body.message;
        }
      } catch {}
      return { ok: false, status: response.status, message };
    } catch {
      return { ok: false, status: 0, message: "" };
    }
  }

  async function verifyAndLoad({ forceReload = false } = {}) {
    const seq = ++verifySequence;
    if (retryBtn) retryBtn.disabled = true;
    if (reloadBtn) reloadBtn.disabled = true;
    showLoading();

    const probe = await probePdfEndpoint();
    if (seq !== verifySequence) return;

    if (retryBtn) retryBtn.disabled = false;
    if (reloadBtn) reloadBtn.disabled = false;

    if (probe.ok) {
      showHealthyFrame(forceReload);
      return;
    }
    showError(describeHttpError(probe.status, probe.message));
  }

  if (frame) {
    frame.addEventListener("load", () => {
      if (!frame.getAttribute("src") || frame.getAttribute("src") === "about:blank") return;
      frameLoaded = true;
      if (errorPanel?.classList.contains("hidden")) {
        hideLoading();
      }
    });
  }

  retryBtn?.addEventListener("click", () => {
    verifyAndLoad({ forceReload: true });
  });

  reloadBtn?.addEventListener("click", () => {
    verifyAndLoad({ forceReload: true });
  });

  function syncFullscreenLabel() {
    if (!fullscreenBtn || !viewerShell) return;
    const isFs =
      document.fullscreenElement === viewerShell || viewerShell.classList.contains("is-expanded");
    fullscreenBtn.textContent = isFs ? "⤢ Thu nhỏ" : "⛶ Toàn màn hình";
  }

  fullscreenBtn?.addEventListener("click", async () => {
    if (!viewerShell) return;
    if (document.fullscreenElement === viewerShell) {
      try {
        await document.exitFullscreen();
      } catch {
        viewerShell.classList.remove("is-expanded");
      }
      syncFullscreenLabel();
      return;
    }
    if (typeof viewerShell.requestFullscreen === "function") {
      try {
        await viewerShell.requestFullscreen();
        syncFullscreenLabel();
        return;
      } catch {}
    }
    viewerShell.classList.toggle("is-expanded");
    syncFullscreenLabel();
  });

  document.addEventListener("fullscreenchange", syncFullscreenLabel);

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && viewerShell?.classList.contains("is-expanded")) {
      viewerShell.classList.remove("is-expanded");
      syncFullscreenLabel();
    }
  });

  if (!cfg.hasInitialError) {
    verifyAndLoad({ forceReload: false });
  }
})();
