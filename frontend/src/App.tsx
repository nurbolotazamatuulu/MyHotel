import { useEffect, useState } from "react";
import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import { api, ApiError, type Me } from "./api";
import LoginPage from "./pages/LoginPage";
import InventoryPage from "./pages/InventoryPage";

export default function App() {
  const [me, setMe] = useState<Me | null | undefined>(undefined);

  useEffect(() => {
    api
      .csrf()
      .then(() => api.me())
      .then(setMe)
      .catch((e) => (e instanceof ApiError && e.status === 403 ? setMe(null) : setMe(null)));
  }, []);

  if (me === undefined) return <div className="center">Загрузка…</div>;
  if (me === null) return <LoginPage onLogin={setMe} />;

  const membership =
    me.memberships.find((m) => String(m.property_id) === localStorage.getItem("propertyId")) ?? me.memberships[0];

  const logout = async () => {
    await api.logout();
    localStorage.removeItem("propertyId");
    await api.csrf();
    setMe(null);
  };

  if (!membership) {
    return (
      <div className="center">
        <p>У вас нет доступа ни к одному отелю. Обратитесь к владельцу.</p>
        <button onClick={logout}>Выйти</button>
      </div>
    );
  }

  return (
    <div className="layout">
      <header className="topbar">
        <strong>{membership.property_name}</strong>
        <nav>
          <NavLink to="/inventory">Номерной фонд</NavLink>
        </nav>
        <span className="who">
          {me.name} · {membership.role_display}
        </span>
        <button className="link" onClick={logout}>
          Выйти
        </button>
      </header>
      <main>
        <Routes>
          <Route path="/inventory" element={<InventoryPage />} />
          <Route path="*" element={<Navigate to="/inventory" replace />} />
        </Routes>
      </main>
    </div>
  );
}
