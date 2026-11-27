// Which big functions an account sees in the top bar (from /api/auth/me): the admin all six; a class account
// (Account page) Management plus Translate when it may read and Slide when it may view slides; a viewer Management.
export const AREAS = ["management", "translate", "slide", "pipeline", "terminology", "account"];

export function areasFor(user) {
  if (user?.kind === "admin") return [...AREAS];
  if (user?.kind === "class") return ["management", ...(user.learn ? ["translate"] : []), ...(user.lecture ? ["slide"] : [])];
  return ["management"];
}

/** Where to land after logging in: the function used last time (`saved`) when still allowed; a class account
 * otherwise goes straight to what it is there for (Translate, else Slide). */
export function startArea(user, saved) {
  const areas = areasFor(user);
  if (saved && areas.includes(saved)) return saved;
  if (user?.kind === "class") return areas.find((a) => a !== "management") || "management";
  return "management";
}
