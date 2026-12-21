/* Learner app bar behaviour (logout). account.js handles its own logout. */
(() => {
  if (window.accountDashboardConfig) return;
  const btn = document.querySelector("#logout-button[data-logout-url]");
  if (!btn) return;
  btn.addEventListener("click", async () => {
    btn.disabled = true;
    const original = btn.textContent;
    btn.textContent = "Đang đăng xuất…";
    try {
      const res = await fetch(btn.dataset.logoutUrl, {
        method: "POST",
        headers: {
          Accept: "application/json",
          "X-CSRF-Token": document.querySelector('meta[name="csrf-token"]')?.content || "",
        },
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok || !body?.success) throw new Error();
      window.location.assign(btn.dataset.loginUrl || "/login");
    } catch {
      btn.disabled = false;
      btn.textContent = original;
    }
  });
})();
