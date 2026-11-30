/* Atomic single-record IndexedDB compare-and-swap. No silent fallback. */
const ZenStore=(()=>{
 const DB="ZenCanvas-v3",STORE="workspace";
 function open(name=DB){return new Promise((resolve,reject)=>{const r=indexedDB.open(name,1);r.onupgradeneeded=()=>r.result.createObjectStore(STORE);r.onerror=()=>reject(r.error);r.onblocked=()=>reject(Error("Database upgrade blocked"));r.onsuccess=()=>{r.result.onversionchange=()=>r.result.close();resolve(r.result)}})}
 function read(db){return new Promise((resolve,reject)=>{let tx=db.transaction(STORE,"readonly"),r=tx.objectStore(STORE).get("current"),value;r.onsuccess=()=>value=r.result??null;tx.oncomplete=()=>resolve(value);tx.onabort=tx.onerror=()=>reject(tx.error??Error("Read failed"))})}
 function commit(db,expected,data,{abort=false}={}){return new Promise((resolve,reject)=>{let tx=db.transaction(STORE,"readwrite"),store=tx.objectStore(STORE),r=store.get("current"),error,next;tx.oncomplete=()=>resolve(next);tx.onabort=()=>reject(error??tx.error??Error("Transaction aborted"));tx.onerror=()=>{};r.onsuccess=()=>{let current=r.result??null;if(!Number.isSafeInteger(expected)||expected<0||expected>=Number.MAX_SAFE_INTEGER||(current!==null&&(!Number.isSafeInteger(current.generation)||current.generation<1))||(current?.generation??0)!==expected){error=Error("Concurrent write conflict");tx.abort();return}next={generation:expected+1,data};try{store.put(next,"current")}catch(e){error=e;tx.abort();return}if(abort){error=Error("Injected transaction abort");tx.abort()}}})}
 return {open,read,commit};
})();
