const dialog = document.querySelector("#booking-dialog");
const form = document.querySelector("#booking-form");
const errorMessage = document.querySelector("#form-error");
const bookingList = document.querySelector("#booking-list");
const planCount = document.querySelector("#plan-count");
const toast = document.querySelector("#toast");
let toastTimer;

function updateStatusTime() {
  const now = new Date();
  const time = document.querySelector("#status-time");
  time.dateTime = now.toISOString();
  time.textContent = new Intl.DateTimeFormat(undefined, {
    hour: "numeric",
    minute: "2-digit"
  }).format(now);
}

function localDateTimeValue(date) {
  const offset = date.getTimezoneOffset() * 60_000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 16);
}

function openBooking(service = "Ride") {
  form.elements.service.value = service;
  const soon = new Date(Date.now() + 30 * 60_000);
  form.elements.scheduled_for.min = localDateTimeValue(new Date());
  form.elements.scheduled_for.value = localDateTimeValue(soon);
  errorMessage.textContent = "";
  dialog.showModal();
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
}

function formatDate(value) {
  const date = new Date(value);
  return new Intl.DateTimeFormat(undefined, {
    weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit"
  }).format(date);
}

function renderBookings(bookings) {
  planCount.textContent = String(bookings.length);
  if (!bookings.length) {
    bookingList.innerHTML = '<p class="empty-state">Your scheduled rides will show up here.</p>';
    return;
  }
  bookingList.replaceChildren(...bookings.map((booking) => {
    const card = document.createElement("article");
    card.className = "booking-card";
    const meta = document.createElement("div");
    meta.className = "booking-meta";
    const service = document.createElement("span");
    service.textContent = booking.service;
    const time = document.createElement("span");
    time.textContent = formatDate(booking.scheduled_for);
    const route = document.createElement("p");
    route.className = "booking-route";
    route.textContent = `${booking.pickup} → ${booking.destination}`;
    const date = document.createElement("div");
    date.className = "booking-time";
    date.textContent = "Scheduled";
    meta.append(service, time);
    card.append(meta, route, date);
    return card;
  }));
}

async function loadBookings() {
  const response = await fetch("/api/bookings");
  if (!response.ok) throw new Error("Could not load your plans.");
  const data = await response.json();
  renderBookings(data.bookings);
}

document.querySelector("#schedule-button").addEventListener("click", () => openBooking());
document.querySelector("#request-ride").addEventListener("click", () => openBooking());
document.querySelector("#close-dialog").addEventListener("click", () => dialog.close());
document.querySelector("#see-plans").addEventListener("click", () => {
  document.querySelector("#plans-section").scrollIntoView({ behavior: "smooth" });
});
document.querySelector("#pay-button").addEventListener("click", () => showToast("Payment options are coming soon."));
updateStatusTime();
setInterval(updateStatusTime, 30_000);

document.querySelectorAll(".service-tile, .promo-card").forEach((button) => {
  button.addEventListener("click", () => openBooking(button.dataset.service));
});

document.querySelector("#service-search").addEventListener("input", (event) => {
  const query = event.target.value.trim().toLowerCase();
  document.querySelectorAll(".service-tile").forEach((tile) => {
    tile.classList.toggle("hidden", !tile.textContent.toLowerCase().includes(query));
  });
});

document.querySelectorAll(".nav-item").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".nav-item").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    if (button.dataset.target === "activity") {
      document.querySelector("#plans-section").scrollIntoView({ behavior: "smooth" });
    } else if (button.dataset.target !== "home") {
      showToast(`${button.textContent.trim()} is coming soon.`);
    }
  });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorMessage.textContent = "";
  const values = Object.fromEntries(new FormData(form).entries());
  try {
    const response = await fetch("/api/bookings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(values)
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not save your plan.");
    dialog.close();
    form.elements.destination.value = "";
    await loadBookings();
    showToast("Your ride has been added to My plans.");
  } catch (error) {
    errorMessage.textContent = error.message || "Could not save your plan.";
  }
});

loadBookings().catch(() => showToast("Plans could not be loaded. Please refresh and try again."));
