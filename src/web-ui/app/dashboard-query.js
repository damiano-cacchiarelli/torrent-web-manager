const filterKeys = ["q", "category", "status"];

export function dashboardParams(search = location.search) {
  const current = new URLSearchParams(search);
  const params = new URLSearchParams();
  for (const key of filterKeys) {
    if (current.get(key)) params.set(key, current.get(key));
  }
  return params;
}
