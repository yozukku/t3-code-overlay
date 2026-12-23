(window.t3CodeMods ??= {}).sessionUsage = ({ current, projection, subagentThreads }) => {
  const models = new Map([[current.providerInstanceId, current.model]]);
  const used = [
    ...[...(projection?.runs ?? [])].reverse(),
    ...(projection?.providerThreads ?? []),
    ...subagentThreads,
    ...(projection?.subagents ?? []),
  ];
  for (const { providerInstanceId, modelSelection } of used) {
    if (providerInstanceId && !models.has(providerInstanceId)) {
      models.set(providerInstanceId, modelSelection?.model ?? null);
    }
  }
  return [...models].map(([providerInstanceId, model]) => ({ providerInstanceId, model }));
};

document.head.append(
  Object.assign(document.createElement("style"), {
    textContent: `
      section:has(#thread-details-usage-heading):has(+ section #thread-details-usage-heading) { padding-bottom: 0.25rem }
      section:has(#thread-details-usage-heading) + section:has(#thread-details-usage-heading) { border-top: 0; padding-top: 0 }
    `,
  }),
);
