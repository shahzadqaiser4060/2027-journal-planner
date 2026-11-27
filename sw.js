/* Network-first: buyers always get your latest version when online, and the cached copy when offline. */
const C='journal2027-v3';
const FILES=['./','./index.html','./bujo.html','./manifest.webmanifest','./manifest-ink.webmanifest','./icon.svg','./icon-ink.svg','./icon-180.png','./icon-192.png','./icon-512.png','./icon-ink-180.png','./icon-ink-192.png','./icon-ink-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(FILES)).catch(()=>{}).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET')return;
  e.respondWith(fetch(e.request).then(res=>{
    if(res&&(res.ok||res.type==='opaque')){const cp=res.clone();caches.open(C).then(c=>c.put(e.request,cp)).catch(()=>{})}
    return res;
  }).catch(()=>caches.match(e.request).then(r=>r||(e.request.mode==='navigate'?caches.match('./index.html'):undefined))));
});
