import { useState, type FormEvent } from "react";
import { api, type Me } from "../api";

export default function LoginPage({ onLogin }: { onLogin: (me: Me) => void }) {
  const [phone, setPhone] = useState("+996");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const me = await api.login(phone, password);
      await api.csrf(); // после входа Django меняет CSRF-токен
      onLogin(me);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ошибка входа");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="login" onSubmit={submit}>
      <h1>MiniHotel</h1>
      <label>
        Телефон
        <input value={phone} onChange={(e) => setPhone(e.target.value)} inputMode="tel" autoComplete="username" />
      </label>
      <label>
        Пароль
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
      </label>
      {error && <p className="error">{error}</p>}
      <button disabled={busy}>{busy ? "Вход…" : "Войти"}</button>
    </form>
  );
}
