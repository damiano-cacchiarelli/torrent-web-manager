export const dashboardKeys = ["q", "category", "status", "sort", "page", "size"];

export function dashboardParams(search = location.search) {
  const current = new URLSearchParams(search);
  const params = new URLSearchParams();
  for (const key of dashboardKeys) {
    if (current.get(key)) params.set(key, current.get(key));
  }
  return params;
}
