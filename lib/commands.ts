/** Commands surfaced in the command palette. */

// Contextual categories come first so the relevant actions sit at the top.
export const CATEGORY_ORDER = ["Campaign", "Post", "Filter", "Palette", "Poller", "Navigate", "Appearance", "System"];

export interface Command {
  id: string;
  title: string;
  category: string;
  run: () => void;
  key?: string;
  description?: string;
  search?: string;
}

export function categoryRank(category: string): number {
  const i = CATEGORY_ORDER.indexOf(category);
  return i < 0 ? CATEGORY_ORDER.length : i;
}

export const ICONS = {
  dot: "●",
  ring: "○",
  up: "▲",
  down: "▼",
  flat: "■",
  diamond: "◆",
  half: "◐",
  check: "✓",
} as const;
