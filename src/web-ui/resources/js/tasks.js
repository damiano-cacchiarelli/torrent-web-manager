(() => {
  const form = document.querySelector("#task-form");
  const list = document.querySelector(".task-list");
  const message = document.querySelector("#task-message");
  const refresh = document.querySelector("#refresh-tasks");
  let busy = false;
  let draft;
  const load = () => api("tasks");

  function render(tasks) {
    list.replaceChildren();
    for (const task of tasks) {
      const row = element("li");
      const info = element("div");
      info.append(element("strong", "", task.title),
                  element("span", "torrent-category", task.category + " · " + (task.completed ? "Completed" : "To do")));
      row.append(info);
      if (!task.completed) {
        const button = element("button", "app-button", "Complete");
        button.type = "button";
        button.setAttribute("aria-label", "Complete " + task.title);
        button.onclick = () => run(async () => {
          await api("tasks/" + task.id, {method: "PATCH", body: {completed: true}});
          return "Task completed.";
        }, "Saving task…");
        row.append(button);
      }
      list.append(row);
    }
  }

  async function run(action, progress) {
    if (busy) return;
    busy = true;
    const controls = [...form.elements, refresh, ...list.querySelectorAll("button")];
    controls.forEach(control => control.disabled = true);
    feedback(message, progress);
    try {
      const result = action ? await action() : "";
      const tasks = await load();
      render(tasks);
      feedback(message, result || (tasks.length ? "" : "No media tasks yet."));
    } catch (error) {
      try { render(await load()); } catch { /* Keep the last saved list visible. */ }
      feedback(message, error.message, true);
    } finally {
      busy = false;
      controls.forEach(control => control.disabled = false);
    }
  }

  form.onsubmit = event => {
    event.preventDefault();
    const title = form.elements.title.value.trim();
    const category = form.elements.category.value;
    if (!title) {
      feedback(message, "Enter a task title.", true);
      form.elements.title.focus();
      return;
    }
    if (draft?.title !== title || draft?.category !== category) {
      // getRandomValues also works on a local network served over HTTP.
      const bytes = crypto.getRandomValues(new Uint8Array(16));
      bytes[6] = (bytes[6] & 15) | 64;
      bytes[8] = (bytes[8] & 63) | 128;
      const hex = Array.from(bytes, b => b.toString(16).padStart(2, "0")).join("");
      const request_id = [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join("-");
      draft = {title, category, request_id};
    }
    run(async () => {
      await api("tasks", {method: "POST", body: draft});
      form.elements.title.value = "";
      draft = null;
      return "Task added.";
    }, "Saving task…");
  };
  refresh.onclick = () => run(null, "Loading tasks…");
  refresh.click();
})();
