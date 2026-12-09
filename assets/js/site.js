const menu = document.getElementById('primary-nav');
const toggle = document.querySelector('.menu-toggle');
if (menu && toggle) {
  const close = () => { menu.classList.remove('open'); toggle.setAttribute('aria-expanded', 'false'); };
  toggle.addEventListener('click', () => {
    const open = menu.classList.toggle('open');
    toggle.setAttribute('aria-expanded', String(open));
  });
  document.addEventListener('click', event => {
    for (const group of menu.querySelectorAll('details[open]')) if (!group.contains(event.target)) group.open = false;
    if (event.target.closest('a') || !event.target.closest('.masthead')) close();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') { for (const group of menu.querySelectorAll('details')) group.open = false; close(); toggle.focus(); }
  });
}
for (const form of document.querySelectorAll('form.enquiry')) {
  form.addEventListener('submit', event => {
    event.preventDefault();
    const data = new FormData(form);
    const lines = Array.from(form.querySelectorAll('label'), label => {
      const field = label.querySelector('input, textarea');
      return label.firstChild.textContent.trim() + ': ' + data.get(field.name);
    });
    const subject = document.title + ' — ' + data.get('name');
    window.location.href = 'mailto:projectmanager@cyberneva.ru?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(lines.join('\r\n'));
  });
}
const portalButton = document.querySelector('.portal-screen button');
if (portalButton) portalButton.addEventListener('click', () => {
  const note = document.getElementById('access-note');
  note.hidden = false; note.focus();
});
// Reveal a background player only after playback starts. The local photo remains visible offline.
const covers = document.querySelectorAll('[data-background-video]');
if (covers.length && 'IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
  window.onKinescopeIframeAPIReady = factory => {
    const observer = new IntersectionObserver(entries => {
      for (const {target, isIntersecting} of entries) {
        if (!isIntersecting || !target.offsetWidth) continue;
        observer.unobserve(target);
        const frame = document.createElement('iframe');
        frame.id = target.id + '-video';
        frame.title = 'Background video';
        frame.tabIndex = -1;
        frame.setAttribute('aria-hidden', 'true');
        target.append(frame);
        factory.create(frame.id, {
          url: 'https://kinescope.io/' + encodeURIComponent(target.dataset.backgroundVideo),
          size: { width: '100%', height: '100%' },
          behavior: { autoPlay: true, muted: true, loop: true, keyboard: false },
          ui: { controls: false }
        }).then(player => {
          player.on(player.Events.Playing, () => target.classList.add('playing'));
          player.on(player.Events.Error, () => target.classList.remove('playing'));
        }).catch(() => target.classList.remove('playing'));
      }
    });
    covers.forEach(cover => observer.observe(cover));
  };
  const sdk = document.createElement('script');
  sdk.src = 'https://player.kinescope.io/latest/iframe.player.js';
  sdk.async = true;
  document.head.append(sdk);
}
