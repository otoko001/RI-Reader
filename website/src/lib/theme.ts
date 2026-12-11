// One theme setting shared by the landing page, chapter list and reader.
export const THEMES = [
  { id: "ink", label: "Ink wash" },
  { id: "parch", label: "Parchment" },
  { id: "grim", label: "Jade grimoire" },
  { id: "gold", label: "Golden dusk" },
  { id: "eink", label: "E-ink" },
];
export const DEFAULT_THEME = "parch";
export const THEME_KEY = "ri-theme";

export function isTheme(id: unknown): id is string {
  return THEMES.some((t) => t.id === id);
}

export function getSavedTheme(): string {
  try {
    const s = localStorage.getItem(THEME_KEY);
    if (isTheme(s)) return s;
  } catch {}
  return DEFAULT_THEME;
}

export function setTheme(id: string) {
  const theme = isTheme(id) ? id : DEFAULT_THEME;
  document.documentElement.setAttribute("data-theme", theme);
  try {
    localStorage.setItem(THEME_KEY, theme);
  } catch {}
}
