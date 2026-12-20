(() => {
  'use strict';

  // The downloaded APK action is deliberately left untouched.
  const APP_URL = new URL('/app.html', window.location.origin).href;
  const browserWords = /(?:open.{0,24}browser|browser.{0,24}(?:version|app)|web\s*(?:app|version)|launch\s*web|в\s*браузер|браузерн\w*\s*верс|открыть\s*в\s*браузер|веб.?верс|բրաուզ|զննարկիչ|վեբ\s*տարբերակ)/i;
  const downloadWords = /(?:download|скачать|загрузить).{0,20}(?:apk|application|приложение)|\bapk\b|\.apk(?:$|[?#])/i;
  const selector = 'a,button,[role="button"],input[type="button"],input[type="submit"]';
  const marked = new WeakSet();

  function labelOf(element) {
    return [
      element.innerText,
      element.textContent,
      element.getAttribute('aria-label'),
      element.getAttribute('title'),
      element.getAttribute('data-action'),
      element.getAttribute('href'),
      element.getAttribute('onclick')
    ].filter(Boolean).join(' ').replace(/\s+/g, ' ').trim();
  }

  function isBrowserControl(element) {
    if (!(element instanceof Element)) return false;
    if (element.closest('[data-browser-launch]')) return true;
    const label = labelOf(element);
    if (!label || downloadWords.test(label)) return false;
    return browserWords.test(label);
  }

  function routeToBrowser(element) {
    if (!isBrowserControl(element)) return false;
    element.setAttribute('data-browser-launch', 'true');
    if (element instanceof HTMLAnchorElement) {
      element.href = APP_URL;
      element.removeAttribute('download');
      element.target = '_self';
    }
    if (!marked.has(element)) {
      marked.add(element);
      element.addEventListener('click', event => {
        event.preventDefault();
        event.stopImmediatePropagation();
        window.location.assign(APP_URL);
      }, true);
    }
    return true;
  }

  function scan() {
    document.querySelectorAll(selector).forEach(routeToBrowser);
  }

  function addFallback() {
    if (document.querySelector('[data-browser-launch]')) return;
    const main = document.querySelector('main') || document.body;
    if (!main) return;

    const link = document.createElement('a');
    link.href = APP_URL;
    link.className = 'ssv-browser-launch-fallback';
    link.setAttribute('data-browser-launch', 'true');
    const locale = (document.documentElement.lang || 'ru').slice(0, 2).toLowerCase();
    const copyByLocale = {
      ru: ['Открыть SpaceSV в браузере', 'Запустить веб-версию без установки'],
      hy: ['Բացել SpaceSV-ը բրաուզերում', 'Գործարկել վեբ տարբերակը՝ առանց տեղադրման'],
      en: ['Open SpaceSV in browser', 'Launch the web version without installing']
    };
    const localizedCopy = copyByLocale[locale] || copyByLocale.ru;
    link.innerHTML = '<span aria-hidden="true">◎</span><span><b>' + localizedCopy[0] + '</b><small>' + localizedCopy[1] + '</small></span><span aria-hidden="true">↗</span>';
    link.style.cssText = [
      'display:flex','align-items:center','gap:13px','width:min(100% - 36px,560px)',
      'margin:18px auto','padding:15px 18px','border:1px solid rgba(117,215,238,.42)',
      'border-radius:16px','background:linear-gradient(120deg,rgba(20,39,68,.96),rgba(33,27,69,.96))',
      'color:#f4f8ff','text-decoration:none','font:600 13px/1.4 system-ui,sans-serif',
      'box-shadow:0 10px 30px rgba(0,0,0,.22)'
    ].join(';');
    const copy = link.querySelector('span:nth-child(2)');
    copy.style.cssText = 'display:block;flex:1;min-width:0';
    copy.querySelector('b').style.cssText = 'display:block;font-size:13px';
    copy.querySelector('small').style.cssText = 'display:block;margin-top:4px;color:#a8bdd7;font-size:11px';
    const icon = link.querySelector('span:first-child');
    icon.style.cssText = 'display:grid;place-items:center;width:38px;height:38px;border-radius:12px;background:rgba(112,220,238,.12);color:#8cebf2;font-size:22px';
    const heading = main.querySelector('h1');
    if (heading) heading.insertAdjacentElement('afterend', link);
    else main.prepend(link);
    routeToBrowser(link);
  }

  function ready() {
    // Do not inject the landing-page fallback into the actual browser application.
    if (/\/app\.html$/i.test(window.location.pathname)) return;
    scan();
    window.setTimeout(() => {
      scan();
      if (!document.querySelector('[data-browser-launch]')) addFallback();
    }, 250);
    if ('MutationObserver' in window) {
      const observer = new MutationObserver(() => scan());
      observer.observe(document.documentElement, { childList: true, subtree: true });
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', ready, { once: true });
  } else {
    ready();
  }
})();