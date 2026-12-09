const list = document.getElementById('news-list');
const controls = document.querySelector('.company-news__controls');
if (list && controls) {
  const [previous, next] = controls.querySelectorAll('button');
  const update = () => {
    previous.disabled = list.scrollLeft < 2;
    next.disabled = list.scrollLeft + list.clientWidth >= list.scrollWidth - 2;
    controls.hidden = list.scrollWidth <= list.clientWidth;
  };
  controls.addEventListener('click', (event) => {
    const button = event.target.closest('button[data-step]');
    if (!button || list.children.length < 2) return;
    const stride = list.children[1].offsetLeft - list.children[0].offsetLeft;
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    list.scrollBy({ left: Number(button.dataset.step) * stride, behavior: reduced ? 'instant' : 'smooth' });
  });
  list.addEventListener('scroll', update, { passive: true });
  window.addEventListener('resize', update);
  update();
}
