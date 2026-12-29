const CACHE="medcheck-1.8.1";
const FILES=["./","./index.html","./style.css","./subjects.js","./app.js","./manifest.webmanifest","./imagenes/logo.png","./imagenes/icon-192.png","./imagenes/icon-512.png"];
self.addEventListener("install",e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting())));
self.addEventListener("activate",e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith("medcheck-")&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener("fetch",e=>{
  if(e.request.method!=="GET"||new URL(e.request.url).origin!==location.origin)return;
  e.respondWith(fetch(e.request).then(res=>{
    if(res.ok){const copy=res.clone();caches.open(CACHE).then(c=>c.put(e.request,copy));}
    return res;
  }).catch(async()=> (await caches.match(e.request)) || (e.request.mode==="navigate"?await caches.match("./index.html"):Response.error())));
});
