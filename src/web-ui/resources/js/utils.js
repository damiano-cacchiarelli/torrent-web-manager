function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text != null) node.textContent = text;
  return node;
}

function feedback(node, message = "", error = false) {
  node.hidden = !message;
  node.textContent = message;
  node.dataset.type = error ? "error" : "";
}

function dashboardParams() {
  const current = new URLSearchParams(location.search);
  const params = new URLSearchParams();
  for (const key of ["q", "category", "status"]) {
    if (current.get(key)) params.set(key, current.get(key));
  }
  return params;
}
