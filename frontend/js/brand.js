// Nhận diện CapitalFlow AI: logo và avatar chữ cái. Vẽ bằng DOM, không dùng innerHTML, không inline style (CSP).
// Logo là thiết kế riêng: chữ C mở (dòng tiền khép vòng) với mũi tên vàng đi lên thoát ra khỏi vòng.
// Cùng hình với frontend/favicon.svg: sửa một nơi thì sửa cả nơi kia.

const SVG = "http://www.w3.org/2000/svg";
const svg = (tag, attrs) => {
  const el = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  return el;
};

export const BRAND = { green: "#00843D", deep: "#006B31", gold: "#F2B84B", white: "#FFFFFF" };

// Ô vuông bo 10/40, hai lớp xanh tách bằng đường chéo; chữ C trắng mở bên phải; mũi tên vàng đi lên.
export function logo() {
  const s = svg("svg", { viewBox: "0 0 40 40", width: 40, height: 40, "aria-hidden": "true", focusable: "false", class: "brand-logo" });
  const line = { fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" };
  s.append(
    svg("rect", { width: 40, height: 40, rx: 10, fill: BRAND.deep }),
    svg("path", { d: "M0 10A10 10 0 0 1 10 0H30A10 10 0 0 1 40 10V15L0 30Z", fill: BRAND.green }),
    svg("path", { d: "M26.31 10.99A11 11 0 1 0 26.31 29.01", stroke: BRAND.white, "stroke-width": 3.4, ...line }),
    svg("path", { d: "M14 24L18.5 19.5L22 23L30.5 14.5", stroke: BRAND.gold, "stroke-width": 3, ...line }),
    svg("path", { d: "M26 14.5H30.5V19", stroke: BRAND.gold, "stroke-width": 3, ...line }),
  );
  return s;
}

const PALETTE_SIZE = 8;
const SIZES = { sm: 24, md: 32, lg: 40, xl: 56 };

// "Trần Thị Thử" → "TT": chữ đầu của họ và của tên (từ cuối). Một từ → một chữ. Địa chỉ thư → phần trước @.
export function initials(name) {
  let s = String(name ?? "").normalize("NFC").trim();
  if (s.includes("@")) s = s.split("@")[0].replace(/[._\-+]+/g, " ");
  const words = s.split(/\s+/).map((w) => w.replace(/^[^\p{L}\p{N}]+/u, "")).filter(Boolean);
  if (!words.length) return "?";
  const first = (w) => Array.from(w)[0].toLocaleUpperCase("vi");
  return words.length === 1 ? first(words[0]) : first(words[0]) + first(words[words.length - 1]);
}

// Màu ổn định theo tên: băm FNV-1a trên chuỗi đã chuẩn hóa, cùng tên luôn ra cùng màu.
export function avatarTone(name) {
  const s = String(name ?? "").normalize("NFC").trim().toLocaleLowerCase("vi");
  let x = 0x811c9dc5;
  for (const ch of s) { x ^= ch.codePointAt(0); x = Math.imul(x, 0x01000193) >>> 0; }
  return (x % PALETTE_SIZE) + 1;
}

// size: "sm" (24 px), "md" (32 px, mặc định), "lg" (40 px), "xl" (56 px) hoặc một số px (lấy cỡ gần nhất).
export function avatar(name, { size = "md" } = {}) {
  let key = size;
  if (typeof size === "number") key = Object.entries(SIZES).reduce((best, [k, v]) => (Math.abs(v - size) < Math.abs(SIZES[best] - size) ? k : best), "md");
  if (!(key in SIZES)) key = "md";
  const el = document.createElement("span");
  el.className = `avatar avatar--${key} avatar--tone-${avatarTone(name)}`;
  el.setAttribute("aria-hidden", "true");
  el.textContent = initials(name);
  return el;
}
