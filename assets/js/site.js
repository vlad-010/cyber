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
// Restore the published moving backgrounds only when visible. The local cover is the fallback.
if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
  const observer = new IntersectionObserver(entries => {
    for (const {target, isIntersecting} of entries) {
      if (!isIntersecting || !target.offsetWidth) continue;
      const frame = document.createElement('iframe');
      frame.src = 'https://kinescope.io/embed/' + encodeURIComponent(target.dataset.backgroundVideo) + '?autoplay=1&muted=1&loop=1&controls=0';
      frame.allow = 'autoplay'; frame.tabIndex = -1; frame.title = 'Background video'; frame.setAttribute('aria-hidden','true');
      target.append(frame); observer.unobserve(target);
    }
  });
  for (const cover of document.querySelectorAll('[data-background-video]')) observer.observe(cover);
}
