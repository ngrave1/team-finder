async function projectAction(button, action) {
  button.disabled = true;
  try {
    const projectId = button.dataset.project || button.dataset.id;
    const response = await fetch(`/projects/${projectId}/${action}/`, {
      method: "POST",
      headers: {"X-CSRFToken": window.getCookie("csrftoken")},
    });
    if (response.redirected) {
      window.location.assign(response.url);
      return;
    }
    const data = await response.json();
    if (!response.ok) throw new Error(data.message || "Не удалось выполнить действие.");
    window.location.reload();
  } catch (error) {
    window.toast(error.message, {type: "error"});
    button.disabled = false;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const complete = document.getElementById("complete-project-btn");
  const participate = document.getElementById("participate-btn");
  if (complete) complete.addEventListener("click", () => projectAction(complete, "complete"));
  if (participate) {
    participate.addEventListener("click", () => projectAction(participate, "toggle-participate"));
  }
});
