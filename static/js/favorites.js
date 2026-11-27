document.addEventListener("click", async (event) => {
  const button = event.target.closest(".project-fav-icon");
  if (!button || button.disabled) return;
  event.preventDefault();
  button.disabled = true;
  try {
    const response = await fetch(`/projects/${button.dataset.projectId}/toggle-favorite/`, {
      method: "POST",
      headers: {"X-CSRFToken": window.getCookie("csrftoken")},
    });
    if (response.redirected) {
      window.location.assign(response.url);
      return;
    }
    const data = await response.json();
    if (!response.ok) throw new Error(data.message || "Не удалось обновить избранное.");
    if (document.body.dataset.page === "favorites" && !data.favorited) {
      window.location.reload();
      return;
    }
    button.classList.toggle("favorite", data.favorited);
    button.classList.toggle("not-favorite", !data.favorited);
    button.setAttribute("aria-pressed", String(data.favorited));
  } catch (error) {
    window.toast(error.message, {type: "error"});
  } finally {
    button.disabled = false;
  }
});
