const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {})
    },
    ...options
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Request failed." }));
    throw new Error(error.detail || "Request failed.");
  }

  return response.json();
}

export function searchChargers(payload) {
  return request("/api/v1/chargers/search", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function selectCharger(payload) {
  return request("/api/v1/bookings/select", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function initBooking(payload) {
  return request("/api/v1/bookings/init", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function confirmBooking(payload) {
  return request("/api/v1/bookings/confirm", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function getHistory(userId) {
  return request(`/api/v1/users/${userId}/history`);
}

