// Preload and decode image assets (especially SVG <image> and <pattern> hrefs, which bypass Remotion's <Img>)
// before Remotion captures any frame. Keeps decoded Image references pinned in CACHE for the tab lifetime.
import {useEffect, useRef, useState} from 'react';
import {cancelRender, continueRender, delayRender} from 'remotion';

const CACHE = new Map();

const loadOne = (src) => {
  if (CACHE.has(src)) return CACHE.get(src);
  const p = new Promise((resolve, reject) => {
    const img = new Image();
    img.decoding = 'sync';
    let settled = false;
    const ok = () => {
      if (settled) return;
      settled = true;
      const done = () => resolve(img);
      if (typeof img.decode === 'function') {
        img.decode().then(done, () => {
          CACHE.delete(src);
          reject(new Error(`IMAGE_DECODE_FAILED: ${src}`));
        });
      } else {
        done();
      }
    };
    const fail = () => {
      if (settled) return;
      settled = true;
      CACHE.delete(src);
      reject(new Error(`IMAGE_LOAD_FAILED: ${src}`));
    };
    img.onload = ok;
    img.onerror = fail;
    img.src = src;
    if (img.complete && img.naturalWidth > 0) ok();
  });
  CACHE.set(src, p);
  return p;
};

export const useImagesReady = (srcs, timeoutMs = 30000) => {
  const listRef = useRef(null);
  if (listRef.current === null) listRef.current = [...new Set((srcs || []).filter(Boolean))];
  const list = listRef.current;
  const [handle] = useState(() => (list.length ? delayRender('images', {timeoutInMilliseconds: timeoutMs}) : null));
  const [ready, setReady] = useState(list.length === 0);

  useEffect(() => {
    if (handle === null) return;
    let active = true;
    let released = false;
    const release = () => {
      if (!released) {
        released = true;
        continueRender(handle);
      }
    };
    Promise.all(list.map(loadOne))
      .then(() => {
        if (!active) return;
        setReady(true);
        return new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
      })
      .then(() => {
        if (active) release();
      })
      .catch((err) => {
        if (!active) return;
        released = true;
        cancelRender(err);
      });
    return () => {
      active = false;
      release();
    };
  }, [handle]);

  return ready;
};
