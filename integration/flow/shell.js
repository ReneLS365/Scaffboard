// Earlier workers pass network HTML through before the new cache is complete.
// Start only the document belonging to the controlling worker, at the same case URL.
window.shellReady = (async () => {
    const workers = navigator.serviceWorker;
    const controller = workers?.controller;
    if (controller) {
        const version = await new Promise(resolve => {
            const finish = value => {
                clearTimeout(timer);
                workers.removeEventListener('message', receive);
                resolve(value);
            };
            const receive = event => {
                if (event.source === controller && event.data?.type === 'skitsebraet-shell-version')
                    finish(event.data.version);
            };
            const timer = setTimeout(() => finish(null), 5000);
            workers.addEventListener('message', receive);
            controller.postMessage({type:'skitsebraet-shell-version'});
        });
        if (workers.controller !== controller) return location.reload();
        if (version !== document.querySelector('[name=skitsebraet-shell]').content) {
            if (!/^skitsebraet-(?:shell|flow)-\d+$/.test(version)) throw Error('Ukendt appversion');
            const registration = await workers.getRegistration();
            const cached = await caches.match(registration.scope, {cacheName:version});
            const html = await cached?.text();
            if (!html?.includes('name="skitsebraet-shell" content="' + version + '"'))
                throw Error('Mangler gemt appversion');
            // Wait for installation to finish before starting either editor.
            // A fast activation must not race the previous installer's listeners.
            try {
                await registration.update();
                const next = registration.installing || registration.waiting || registration.active;
                if (next && next !== controller) {
                    await new Promise(resolve => {
                        const done = () => {
                            if (!['activated','redundant'].includes(next.state)) return;
                            next.removeEventListener('statechange', done);
                            resolve();
                        };
                        next.addEventListener('statechange', done);
                        done();
                    });
                }
            } catch { /* Network interrupted. Use the complete cached page below. */ }
            if (document.readyState === 'loading')
                await new Promise(resolve => document.addEventListener('DOMContentLoaded', resolve, {once:true}));
            if (workers.controller !== controller) return location.reload();
            document.open();
            document.write(html);
            document.close();
            return false;
        }
    }
    const script = document.createElement('script');
    script.dataset.pwa = '';
    script.src = './install.js?v=5';
    document.head.append(script);
    return true;
})().catch(error => {
    console.error(error);
    document.getElementById('flowRoot').textContent = 'Appversionen kunne ikke åbnes. Prøv igen med forbindelse til serveren.';
    return false;
});
