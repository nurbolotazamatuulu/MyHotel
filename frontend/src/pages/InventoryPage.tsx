import { useEffect, useState } from "react";
import { api, formatMoney, type Inventory, type RatePlan } from "../api";

export default function InventoryPage() {
  const [data, setData] = useState<Inventory | null>(null);
  const [error, setError] = useState("");

  const load = () => api.inventory().then(setData).catch((e) => setError(e.message));
  useEffect(() => {
    load();
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!data) return <p>Загрузка…</p>;

  const canEditPrices = data.role === "owner";

  return (
    <div>
      <h2>Номерной фонд</h2>
      <p className="muted">
        {data.totals.rooms} единицы, {data.totals.places} мест. Двуспальная кровать — 2 места.
      </p>
      {data.room_types.map((rt) => {
        const rooms = data.rooms.filter((r) => r.room_type === rt.id);
        const rates = data.rate_plans?.filter((p) => p.room_type === rt.id) ?? [];
        return (
          <section key={rt.id} className="card">
            <h3>
              {rt.name}
              {rt.allow_sharing && <span className="tag">подселение</span>}
            </h3>
            <p className="muted">{rt.description}</p>
            <table>
              <thead>
                <tr>
                  <th>Номер</th>
                  <th>Этаж</th>
                  <th>Кровати и места</th>
                  <th>Мест</th>
                  <th>Уборка</th>
                </tr>
              </thead>
              <tbody>
                {rooms.map((r) => (
                  <tr key={r.id}>
                    <td>{r.number}</td>
                    <td>{r.floor ?? "—"}</td>
                    <td>
                      {r.beds.map((b) => (
                        <div key={b.id}>
                          {b.bed_type_display}: {b.places.map((p) => p.label).join(", ")}
                        </div>
                      ))}
                    </td>
                    <td>{r.capacity}</td>
                    <td>{r.housekeeping_status_display}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {rates.length > 0 && (
              <div className="rates">
                {rates.map((rp) => (
                  <RateRow key={rp.id} rate={rp} editable={canEditPrices} onSaved={load} />
                ))}
              </div>
            )}
          </section>
        );
      })}
      {data.zones.length > 0 && (
        <section className="card">
          <h3>Общие зоны</h3>
          <p>{data.zones.map((z) => z.name).join(", ")}</p>
        </section>
      )}
    </div>
  );
}

function RateRow({ rate, editable, onSaved }: { rate: RatePlan; editable: boolean; onSaved: () => void }) {
  const [editing, setEditing] = useState(false);
  const [price, setPrice] = useState(String(rate.price / 100));
  const [pair, setPair] = useState(rate.pair_price === null ? "" : String(rate.pair_price / 100));
  const [error, setError] = useState("");

  const save = async () => {
    setError("");
    try {
      const patch: { price: number; pair_price?: number | null } = { price: Math.round(Number(price) * 100) };
      if (rate.price_mode === "per_place") patch.pair_price = pair === "" ? null : Math.round(Number(pair) * 100);
      await api.updateRate(rate.id, patch);
      setEditing(false);
      onSaved();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Ошибка");
    }
  };

  const unit = rate.price_mode === "per_unit" ? "за номер/ночь" : "с человека/ночь";

  if (!editing) {
    return (
      <div className="rate">
        <span>{rate.price_mode_display}:</span>{" "}
        <strong>
          {formatMoney(rate.price, rate.currency)} {unit}
        </strong>
        {rate.pair_price !== null && (
          <span className="muted"> · пара на двуспальной: {formatMoney(rate.pair_price, rate.currency)} с человека</span>
        )}
        {editable && (
          <button className="link" onClick={() => setEditing(true)}>
            изменить
          </button>
        )}
      </div>
    );
  }

  return (
    <div className="rate">
      <span>{rate.price_mode_display}:</span>
      <input type="number" min={0} value={price} onChange={(e) => setPrice(e.target.value)} /> {unit}
      {rate.price_mode === "per_place" && (
        <>
          {" "}
          пара: <input type="number" min={0} value={pair} onChange={(e) => setPair(e.target.value)} />
        </>
      )}
      <button onClick={save}>Сохранить</button>
      <button className="link" onClick={() => setEditing(false)}>
        отмена
      </button>
      {error && <span className="error"> {error}</span>}
    </div>
  );
}
