(() => {
  const { version, supported, updateAvailable, modsHash, setupId, mods, setupUrl } = window.t3CodeOverlay;
  const updateCheckInterval = 5 * 60 * 1000;
  const storageKey = "t3-code-overlay:unsupported-version";

  const readChoice = () => {
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey));
      return saved?.version === version && saved.setupId === setupId ? saved.useMods : null;
    } catch {
      return null;
    }
  };

  const ask = ({ title, text, no, yes }) =>
    new Promise((resolve) => {
      const dialog = document.createElement("dialog");
      dialog.id = "t3-code-overlay";
      dialog.setAttribute("aria-labelledby", "t3-code-overlay-title");
      dialog.style.cssText =
        "margin:auto;width:min(28rem,calc(100vw - 2rem));padding:1.5rem;border:1px solid var(--border);border-radius:1rem;background:var(--popover);color:var(--popover-foreground);box-shadow:0 20px 60px rgb(0 0 0/.3);font-size:.875rem;line-height:1.5";
      dialog.tabIndex = -1;
      const style = document.createElement("style");
      style.textContent =
        "#t3-code-overlay{outline:none}#t3-code-overlay button:focus-visible{outline:2px solid var(--primary);outline-offset:2px}";
      const heading = document.createElement("h2");
      heading.id = "t3-code-overlay-title";
      heading.textContent = title;
      heading.style.cssText = "font-size:1.0625rem;font-weight:600";
      const body = document.createElement("p");
      body.textContent = text;
      body.style.cssText = "margin-top:.5rem;color:var(--muted-foreground)";
      const buttons = document.createElement("div");
      buttons.style.cssText = "display:flex;justify-content:flex-end;gap:.5rem;margin-top:1.25rem";
      const addButton = (label, value, colors) => {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = label;
        button.style.cssText = `padding:.4rem .8rem;border-radius:.5rem;font-weight:500;cursor:pointer;${colors}`;
        button.addEventListener("click", () => {
          resolve(value);
          dialog.close();
        });
        buttons.append(button);
      };
      addButton(no, false, "border:1px solid var(--border)");
      addButton(yes, true, "border:1px solid var(--primary);background:var(--primary);color:var(--primary-foreground)");
      dialog.addEventListener("close", () => {
        dialog.remove();
        resolve(null);
      });
      dialog.append(style, heading, body, buttons);
      document.body.append(dialog);
      dialog.showModal();
      dialog.focus();
    });

  const askAboutMods = async () => {
    const useMods = await ask({
      title: `Mods do not support T3 Code ${version} yet`,
      text: `They support ${supported.join(", ") || "an unknown version"} and are off for now, so nothing breaks.${
        updateAvailable ? " A new version of the mods already supports it." : ""
      }`,
      no: "Keep mods off",
      yes: "Use with risk",
    });
    if (useMods === null) return;
    localStorage.setItem(storageKey, JSON.stringify({ version, setupId, useMods }));
    if (useMods) location.reload();
  };

  const askAboutAutoUpdate = async () => {
    const isWaiting = await fetch(setupUrl).then(
      (response) => response.ok,
      () => false,
    );
    if (!isWaiting) return;
    const autoUpdate = await ask({
      title: "Keep your mods up to date?",
      text: "New versions of the mods will install by themselves, and your mods will be set up again whenever T3 Code updates.",
      no: "No, thanks",
      yes: "Keep up to date",
    });
    if (autoUpdate !== null) await fetch(setupUrl, { method: "POST", body: JSON.stringify({ autoUpdate }) });
  };

  const isModsUpdateReady = async () => {
    const script = await fetch("/config.js", { cache: "no-store" }).then((response) => response.text());
    const latest = JSON.parse(script.slice(script.indexOf("{"), script.lastIndexOf("}") + 1));
    const isNowSupported = !supported.includes(version) && latest.supported.includes(version);
    return latest.modsHash !== modsHash || isNowSupported;
  };

  const isT3UpdateReady = async () => {
    const state = await window.desktopBridge?.getUpdateState?.();
    return ["available", "downloading", "downloaded"].includes(state?.status);
  };

  const offerModsUpdate = async () => {
    const update = await ask({
      title: "New version of your mods is ready",
      text: "T3 Code will reload to apply it. Running agents keep working.",
      no: "Later",
      yes: "Update mods",
    });
    if (update) location.reload();
    return update;
  };

  const extendUpdateButton = () => {
    const style = document.createElement("style");
    style.textContent =
      '[data-mods-update] [data-sidebar-update]{position:relative}[data-mods-update] [data-sidebar-update]::after{content:"";position:absolute;top:.125rem;right:.125rem;width:.5rem;height:.5rem;border-radius:50%;background:var(--primary);pointer-events:none}';
    document.head.append(style);

    let isT3Updating = false;
    let isPostponed = false;
    const refresh = async () => {
      const [isReady, isT3Ready] = await Promise.all([isModsUpdateReady(), isT3UpdateReady()]).catch(() => [false, false]);
      isT3Updating = isT3Ready;
      document.documentElement.toggleAttribute("data-mods-update", isReady && !isT3Ready && !isPostponed);
    };
    const onClick = async (event) => {
      const isButton = event.target instanceof Element && event.target.closest("[data-sidebar-update] button");
      if (!isButton || isT3Updating || !document.documentElement.hasAttribute("data-mods-update")) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      isPostponed = !(await offerModsUpdate());
      refresh();
    };
    window.addEventListener("click", onClick, true);
    window.addEventListener("focus", refresh);
    window.desktopBridge?.onUpdateState?.(refresh);
    setInterval(refresh, updateCheckInterval);
  };

  const useMods = supported.includes(version) || readChoice();
  if (useMods) document.write(mods.map((name) => `<script src="/mods/${name}"></script>`).join(""));

  window.addEventListener("load", async () => {
    extendUpdateButton();
    if (useMods === null) await askAboutMods();
    if (setupUrl) await askAboutAutoUpdate();
  });
})();
