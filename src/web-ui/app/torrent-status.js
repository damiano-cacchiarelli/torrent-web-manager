// Match the WebUI independently for each filter. A queued upload is also seeding
// and completed. Rounded progress and the row's single display group cannot tell us this.
const stopped = new Set(["stoppedDL", "stoppedUP", "pausedDL", "pausedUP"]);
const seeding = new Set(["uploading", "forcedUP", "stalledUP", "queuedUP", "checkingUP"]);
const checking = new Set(["checkingDL", "checkingUP", "checkingResumeData", "queuedForChecking"]);
const errors = new Set(["error", "missingFiles", "unknown"]);
const completed = state => state === "uploading" || state.includes("UP");
const active = ({ dlspeed, upspeed }) => dlspeed > 0 || upspeed > 0;

export const statusGroups = [
  { label: "status.general", options: [
    { value: "", label: "dashboard.allStatuses", icon: "list", matches: () => true },
    { value: "Downloading", label: "group.Downloading", icon: "download",
      matches: ({ state }) => state === "downloading" || state.includes("DL") },
    { value: "Seeding", label: "group.Seeding", icon: "upload", matches: t => seeding.has(t.state) },
    { value: "Completed", label: "group.Completed", icon: "check", matches: t => completed(t.state) },
  ] },
  { label: "status.execution", options: [
    { value: "Running", label: "status.running", icon: "play", matches: t => !stopped.has(t.state) },
    { value: "Stopped", label: "group.Stopped", icon: "stop", matches: t => stopped.has(t.state) },
    { value: "Queued", label: "group.Queued", icon: "clock",
      matches: ({ state }) => state === "queuedUP" || state === "queuedDL" },
  ] },
  { label: "status.traffic", options: [
    { value: "Active", label: "status.active", icon: "active", matches: active },
    { value: "Inactive", label: "status.inactive", icon: "idle", matches: t => !active(t) },
  ] },
  { label: "status.waiting", options: [
    { value: "Stalled", label: "status.stalled", icon: "wait",
      matches: ({ state }) => state === "stalledUP" || state === "stalledDL" },
    { value: "StalledUploading", label: "status.stalledUploading", icon: "waitUp", matches: t => t.state === "stalledUP" },
    { value: "StalledDownloading", label: "status.stalledDownloading", icon: "waitDown", matches: t => t.state === "stalledDL" },
  ] },
  { label: "status.operations", options: [
    { value: "Checking", label: "group.Checking", icon: "refresh", matches: t => checking.has(t.state) },
    { value: "Moving", label: "status.moving", icon: "move", matches: t => t.state === "moving" },
    { value: "Error", label: "dashboard.errors", icon: "warning", matches: t => errors.has(t.state) },
  ] },
];

export const statusOptions = statusGroups.flatMap(group => group.options);
export const statusByValue = new Map(statusOptions.map(option => [option.value, option]));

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

export function rowStatusLabel({ state, state_group: group }) {
  return rowLabels.get(state) ?? statusByValue.get(group)?.label ?? "state.unknown";
}

export function torrentStatusIcon({ state, state_group: group }) {
  if (group === "Stopped" && completed(state)) return "check";
  return rowIcons.get(state) ?? statusByValue.get(group)?.icon ?? "help";
}
