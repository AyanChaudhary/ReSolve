export const workspaceLinks = [
  ["/today", "Today", "◷"],
  ["/reviews", "Review queue", "↻"],
  ["/mastery/practice", "Practice", "◇"],
  ["/settings/connections", "Settings", "⚙"],
] as const;

export function workspaceArea(path: string) {
  return path.startsWith("/review") ? "/reviews" : path;
}
