const BASE = "/pain-to-proof/";

/** Build an internal URL that works under the site's base path. */
export function withBase(path: string): string {
  return BASE + path.replace(/^\/+/, "");
}
