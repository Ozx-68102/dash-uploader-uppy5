const STYLE_ID = "uppy-dashboard-layout-style";

const STYLE_CONTENT = `
  .uppy-Container > .uppy-Root,
  .uppy-Container > .uppy-Root > .uppy-Dashboard:not(.uppy-Dashboard--modal) {
    width: 100%;
    height: 100%;
  }

  .uppy-Dashboard-progressindicators:not(:has(.uppy-StatusBar:not([aria-hidden="true"]))) .uppy-Informer {
    bottom: 8px;
  }
`;

export const ensureDashboardLayoutStyle = (): void => {
  if (typeof document === "undefined" || document.getElementById(STYLE_ID)) return;

  const styleEl = document.createElement("style");
  styleEl.id = STYLE_ID;
  styleEl.textContent = STYLE_CONTENT;
  document.head.appendChild(styleEl);
};
