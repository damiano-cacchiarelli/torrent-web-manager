import { language, t } from "./i18n.js";

const storageKey = "torrent-web-manager.torrent-order";
export const sortFields = [
  { key: "client", label: "sort.client" },
  { key: "name", label: "sort.name", asc: "sort.az", desc: "sort.za" },
  { key: "added_on", label: "sort.added", asc: "sort.oldest", desc: "sort.newest", descending: true },
  { key: "progress", label: "common.progress", asc: "sort.lowest", desc: "sort.highest" },
  { key: "total_size", label: "sort.size", asc: "sort.smallest", desc: "sort.largest", descending: true },
  { key: "category", label: "common.category", asc: "sort.az", desc: "sort.za" },
];

export const orders = sortFields.flatMap(field => field.asc
  ? ["asc", "desc"].map(direction => ({ field, direction, id: field.key + "-" + direction }))
  : [{ field, id: "client" }]);

export function findOrder(id) {
  return orders.find(order => order.id === id);
}

export function defaultOrder() {
  try {
    return findOrder(localStorage.getItem(storageKey)) ?? orders[0];
  } catch {
    return orders[0];
  }
}

export function saveOrder(order) {
  localStorage.setItem(storageKey, order.id);
}

export function orderLabel({ field, direction }) {
  return t(field.label) + (direction ? " · " + t(field[direction]) : "");
}

function normalize(text) {
  return text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace(/[\s._-]+/g, " ").trim();
}

export function nameMatcher(query) {
  const search = normalize(query);
  if (!search) return () => true;
  const terms = search.split(" ");
  return name => {
    const normalized = normalize(name);
    return terms.every(term => normalized.includes(term));
  };
}

function valueFor(row, key) {
  const value = row[key];
  if (key === "category" || key === "name") return value || null;
  if (!Number.isFinite(value) || value < 0) return null;
  if (key === "added_on" && (!value || value > 8_640_000_000_000)) return null;
  return value;
}

// Only the primary comparison changes direction. Unknown values always follow known ones.
export function compareTorrents({ field, direction }) {
  const { compare } = new Intl.Collator(language.value, { numeric: true, sensitivity: "base" });
  return (a, b) => {
    const x = valueFor(a, field.key);
    const y = valueFor(b, field.key);
    if ((x === null) !== (y === null)) return x === null ? 1 : -1;
    const delta = x === y ? 0 : typeof x === "string" ? compare(x, y) : x - y;
    return (direction === "desc" ? -delta : delta) || compare(a.name, b.name) || a.hash.localeCompare(b.hash);
  };
}

export function sortMetadata(row, key) {
  if (key !== "added_on" && key !== "total_size") return "";
  const value = valueFor(row, key);
  if (value === null) return "—";
  if (key === "added_on") {
    return new Date(value * 1000).toLocaleString(language.value, { dateStyle: "medium", timeStyle: "short" });
  }
  const units = ["B", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB"];
  let size = value, index = 0;
  while (size >= 1024 && index < units.length - 1) {
    size /= 1024;
    index++;
  }
  return size.toLocaleString(language.value, { maximumFractionDigits: 2 }) + " " + units[index];
}
