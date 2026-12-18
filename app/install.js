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

const offlineState = document.getElementById('offlineState');
if ('serviceWorker' in navigator) {
    const workers = navigator.serviceWorker;
    let reloadTimer, readinessTimer, attempts = 0;
    const pageVersion = document.querySelector('meta[name="skitsebraet-shell"]').content;

    // A populated cache can belong to a worker that has not taken control yet.
    // Ask the controller serving this tab once the activation transaction has finished.
    async function checkOfflineState() {
        const registration = await workers.ready;
        const controller = workers.controller;
        clearTimeout(readinessTimer);
        if (!controller) return;
        // controllerchange may arrive before the registration reflects the new worker.
        if (registration.active !== controller || controller.state === 'installed') {
            readinessTimer = setTimeout(checkOfflineState, 250);
            return;
        }
        if (controller.state === 'activating') {
            controller.addEventListener('statechange', checkOfflineState, { once: true });
            return;
        }
        if (controller.state === 'activated') {
            if (++attempts < 6) readinessTimer = setTimeout(checkOfflineState, 1000);
            controller.postMessage({ type: 'offline-readiness' });
        }
    }

    function reloadWhenIdle(controller, version) {
        if (workers.controller !== controller || version === pageVersion) return;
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
        attempts = 0;
        offlineState.textContent = 'Klargør offlinebrug …';
        checkOfflineState();
        clearTimeout(reloadTimer);
        workers.controller?.postMessage({ type: 'skitsebraet-shell-version' });
    });
    workers.addEventListener('message', event => {
        const { type, version } = event.data || {};
        if (event.source !== workers.controller) return;
        if (type === 'offline-readiness' && version === pageVersion) {
            clearTimeout(readinessTimer);
            // Allow returning to a previously installed content ID after a rollback.
            try { sessionStorage.removeItem('skitsebraet.reloaded.' + version); } catch {}
            offlineState.textContent = 'Klar til offlinebrug';
            return;
        }
        if (type !== 'skitsebraet-shell-version' || typeof version !== 'string' ||
            !/^skitsebraet-(?:shell|flow)-\d+$/.test(version)) return;
        clearTimeout(reloadTimer);
        reloadWhenIdle(event.source, version);
    });

    const refresh = async () => {
        const registration = await workers.getRegistration();
        if (registration && !registration.installing) await registration.update();
    };
    // A disconnected install may have failed while this tab stayed open.
    window.addEventListener('online', () => refresh().catch(() => {}));
    workers.register('./sw.js', { updateViaCache: 'none' }).then(checkOfflineState).catch(error => {
        offlineState.textContent = 'Offlineadgang kunne ikke klargøres';
        console.error('Kunne ikke klargøre offlineadgang', error);
    });
} else {
    offlineState.textContent = 'Offlineinstallation kræver HTTPS eller localhost';
}
