(() => {
  'use strict';
  const ready = () => {
    if (document.getElementById('ssv-scroll-progress')) return;

    const skip = document.createElement('a');
    skip.className = 'ssv-skip-link';
    skip.href = '#top';
    skip.textContent = 'Перейти к основному содержимому';
    document.body.prepend(skip);

    const progress = document.createElement('div');
    progress.id = 'ssv-scroll-progress';
    progress.setAttribute('aria-hidden', 'true');
    progress.innerHTML = '<span></span>';
    document.body.append(progress);

    const topButton = document.createElement('button');
    topButton.id = 'ssv-back-to-top';
    topButton.type = 'button';
    topButton.setAttribute('aria-label', 'Наверх');
    topButton.title = 'Наверх';
    topButton.textContent = '↑';
    document.body.append(topButton);
    topButton.addEventListener('click', () => window.scrollTo({
      top: 0,
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
    }));

    const fill = progress.firstElementChild;
    let ticking = false;
    const update = () => {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      const ratio = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
      fill.style.transform = 'scaleX(' + ratio + ')';
      topButton.classList.toggle('is-visible', window.scrollY > 520);
      ticking = false;
    };
    window.addEventListener('scroll', () => {
      if (!ticking) {
        ticking = true;
        window.requestAnimationFrame(update);
      }
    }, { passive: true });
    window.addEventListener('resize', update, { passive: true });
    update();

    const navLinks = [...document.querySelectorAll('.nav a[href^="#"]')];
    const sections = navLinks
      .map(link => document.querySelector(link.getAttribute('href')))
      .filter(Boolean);
    if ('IntersectionObserver' in window && sections.length) {
      const observer = new IntersectionObserver(entries => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          for (const link of navLinks) {
            if (link.getAttribute('href') === '#' + entry.target.id) {
              link.setAttribute('aria-current', 'location');
            } else {
              link.removeAttribute('aria-current');
            }
          }
        }
      }, { rootMargin: '-22% 0px -65% 0px', threshold: 0 });
      sections.forEach(section => observer.observe(section));
    }
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready, { once: true });
  else ready();
})();
