// CDN'den script yükler. integrity sayesinde tarayıcı, CDN'deki dosya
// değiştirilmişse çalıştırmayı reddeder.
export function loadScript(src: string, integrity: string): Promise<void> {
  return new Promise((resolve, reject) => {
    if (document.querySelector(`script[src="${src}"][data-loaded]`)) return resolve();
    const script = document.createElement("script");
    script.src = src;
    script.integrity = integrity;
    script.crossOrigin = "anonymous";
    script.onload = () => {
      script.dataset.loaded = "true";
      resolve();
    };
    script.onerror = () => {
      script.remove();
      reject(new Error(`Script yüklenemedi: ${src}`));
    };
    document.head.appendChild(script);
  });
}
