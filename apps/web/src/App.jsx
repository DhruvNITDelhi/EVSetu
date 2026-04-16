import { useEffect, useState } from "react";
import {
  confirmBooking,
  getHistory,
  initBooking,
  searchChargers,
  selectCharger
} from "./api";

const defaultSearch = {
  user_id: "user-demo",
  latitude: 28.6139,
  longitude: 77.209,
  radius_km: 15,
  sort_by: "cheapest"
};

const fallbackLocationMessage =
  "Using the default Delhi search area because we could not read your live browser location.";

function formatLocationError(error) {
  if (!error) {
    return fallbackLocationMessage;
  }

  if (error.code === 1) {
    return "Location access was denied. You can allow it in the browser or type coordinates manually.";
  }

  if (error.code === 2) {
    return "Your browser could not determine the current location. You can retry or enter coordinates manually.";
  }

  if (error.code === 3) {
    return "Location lookup timed out. You can retry or use manual coordinates for now.";
  }

  return fallbackLocationMessage;
}

function App() {
  const [filters, setFilters] = useState(defaultSearch);
  const [searchResult, setSearchResult] = useState({ results: [], cached: false, sources: [] });
  const [selectedQuote, setSelectedQuote] = useState(null);
  const [session, setSession] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [locationStatus, setLocationStatus] = useState("idle");
  const [locationMessage, setLocationMessage] = useState(
    "Request live location to search around you instead of the default demo coordinates."
  );

  useEffect(() => {
    loadHistory(defaultSearch.user_id);
    requestCurrentLocation();
  }, []);

  async function handleSearch(overrideFilters = filters) {
    try {
      setLoading(true);
      setError("");
      const result = await searchChargers(overrideFilters);
      setSearchResult(result);
      setSelectedQuote(null);
    } catch (searchError) {
      setError(searchError.message);
    } finally {
      setLoading(false);
    }
  }

  function requestCurrentLocation() {
    if (!navigator.geolocation) {
      setLocationStatus("fallback");
      setLocationMessage(
        "This browser does not support geolocation. Enter coordinates manually or keep using the default search area."
      );
      handleSearch(defaultSearch);
      return;
    }

    setLocationStatus("requesting");
    setLocationMessage("Requesting your current browser location...");

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const nextFilters = {
          ...defaultSearch,
          latitude: Number(position.coords.latitude.toFixed(6)),
          longitude: Number(position.coords.longitude.toFixed(6))
        };

        setFilters(nextFilters);
        setLocationStatus("granted");
        setLocationMessage(
          `Using your current location: ${nextFilters.latitude}, ${nextFilters.longitude}`
        );
        handleSearch(nextFilters);
      },
      (locationError) => {
        setLocationStatus("fallback");
        setLocationMessage(formatLocationError(locationError));
        handleSearch(defaultSearch);
      },
      {
        enableHighAccuracy: true,
        timeout: 8000,
        maximumAge: 60000
      }
    );
  }

  async function handleSelect(chargerId) {
    try {
      setLoading(true);
      setError("");
      const result = await selectCharger({
        user_id: filters.user_id,
        charger_id: chargerId,
        estimated_units_kwh: 20
      });
      setSelectedQuote(result);
    } catch (selectError) {
      setError(selectError.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleInit() {
    if (!selectedQuote) {
      return;
    }
    try {
      setLoading(true);
      setError("");
      const result = await initBooking({
        user_id: filters.user_id,
        charger_id: selectedQuote.charger.id,
        estimated_units_kwh: selectedQuote.estimated_units_kwh
      });
      setSession(result.session);
      await loadHistory(filters.user_id);
    } catch (initError) {
      setError(initError.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleConfirm() {
    if (!session) {
      return;
    }
    try {
      setLoading(true);
      setError("");
      const result = await confirmBooking({
        session_id: session.session_id,
        payment_reference: `upi-demo-${Date.now()}`,
        payment_method: "upi_intent"
      });
      setSession(result.session);
      await loadHistory(filters.user_id);
    } catch (confirmError) {
      setError(confirmError.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadHistory(userId) {
    try {
      const result = await getHistory(userId);
      setHistory(result.items || []);
    } catch {
      setHistory([]);
    }
  }

  return (
    <div className="app-shell">
      <section className="hero-panel">
        <div className="hero-copy">
          <p className="eyebrow">Beckn-compatible EV charging aggregator</p>
          <h1>Find the right charger, book it fast, and keep the backend protocol-ready.</h1>
          <p className="hero-text">
            This MVP is intentionally list-first and price-aware. It helps us ship charger
            discovery and booking now while leaving room for real Beckn gateways, live maps,
            and provider callbacks next.
          </p>
          <div className="location-banner">
            <strong>
              {locationStatus === "granted" ? "Using live browser location" : "Location status"}
            </strong>
            <span>{locationMessage}</span>
          </div>
        </div>
        <div className="status-card">
          <span className="status-pill">{searchResult.cached ? "Cache hit" : "Live search"}</span>
          <strong>{searchResult.results.length}</strong>
          <span>chargers in the current radius</span>
          <p className="status-note">
            Discovery can now come from Open Charge Map, Google Places, and Mappls when their
            credentials are configured. Booking stays disabled for discovery-only stations.
          </p>
        </div>
      </section>

      <section className="workspace-grid">
        <div className="panel">
          <div className="panel-header">
            <h2>Discover</h2>
            <div className="action-row">
              <button className="ghost-button" onClick={requestCurrentLocation} disabled={loading}>
                Use my location
              </button>
              <button className="ghost-button" onClick={() => handleSearch()} disabled={loading}>
                Refresh
              </button>
            </div>
          </div>

          <div className="filter-grid">
            <label>
              Latitude
              <input
                type="number"
                step="0.0001"
                value={filters.latitude}
                onChange={(event) =>
                  setFilters((current) => ({
                    ...current,
                    latitude: Number(event.target.value)
                  }))
                }
              />
            </label>
            <label>
              Longitude
              <input
                type="number"
                step="0.0001"
                value={filters.longitude}
                onChange={(event) =>
                  setFilters((current) => ({
                    ...current,
                    longitude: Number(event.target.value)
                  }))
                }
              />
            </label>
            <label>
              Radius (km)
              <input
                type="number"
                min="1"
                value={filters.radius_km}
                onChange={(event) =>
                  setFilters((current) => ({
                    ...current,
                    radius_km: Number(event.target.value)
                  }))
                }
              />
            </label>
            <label>
              Sort by
              <select
                value={filters.sort_by}
                onChange={(event) =>
                  setFilters((current) => ({
                    ...current,
                    sort_by: event.target.value
                  }))
                }
              >
                <option value="cheapest">Cheapest</option>
                <option value="nearest">Nearest</option>
              </select>
            </label>
          </div>

          {error ? <p className="error-banner">{error}</p> : null}

          <div className="source-list">
            {searchResult.sources?.map((source) => (
              <div className="source-item" key={source.id}>
                <div>
                  <strong>{source.label}</strong>
                  <span>{source.category}</span>
                </div>
                <span className={`source-status source-status-${source.status.toLowerCase()}`}>
                  {source.status.replaceAll("_", " ")}
                </span>
                <p>{source.detail}</p>
              </div>
            ))}
          </div>

          {!searchResult.results.length && !loading ? (
            <div className="empty-state">
              <h3>No chargers found</h3>
              <p>
                If your coordinates are correct, this usually means no discovery source returned
                results in the current radius or no live provider credentials are configured yet.
              </p>
            </div>
          ) : null}

          <div className="result-list">
            {searchResult.results.map((charger) => (
              <article className="charger-card" key={charger.id}>
                <div className="card-topline">
                  <span>{charger.provider_name}</span>
                  <span>{charger.availability_status.replaceAll("_", " ")}</span>
                </div>
                <h3>{charger.name}</h3>
                <p>{charger.address}</p>
                <div className="metrics-row">
                  <strong>
                    {charger.price_per_kwh != null
                      ? `Rs ${charger.price_per_kwh}/kWh`
                      : charger.pricing_text || "Pricing unavailable"}
                  </strong>
                  <span>{charger.distance_km} km away</span>
                  <span>{charger.power_kw ? `${charger.power_kw} kW` : "Power unknown"}</span>
                </div>
                <div className="chip-row">
                  <span className={`chip chip-${charger.data_origin}`}>{charger.data_origin}</span>
                  <span
                    className={`chip ${
                      charger.booking_mode === "BOOKABLE" ? "chip-bookable" : "chip-discovery"
                    }`}
                  >
                    {charger.booking_mode === "BOOKABLE" ? "Bookable" : "Discovery only"}
                  </span>
                  <span className="chip chip-source">{charger.source_label}</span>
                  {charger.connector_types.map((connector) => (
                    <span className="chip" key={connector}>
                      {connector}
                    </span>
                  ))}
                </div>
                <button
                  className="primary-button"
                  onClick={() => handleSelect(charger.id)}
                  disabled={loading || charger.booking_mode !== "BOOKABLE"}
                >
                  {charger.booking_mode === "BOOKABLE" ? "Select charger" : "Discovery only"}
                </button>
              </article>
            ))}
          </div>
        </div>

        <div className="panel stack-panel">
          <div className="panel-header">
            <h2>Booking flow</h2>
            <span className="eyebrow">Select - Init - Confirm</span>
          </div>

          <div className="timeline-card">
            <h3>Quote</h3>
            {selectedQuote ? (
              <>
                <p>{selectedQuote.charger.name}</p>
                <p>
                  Estimated amount: <strong>Rs {selectedQuote.estimated_amount}</strong>
                </p>
                <button className="primary-button" onClick={handleInit} disabled={loading}>
                  Init booking
                </button>
              </>
            ) : (
              <p>Select a charger to generate a quote.</p>
            )}
          </div>

          <div className="timeline-card">
            <h3>Active session</h3>
            {session ? (
              <>
                <p>Session ID: {session.session_id}</p>
                <p>Status: {session.status}</p>
                <p>Amount: Rs {session.amount}</p>
                <p>Hold expires: {session.hold_expires_at || "n/a"}</p>
                <button
                  className="primary-button"
                  onClick={handleConfirm}
                  disabled={loading || session.status === "CONFIRMED"}
                >
                  Confirm and pay
                </button>
              </>
            ) : (
              <p>No active booking yet.</p>
            )}
          </div>

          <div className="timeline-card">
            <h3>Recent history</h3>
            <div className="history-list">
              {history.length ? (
                history.map((item) => (
                  <div className="history-item" key={item.session_id}>
                    <strong>{item.charger_id}</strong>
                    <span>{item.status}</span>
                    <span>Rs {item.amount}</span>
                  </div>
                ))
              ) : (
                <p>No past sessions yet.</p>
              )}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}

export default App;
