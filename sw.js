/* Gym tracker service worker — receives Web Push and shows a system notification.
   No caching, no offline tricks: this exists only so the PC can wake the phone. */

self.addEventListener('install', function(e){ self.skipWaiting(); });
self.addEventListener('activate', function(e){ e.waitUntil(self.clients.claim()); });

self.addEventListener('push', function(e){
  var d = {};
  try {
    d = e.data ? e.data.json() : {};
  } catch (err) {
    d = { body: e.data ? e.data.text() : '' };
  }
  var title = d.title || 'Gym tracker';
  var body  = d.body  || '';
  e.waitUntil(
    self.registration.showNotification(title, {
      body: body,
      tag: 'gym-reminder',
      renotify: true,
      requireInteraction: false,
      data: { url: d.url || self.registration.scope }
    })
  );
});

self.addEventListener('notificationclick', function(e){
  e.notification.close();
  var target = (e.notification.data && e.notification.data.url) || self.registration.scope;
  e.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function(list){
      for (var i = 0; i < list.length; i++){
        if (list[i].url.indexOf(self.registration.scope) === 0){ return list[i].focus(); }
      }
      return self.clients.openWindow(target);
    })
  );
});
