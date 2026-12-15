const notificationList = document.querySelector("#notifications-list");
const notificationMessage = document.querySelector("#notifications-message");

async function loadNotifications() {
  notificationMessage.textContent = "Loading notifications…";
  notificationMessage.classList.remove("error");
  notificationList.replaceChildren();
  try {
    const response = await JobPulse.api("/api/v1/notifications?limit=100");
    if (!response.notifications.length) {
      notificationMessage.textContent = "No notifications yet.";
      return;
    }
    notificationMessage.textContent = "";
    for (const item of response.notifications) {
      const card = document.createElement("article");
      card.className = `notification-card${item.is_read ? "" : " unread"}`;
      const title = document.createElement("h2");
      title.textContent = item.title;
      const text = document.createElement("p");
      text.textContent = item.message;
      const date = document.createElement("small");
      date.textContent = new Date(item.created_at).toLocaleString();
      card.append(title, text, date);
      if (!item.is_read) {
        const markRead = document.createElement("button");
        markRead.type = "button";
        markRead.className = "button-secondary";
        markRead.textContent = "Mark as read";
        markRead.addEventListener("click", async () => {
          markRead.disabled = true;
          try {
            await JobPulse.api(`/api/v1/notifications/${item.id}/read`, {
              method: "PATCH",
            });
            await loadNotifications();
          } catch (error) {
            notificationMessage.textContent = error.message;
            notificationMessage.classList.add("error");
            markRead.disabled = false;
          }
        });
        card.append(markRead);
      }
      notificationList.append(card);
    }
  } catch (error) {
    notificationMessage.textContent = error.message;
    notificationMessage.classList.add("error");
  }
}

document.querySelector("#signout-button").addEventListener("click", JobPulse.signOut);
loadNotifications();
