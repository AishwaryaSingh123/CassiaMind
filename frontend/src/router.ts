/**
 * TECHNICAL: Client-side hash router supporting dynamic route subscriptions, fallback redirection,
 * and push navigation without full page reloads.
 *
 * PLAIN ENGLISH: Manages changing pages in the app using the URL hash (e.g. #/dashboard) so
 * the page updates smoothly without reloading.
 */

type RouteCallback = (path: string) => void;

const VALID_ROUTES = [
  '/dashboard',
  '/auth',
  '/game-review',
  '/analysis-board',
  '/live-game',
  '/sparring',
  '/room',
  '/profile',
  '/blindfold',
  '/index'
];

const DEFAULT_ROUTE = '/dashboard';
const listeners: Set<RouteCallback> = new Set();

/**
 * TECHNICAL: Returns the normalized current route path derived from window.location.hash.
 * PLAIN ENGLISH: Gets the name of the current screen you are looking at.
 */
export function getCurrentRoute(): string {
  const hash = window.location.hash.replace(/^#/, '');
  if (!hash || !VALID_ROUTES.includes(hash)) {
    return DEFAULT_ROUTE;
  }
  return hash;
}

/**
 * TECHNICAL: Updates window.location.hash and triggers all registered route callbacks.
 * PLAIN ENGLISH: Changes the screen to a new page name.
 */
export function navigate(path: string): void {
  const targetPath = VALID_ROUTES.includes(path) ? path : DEFAULT_ROUTE;
  window.location.hash = targetPath;
  notifyListeners(targetPath);
}

/**
 * TECHNICAL: Registers a callback function to be called when the route changes.
 * PLAIN ENGLISH: Lets components listen for when the page changes.
 */
export function onRouteChange(callback: RouteCallback): void {
  listeners.add(callback);
}

function notifyListeners(path: string): void {
  listeners.forEach((callback) => callback(path));
}

// Initialise hash change event listener
window.addEventListener('hashchange', () => {
  const route = getCurrentRoute();
  notifyListeners(route);
});
