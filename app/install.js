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
    navigator.serviceWorker.register('./sw.js', { updateViaCache: 'none' }).catch(error => {
        console.error('Kunne ikke klargøre offlineadgang', error);
    });
}
