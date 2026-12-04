/* Service worker for local completion notifications only.
   No caching: private images and prompts are never stored. */
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));
self.addEventListener("notificationclick", event => {
    event.notification.close();
    event.waitUntil((async () => {
        const windows = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
        for (const client of windows) {
            if (client.url.includes("/mobile") || client.url.includes("/editor")) {
                await client.focus();
                return;
            }
        }
        await self.clients.openWindow("/mobile");
    })());
});