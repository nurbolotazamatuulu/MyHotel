export type Membership = {
  property_id: number;
  property_name: string;
  currency: string;
  role: "owner" | "admin" | "housekeeper" | "accountant";
  role_display: string;
};

export type Me = { id: number; name: string; phone: string; memberships: Membership[] };

export type Place = { id: number; label: string };
export type Bed = { id: number; label: string; bed_type: "single" | "double"; bed_type_display: string; places: Place[] };
export type Room = {
  id: number;
  number: string;
  floor: number | null;
  room_type: number;
  housekeeping_status: string;
  housekeeping_status_display: string;
  is_active: boolean;
  capacity: number;
  beds: Bed[];
};
export type RoomType = { id: number; name: string; description: string; allow_sharing: boolean };
export type RatePlan = {
  id: number;
  room_type: number;
  name: string;
  price_mode: "per_unit" | "per_place";
  price_mode_display: string;
  currency: string;
  price: number;
  pair_price: number | null;
};
export type Inventory = {
  property: { id: number; name: string; currency: string };
  role: Membership["role"];
  room_types: RoomType[];
  rooms: Room[];
  zones: { id: number; name: string }[];
  rate_plans?: RatePlan[];
  totals: { rooms: number; places: number };
};

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

function csrfToken(): string {
  return document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1] ?? "";
}

async function request<T>(method: string, url: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  const propertyId = localStorage.getItem("propertyId");
  if (propertyId) headers["X-Property-Id"] = propertyId;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (method !== "GET") headers["X-CSRFToken"] = csrfToken();
  const res = await fetch(url, {
    method,
    headers,
    credentials: "same-origin",
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, data.detail ?? `Ошибка ${res.status}`);
  return data as T;
}

export const api = {
  csrf: () => request<{ csrfToken: string }>("GET", "/api/auth/csrf/"),
  me: () => request<Me>("GET", "/api/auth/me/"),
  login: (phone: string, password: string) => request<Me>("POST", "/api/auth/login/", { phone, password }),
  logout: () => request<void>("POST", "/api/auth/logout/"),
  inventory: () => request<Inventory>("GET", "/api/inventory/"),
  updateRate: (id: number, patch: Partial<Pick<RatePlan, "price" | "pair_price">>) =>
    request<RatePlan>("PATCH", `/api/rate-plans/${id}/`, patch),
};

/** Деньги хранятся в тыйынах; на экране — сомы с разделителем тысяч. */
export function formatMoney(minor: number, currency = "KGS"): string {
  const whole = (minor / 100).toLocaleString("ru-RU", { maximumFractionDigits: 2 });
  return currency === "KGS" ? `${whole} сом` : `${whole} ${currency}`;
}
