/** The primary navigation model, shared by the header and its mobile menu. */
export interface NavItem {
  to: string;
  label: string;
  /** When true, only matches the exact path (e.g. Home). */
  end?: boolean;
}

export const NAV_ITEMS: NavItem[] = [
  { to: "/", label: "Home", end: true },
  { to: "/diagnose", label: "Diagnose" },
  { to: "/how-it-works", label: "How it works" },
  { to: "/passport", label: "Passport" },
];
