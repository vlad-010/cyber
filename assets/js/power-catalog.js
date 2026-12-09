// The links and :target also select a model with scripting disabled.
const modelPicker = document.querySelector('.catalog-picker');
if (modelPicker) {
  const links = [...modelPicker.querySelectorAll('a')];
  const defaultModel = document.querySelector('.catalog-figures [data-default]');
  function syncModelLinks() {
    const selected = links.find(link => link.hash === location.hash);
    const current = selected ? selected.hash : '#' + defaultModel.id;
    for (const link of links) {
      if (link.hash === current) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    }
    for (const link of document.querySelectorAll('.lang-links a[hreflang]')) {
      link.hash = selected ? selected.hash : '';
    }
  }
  syncModelLinks();
  window.addEventListener('hashchange', syncModelLinks);
}
