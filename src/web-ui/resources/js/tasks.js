(() => {
  const form = document.querySelector("#task-form");
  const list = document.querySelector(".task-list");
  const message = document.querySelector("#task-message");
  const refresh = document.querySelector("#refresh-tasks");
  const editDialog = document.querySelector("#edit-task-dialog");
  const editForm = document.querySelector("#edit-task-form");
  const editMessage = document.querySelector("#edit-task-message");
  const editFields = form.querySelector(".task-fields").cloneNode(true);
  editFields.querySelector("#category-label").id = "edit-category-label";
  editFields.querySelector("[name=category]").setAttribute("aria-labelledby", "edit-category-label");
  editForm.querySelector("h2").after(editFields);
  form.elements.title.setAttribute("aria-describedby", message.id);
  editForm.elements.title.setAttribute("aria-describedby", editMessage.id);
  let busy = false;
  let draft;
  let editingId;
  const load = () => api("tasks");

  function taskButton(label, task, action) {
    const button = element("button", "app-button", label);
    button.type = "button";
    button.setAttribute("aria-label", label + " " + task.title);
    button.onclick = action;
    return button;
  }

  function render(tasks) {
    list.replaceChildren();
    for (const task of tasks) {
      const row = element("li");
      const info = element("div", "task-copy");
      info.append(element("strong", "", task.title),
                  element("span", "torrent-category", task.category + " · " + (task.completed ? "Completed" : "To do")));
      if (task.description) info.append(element("p", "task-description", task.description));
      if (task.magnet_links.length) {
        const magnets = element("ul", "task-magnets");
        magnets.setAttribute("aria-label", "Magnet links");
        for (const link of task.magnet_links) {
          const item = element("li");
          const anchor = element("a", "", link);
          anchor.href = link;
          item.append(anchor);
          magnets.append(item);
        }
        info.append(magnets);
      }
      const actions = element("div", "action-row");
      if (!task.completed) {
        actions.append(taskButton("Complete", task, () => run(async () => {
          await api("tasks/" + task.id, {method: "PATCH", body: {completed: true}});
          return "Task completed.";
        }, "Saving task…")));
      }
      actions.append(taskButton("Edit", task, () => startEditing(task)));
      actions.append(taskButton("Delete", task, () => {
        if (!confirm(`Delete the media task “${task.title}” and its saved magnet links?`)) return;
        run(async () => {
          await api("tasks/" + task.id, {method: "DELETE"});
          return "Task deleted.";
        }, "Deleting task…");
      }));
      row.append(info, actions);
      list.append(row);
    }
  }

  function startEditing(task) {
    editingId = task.id;
    editForm.elements.title.value = task.title;
    editForm.elements.category.value = task.category;
    editForm.elements.description.value = task.description;
    editForm.elements.magnet_links.value = task.magnet_links.join("\n");
    feedback(editMessage);
    editDialog.showModal();
    editForm.elements.title.focus();
  }

  function readTaskDetails(fields, status) {
    const title = fields.title.value.trim();
    if (!title) {
      feedback(status, "Enter a task title.", true);
      fields.title.focus();
      return;
    }
    return {
      title,
      category: fields.category.value,
      description: fields.description.value,
      magnet_links: fields.magnet_links.value.split("\n").map(link => link.trim()).filter(Boolean)
    };
  }

  async function run(action, progress, status = message) {
    if (busy) return;
    busy = true;
    const controls = [...form.elements, ...editForm.elements, refresh, ...list.querySelectorAll("button")];
    controls.forEach(control => control.disabled = true);
    feedback(status, progress);
    let result = "";
    try {
      result = action ? await action() : "";
      const tasks = await load();
      render(tasks);
      feedback(message, result || (tasks.length ? "" : "No media tasks yet."));
    } catch (error) {
      try { render(await load()); } catch { /* Keep the last saved list visible. */ }
      feedback(editDialog.open ? status : message, [result, error.message].filter(Boolean).join(" "), true);
    } finally {
      busy = false;
      controls.forEach(control => control.disabled = false);
    }
  }

  form.onsubmit = event => {
    event.preventDefault();
    const details = readTaskDetails(form.elements, message);
    if (!details) return;
    const payload = JSON.stringify(details);
    if (draft?.payload !== payload) {
      // getRandomValues also works on a local network served over HTTP.
      const bytes = crypto.getRandomValues(new Uint8Array(16));
      bytes[6] = (bytes[6] & 15) | 64;
      bytes[8] = (bytes[8] & 63) | 128;
      const hex = Array.from(bytes, b => b.toString(16).padStart(2, "0")).join("");
      const request_id = [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join("-");
      draft = {payload, request_id};
    }
    run(async () => {
      await api("tasks", {method: "POST", body: {...details, request_id: draft.request_id}});
      form.elements.title.value = "";
      form.elements.description.value = "";
      form.elements.magnet_links.value = "";
      draft = null;
      return "Task added.";
    }, "Saving task…");
  };

  editForm.onsubmit = event => {
    event.preventDefault();
    const details = readTaskDetails(editForm.elements, editMessage);
    if (!details) return;
    run(async () => {
      await api("tasks/" + editingId, {method: "PUT", body: details});
      editDialog.close();
      return "Task updated.";
    }, "Saving task…", editMessage);
  };
  document.querySelector("#cancel-task-edit").onclick = () => editDialog.close();
  editDialog.oncancel = event => {
    if (busy) event.preventDefault();
  };
  refresh.onclick = () => run(null, "Loading tasks…");
  refresh.click();
})();
