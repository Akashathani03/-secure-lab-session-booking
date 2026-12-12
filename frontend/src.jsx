import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

async function request(path, options) {
  const response = await fetch(path, options);
  const data = await response.json().catch(() => null);
  if (!response.ok || !data) {
    const message = typeof data?.detail === "string" ? data.detail : "The booking API could not complete the request.";
    throw new Error(message);
  }
  return data;
}

function App() {
  const [slots, setSlots] = useState([]);
  const [selected, setSelected] = useState("");
  const [usn, setUsn] = useState("");
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState(null);
  const [loadError, setLoadError] = useState("");

  async function loadSlots() {
    try {
      const data = await request("/api/slots");
      setSlots(data.slots);
      setLoadError("");
      setSelected(current => data.slots.some(slot => slot.id === current && slot.available) ? current : "");
    } catch (error) {
      setLoadError(error.message);
    }
  }

  useEffect(() => { loadSlots(); }, []);

  async function book(event) {
    event.preventDefault();
    setBusy(true);
    setStatus(null);
    try {
      const data = await request("/api/book", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ usn: usn.trim(), slot: selected })
      });
      setStatus({ kind: "success", message: data.message });
    } catch (error) {
      setStatus({ kind: "error", message: error.message });
    } finally {
      await loadSlots();
      setBusy(false);
    }
  }

  return (
    <main>
      <header>
        <p className="course">BMSCE / CNS AAT 1</p>
        <h1>Lab Session Booking</h1>
        <p>Choose a session and enter your USN to reserve it.</p>
      </header>
      <form onSubmit={book}>
        <fieldset disabled={busy}>
          <legend>Available sessions</legend>
          {slots.length === 0 && !loadError && <p>Loading sessions…</p>}
          {slots.map(slot => (
            <label className="slot" key={slot.id}>
              <input type="radio" name="slot" disabled={!slot.available} checked={selected === slot.id}
                onChange={() => setSelected(slot.id)} />
              <span>{slot.time}</span>
              <small>{slot.available ? "Available" : "Booked"}</small>
            </label>
          ))}
          {loadError && <p className="error" role="alert">{loadError}</p>}
          <button type="button" className="refresh" onClick={loadSlots}>Refresh sessions</button>
        </fieldset>
        <label className="usn" htmlFor="usn">Student USN</label>
        <input id="usn" value={usn} placeholder="1BM24AI010" required pattern="[A-Za-z0-9]{5,20}"
          maxLength={20} onChange={event => setUsn(event.target.value.toUpperCase())} />
        <button className="reserve" disabled={busy || !selected}>{busy ? "Booking…" : "Reserve session"}</button>
        {status && <p className={status.kind} role="status">{status.message}</p>}
      </form>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
