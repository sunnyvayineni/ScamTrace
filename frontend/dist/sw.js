// Lets people share a message from WhatsApp or SMS straight into ScamTrace (after installing it
// on an Android phone). The text goes from the phone to the open page and never into a web address,
// where it could end up in server logs.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "POST" || url.pathname !== "/share") return;
  event.respondWith((async () => {
    const form = await event.request.formData();
    const text = ["title", "text", "url"].map((k) => form.get(k)).filter(Boolean).join("\n");
    const cache = await caches.open("shared");
    await cache.put("/shared-message", new Response(text));
    return Response.redirect("/?shared=1", 303);
  })());
});
