(() => {
  const findProjectFilter = () => {
    for (const button of document.querySelectorAll('[role="combobox"][aria-haspopup]')) {
      const fiberKey = Object.keys(button).find((key) => key.startsWith("__reactFiber$"));
      let fiber = fiberKey ? button[fiberKey] : null;
      while (fiber) {
        const props = fiber.memoizedProps;
        if (
          Array.isArray(props?.scopeGroups) &&
          Array.isArray(props.projectScopeKeys) &&
          typeof props.onSetProjectScopeKeys === "function"
        ) {
          return props;
        }
        fiber = fiber.return;
      }
    }
    return null;
  };

  const switchProject = (step) => {
    const filter = findProjectFilter();
    if (!filter) return false;
    const keys = filter.scopeGroups
      .filter((project) => !project.isScratch)
      .map((project) => project.projectKey);
    if (keys.length === 0) return false;
    const current = filter.projectScopeKeys.length === 1 ? keys.indexOf(filter.projectScopeKeys[0]) : -1;
    const start = current === -1 && step < 0 ? 0 : current;
    filter.onSetProjectScopeKeys([keys[(start + step + keys.length) % keys.length]]);
    return true;
  };

  window.addEventListener(
    "keydown",
    (event) => {
      if (!event.metaKey || !event.altKey || event.ctrlKey || event.shiftKey || event.repeat) return;
      const step = event.code === "BracketRight" ? 1 : event.code === "BracketLeft" ? -1 : 0;
      if (step === 0 || !switchProject(step)) return;
      event.preventDefault();
      event.stopImmediatePropagation();
    },
    true,
  );
})();
