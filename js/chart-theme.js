/* Applies the VISE design-system tokens (asset/design-system.css) to Chart.js.
   Safe to include before or after Chart.js loads; exposes window.viseChartTheme. */
(() => {
  const css = (name, fallback) => {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  };

  function palette() {
    return [
      css("--ds-chart-1", "#1a3667"),
      css("--ds-chart-2", "#ed2d7e"),
      css("--ds-chart-3", "#2b8a9e"),
      css("--ds-chart-4", "#e0a526"),
      css("--ds-chart-5", "#6b5bb5"),
      css("--ds-chart-6", "#57a773"),
    ];
  }

  function withAlpha(hex, alpha) {
    const h = hex.replace("#", "");
    if (h.length !== 6) return hex;
    const n = parseInt(h, 16);
    return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
  }

  function apply() {
    if (!window.Chart || window.Chart.__viseThemed) return Boolean(window.Chart);
    const C = window.Chart;
    const font = css("--ds-font-sans", "system-ui, sans-serif");
    C.defaults.font.family = font;
    C.defaults.font.size = 12;
    C.defaults.color = css("--ds-color-text-muted", "#4a5568");
    C.defaults.borderColor = css("--ds-chart-grid", "#e8edf5");
    // Static UI: no chart animations.
    C.defaults.animation = false;
    C.defaults.animations = {};
    C.defaults.transitions.active = { animation: { duration: 0 } };
    C.defaults.plugins.legend.labels.usePointStyle = true;
    C.defaults.plugins.legend.labels.boxWidth = 8;
    C.defaults.plugins.legend.labels.boxHeight = 8;
    C.defaults.plugins.legend.labels.padding = 14;

    const t = C.defaults.plugins.tooltip;
    t.backgroundColor = css("--ds-navy-950", "#0e1f3d");
    t.titleColor = "#ffffff";
    t.bodyColor = "#dfe6f2";
    t.borderColor = "rgba(255,255,255,0.08)";
    t.borderWidth = 1;
    t.cornerRadius = 10;
    t.padding = { top: 10, right: 12, bottom: 10, left: 12 };
    t.titleFont = { family: font, size: 12, weight: "600" };
    t.bodyFont = { family: font, size: 12 };
    t.boxPadding = 6;
    t.usePointStyle = true;
    t.caretSize = 5;
    t.displayColors = true;

    C.defaults.elements.line.borderWidth = 2;
    C.defaults.elements.line.tension = 0.3;
    C.defaults.elements.point.radius = 3;
    C.defaults.elements.point.hoverRadius = 5;
    C.defaults.elements.bar.borderRadius = 6;
    C.defaults.elements.arc.borderWidth = 2;
    C.defaults.elements.arc.borderColor = "#ffffff";
    C.defaults.scale.grid.color = css("--ds-chart-grid", "#e8edf5");
    C.defaults.scale.border = { display: false };
    C.__viseThemed = true;
    return true;
  }

  window.viseChartTheme = { apply, palette, withAlpha, css };
  if (!apply()) {
    window.addEventListener("DOMContentLoaded", apply);
    window.addEventListener("load", apply);
  }
})();
