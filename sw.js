const CACHE="medcheck-1.9.0";
const FILES=["./","./index.html","./style.css?v=1.9.0","./subjects.js?v=1.9.0","./app.js?v=1.9.0","./report.js?v=1.9.0","./imagenes/report-logo.jpg","./manifest.webmanifest","./imagenes/logo.png","./imagenes/icon-192.png","./imagenes/icon-512.png"];
self.addEventListener("install",e=>{
  e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES.map(path=>new Request(path,{cache:"reload"})))).then(()=>self.skipWaiting()));
});
self.addEventListener("activate",e=>{
  e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith("medcheck-")&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));
});
self.addEventListener("fetch",e=>{
  if(e.request.method!=="GET"||!e.request.url.startsWith(self.registration.scope))return;
  e.respondWith((async()=>{
    const cache=await caches.open(CACHE);
    // Revalidar el HTML y los recursos para que no se mezclen versiones.
    try{
      const res=await fetch(e.request,{cache:"no-cache"});
      if(res.ok)await cache.put(e.request,res.clone());
      return res;
    }catch{
      return (await cache.match(e.request)) || (e.request.mode==="navigate"?await cache.match("./index.html"):Response.error());
    }
  })());
});

