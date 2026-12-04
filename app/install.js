const installButton = document.getElementById('installApp');
let installPrompt;

window.addEventListener('beforeinstallprompt', event => {
    event.preventDefault();
    installPrompt = event;
    installButton.hidden = false;
});

installButton.addEventListener('click', async () => {
    const prompt = installPrompt;
    if (!prompt) return;
    installPrompt = undefined;
    installButton.disabled = true;
    try {
        await prompt.prompt();
    } catch (error) {
        console.warn("Chrome kunne ikke åbne installationsdialogen", error);
    } finally {
        installButton.disabled = false;
        installButton.hidden = !installPrompt;
    }
});

window.addEventListener('appinstalled', () => {
    installPrompt = undefined;
    installButton.hidden = true;
});

if ('serviceWorker' in navigator) {
    const workers = navigator.serviceWorker;
    let reloadTimer;

    function reloadWhenIdle(controller, version) {
        if (workers.controller !== controller) return;
        const key = 'skitsebraet.reloaded.' + version;
        try {
            if (sessionStorage.getItem(key)) return;
            if (!window.skitsebraetCanReload?.()) {
                reloadTimer = setTimeout(() => reloadWhenIdle(controller, version), 250);
                return;
            }
            sessionStorage.setItem(key, '1');
        } catch {
            // Keep the open app if the per-tab reload guard cannot be stored.
            return;
        }
        location.reload();
    }

    workers.addEventListener('controllerchange', () => {
        clearTimeout(reloadTimer);
        workers.controller?.postMessage({ type: 'skitsebraet-shell-version' });
    });
    workers.addEventListener('message', event => {
        const { type, version } = event.data || {};
        if (type !== 'skitsebraet-shell-version' || typeof version !== 'string' ||
            !/^skitsebraet-shell-\d+$/.test(version) || event.source !== workers.controller) return;
        clearTimeout(reloadTimer);
        reloadWhenIdle(event.source, version);
    });

    workers.register('./sw.js', { updateViaCache: 'none' }).catch(error => {
        console.error('Kunne ikke klargøre offlineadgang', error);
    });
}
