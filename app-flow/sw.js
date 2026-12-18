const cacheName = 'skitsebraet-flow-15';
const scope = new URL(self.registration.scope);
const files = new Map([
    ['./', /^(text\/html|application\/xhtml\+xml)$/i],
    ['./install.js?v=5', /^(text|application)\/(javascript|ecmascript)$/i],
    ['./manifest.webmanifest', /^application\/(manifest\+json|json)$/i],
    ['./icon-192.png', /^image\/png$/i],
    ['./icon-512.png', /^image\/png$/i],
    ['./icon-512-maskable.png', /^image\/png$/i]
].map(([path, type]) => [new URL(path, scope).href, type]));

async function verified(url, response) {
    const type = response.headers.get('Content-Type')?.split(';')[0].trim();
    if (!response.ok || response.redirected || new URL(response.url, scope).origin !== scope.origin ||
        response.url !== url || !files.get(url)?.test(type || '')) return false;

    const path = new URL(url).pathname;
    if (url === scope.href) {
        const html = await response.clone().text();
        return html.includes('id="viewportCanvas"') && html.includes('id="skitseData"') &&
            html.includes('name="skitsebraet-shell" content="' + cacheName + '"');
    }
    if (path.endsWith('.webmanifest')) {
        const manifest = await response.clone().json();
        return manifest?.name === 'SkitseBræt' && manifest.start_url === './' && manifest.scope === './';
    }
    if (path.endsWith('.png')) {
        const png = new Uint8Array(await response.clone().arrayBuffer());
        return [137, 80, 78, 71, 13, 10, 26, 10].every((byte, i) => png[i] === byte);
    }
    await response.clone().arrayBuffer();
    return true;
}

self.addEventListener('install', event => {
    event.waitUntil((async () => {
        // Fetch and validate the whole shell before creating its cache.
        const responses = [];
        for (const url of files.keys()) {
            const response = await fetch(url, { cache: 'reload' });
            if (!await verified(url, response)) throw new Error('Ugyldig app-ressource: ' + new URL(url).pathname);
            responses.push([url, response]);
        }
        const cache = await caches.open(cacheName);
        const written = [];
        try {
            for (const [url, response] of responses) {
                await cache.put(url, response);
                written.push(url);
            }
        } catch (error) {
            for (const url of written) await cache.delete(url);
            throw error;
        }
        await self.skipWaiting();
    })());
});

self.addEventListener('activate', event => {
    event.waitUntil((async () => {
        await self.clients.claim();
        for (const key of await caches.keys()) {
            if (!key.startsWith('skitsebraet-flow-') || key === cacheName) continue;
            const old = await caches.open(key);
            const requests = await old.keys();
            for (const request of requests) {
                if (files.has(request.url) || [2,3,4].some(v => request.url === new URL('./install.js?v=' + v, scope).href)) await old.delete(request);
            }
            if (!(await old.keys()).length) await caches.delete(key);
        }
    })());
});

self.addEventListener('message', event => {
    const type = event.data?.type;
    if (type === 'offline-readiness' || type === 'skitsebraet-shell-version') {
        event.source?.postMessage({ type, version: cacheName });
    }
});

self.addEventListener('fetch', event => {
    const { request } = event;
    const url = new URL(request.url);
    if (request.method !== 'GET' || url.origin !== scope.origin) return;

    if (request.mode === 'navigate') {
        if (url.pathname !== scope.pathname && url.pathname !== new URL('index.html', scope).pathname) return;
        event.respondWith((async () => {
            try {
                const response = await fetch(request, { cache: 'no-store' });
                // Keep login, redirects and authorization visible to the browser.
                if (response.status < 500) return response;
            } catch {
                // Use the last completely installed shell if the network is unavailable.
            }
            return await (await caches.open(cacheName)).match(scope.href) || Response.error();
        })());
    } else if (files.has(url.href)) {
        event.respondWith((async () => {
            const cached = await (await caches.open(cacheName)).match(request);
            return cached || fetch(request);
        })());
    }
});
