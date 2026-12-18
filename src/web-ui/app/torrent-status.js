export const statusOptions = [
  { value: "", label: "dashboard.allStatuses", icon: "list" },
  { value: "Downloading", label: "group.Downloading", icon: "download" },
  { value: "Seeding", label: "group.Seeding", icon: "upload" },
  { value: "Completed", label: "group.Completed", icon: "check" },
  { value: "Stopped", label: "group.Stopped", icon: "stop" },
  { value: "Queued", label: "group.Queued", icon: "clock" },
  { value: "Checking", label: "group.Checking", icon: "refresh" },
  { value: "Error", label: "dashboard.errors", icon: "warning" },
];

export const statusByValue = new Map(statusOptions.map(option => [option.value, option]));

// qBittorrent's completion filter classifies API states. During a recheck, progress
// can describe the check itself, and the dashboard rounds progress for display.
const completedStates = new Set([
  "uploading", "stalledUP", "forcedUP", "stoppedUP", "queuedUP", "checkingUP", "pausedUP",
]);

const rowLabels = new Map([
  ["stoppedUP", "rowState.completedStopped"],
  ["pausedUP", "rowState.completedStopped"],
  ["stoppedDL", "rowState.downloadStopped"],
  ["pausedDL", "rowState.downloadStopped"],
  ["stalledUP", "rowState.seedingWaiting"],
  ["stalledDL", "rowState.downloadingWaiting"],
  ["moving", "rowState.moving"],
  ["error", "rowState.error"],
  ["missingFiles", "state.missingFiles"],
  ["allocating", "rowState.allocating"],
]);

const rowIcons = new Map([
  ["moving", "move"],
  ["allocating", "file"],
]);

export function matchesStatus(torrent, status) {
  if (status === "Completed") return completedStates.has(torrent.state);
  return !status || torrent.state_group === status;
}

export function rowStatusLabel({ state, state_group: group }) {
  return rowLabels.get(state) ?? statusByValue.get(group)?.label ?? "state.unknown";
}

export function torrentStatusIcon({ state, state_group: group }) {
  if (group === "Stopped" && completedStates.has(state)) return "check";
  return rowIcons.get(state) ?? statusByValue.get(group)?.icon ?? "help";
}
