function enableCarousel(list, controls, loop = false) {
  if (!list || !controls) return;
  const [previous, next] = controls.querySelectorAll('button');
  const update = () => {
    previous.disabled = !loop && list.scrollLeft < 2;
    next.disabled = !loop && list.scrollLeft + list.clientWidth >= list.scrollWidth - 2;
    controls.hidden = list.scrollWidth <= list.clientWidth;
  };
  controls.addEventListener('click', (event) => {
    const button = event.target.closest('button[data-step]');
    if (!button || list.children.length < 2) return;
    const stride = list.children[1].offsetLeft - list.children[0].offsetLeft;
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const direction = Number(button.dataset.step);
    const end = list.scrollWidth - list.clientWidth;
    let left = list.scrollLeft + direction * stride;
    if (loop && direction < 0 && list.scrollLeft <= 1) left = end;
    if (loop && direction > 0 && list.scrollLeft >= end - 1) left = 0;
    list.scrollTo({ left, behavior: reduced ? 'instant' : 'smooth' });
  });
  list.addEventListener('scroll', update, { passive: true });
  window.addEventListener('resize', update);
  update();
}

enableCarousel(document.getElementById('news-list'), document.querySelector('.company-news__controls'));
enableCarousel(document.getElementById('partners-list'), document.querySelector('.partners-controls'), true);
