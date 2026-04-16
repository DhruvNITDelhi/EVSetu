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

function App() {
  const [filters, setFilters] = useState(defaultSearch);
  const [searchResult, setSearchResult] = useState({ results: [], cached: false });
  const [selectedQuote, setSelectedQuote] = useState(null);
  const [session, setSession] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    handleSearch();
    loadHistory(defaultSearch.user_id);
  }, []);

  async function handleSearch() {
    try {
      setLoading(true);
      setError("");
      const result = await searchChargers(filters);
      setSearchResult(result);
    } catch (searchError) {
      setError(searchError.message);
    } finally {
      setLoading(false);
    }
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
        </div>
        <div className="status-card">
          <span className="status-pill">{searchResult.cached ? "Cache hit" : "Live search"}</span>
          <strong>{searchResult.results.length}</strong>
          <span>chargers in the current radius</span>
        </div>
      </section>

      <section className="workspace-grid">
        <div className="panel">
          <div className="panel-header">
            <h2>Discover</h2>
            <button className="ghost-button" onClick={handleSearch} disabled={loading}>
              Refresh
            </button>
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

          <div className="result-list">
            {searchResult.results.map((charger) => (
              <article className="charger-card" key={charger.id}>
                <div className="card-topline">
                  <span>{charger.provider_name}</span>
                  <span>{charger.availability_status}</span>
                </div>
                <h3>{charger.name}</h3>
                <p>{charger.address}</p>
                <div className="metrics-row">
                  <strong>Rs {charger.price_per_kwh}/kWh</strong>
                  <span>{charger.distance_km} km away</span>
                  <span>{charger.power_kw} kW</span>
                </div>
                <div className="chip-row">
                  {charger.connector_types.map((connector) => (
                    <span className="chip" key={connector}>
                      {connector}
                    </span>
                  ))}
                </div>
                <button
                  className="primary-button"
                  onClick={() => handleSelect(charger.id)}
                  disabled={loading || charger.availability_status !== "AVAILABLE"}
                >
                  Select charger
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

