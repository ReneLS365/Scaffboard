// Change the version when releasing a new application shell.
const cacheName = 'skitsebraet-shell-2';
const shell = new URL('./', self.registration.scope).href;

self.addEventListener('install', event => {
    event.waitUntil((async () => {
        const response = await fetch(shell, { cache: 'reload' });
        if (!response.ok || response.url !== shell ||
            !(await response.clone().text()).includes('id="viewportCanvas"')) {
            throw new Error('SkitseBræt kunne ikke klargøres til offlinebrug');
        }
        const cache = await caches.open(cacheName);
        await cache.put(shell, response);
    })());
});

self.addEventListener('activate', event => {
    event.waitUntil((async () => {
        for (const key of await caches.keys()) {
            if (key.startsWith('skitsebraet-shell-') && key !== cacheName) await caches.delete(key);
        }
        await self.clients.claim();
    })());
});

self.addEventListener('fetch', event => {
    const url = new URL(event.request.url);
    const home = new URL(shell);
    if (event.request.method !== 'GET' || event.request.mode !== 'navigate' ||
        url.origin !== home.origin || url.pathname !== home.pathname) return;

    event.respondWith((async () => {
        try {
            const response = await fetch(event.request);
            // Pass sign-in redirects and authorization errors through to Chrome.
            if (response.status < 500) {
                if (response.ok && response.url === shell &&
                    (await response.clone().text()).includes('id="viewportCanvas"')) {
                    const cache = await caches.open(cacheName);
                    await cache.put(shell, response.clone()).catch(() => {});
                }
                return response;
            }
        } catch {
            // The connection is unavailable. Use the last verified app shell.
        }
        return await (await caches.open(cacheName)).match(shell) || Response.error();
    })());
});
