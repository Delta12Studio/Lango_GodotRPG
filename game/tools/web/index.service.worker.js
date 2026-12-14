// Retired service worker for The Legend of Kiana web build.
//
// One deploy (Dec 2026) shipped Godot's PWA service worker. It serves the page
// cache-first, so browsers that installed it kept loading that old build (a black
// screen in Firefox) until the worker was unregistered by hand.
//
// Browsers re-check this URL on every visit. This file must stay deployed at this
// path for good: a 404 here leaves the old worker in place. When a browser sees
// this version it installs it straight away, deletes the game's caches, removes the
// worker, and reloads open game tabs so they get the current build from the network.
// It has no fetch handler, so it never serves anything itself.
const CACHE_PREFIX = 'The Legend of Ki';

self.addEventListener('install', () => self.skipWaiting());

self.addEventListener('activate', (event) => {
	event.waitUntil((async () => {
		const keys = await caches.keys();
		await Promise.all(keys.filter((k) => k.startsWith(CACHE_PREFIX)).map((k) => caches.delete(k)));
		await self.registration.unregister();
		const tabs = await self.clients.matchAll({ type: 'window' });
		for (const tab of tabs) {
			// Each tab reloads once; the worker is gone by then, so this cannot loop.
			tab.navigate(tab.url).catch(() => {});
		}
	})());
});
