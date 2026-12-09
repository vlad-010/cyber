function enableCarousel(list, controls, loop = false) {
  if (!list || !controls) return;
  const [previous, next] = controls.querySelectorAll('button');
  const update = () => {
    previous.disabled = !loop && list.scrollLeft < 2;
    next.disabled = !loop && list.scrollLeft + list.clientWidth >= list.scrollWidth - 2;
    controls.hidden = list.scrollWidth <= list.clientWidth;
  };
  const motionPreference = matchMedia('(prefers-reduced-motion: reduce)');
  function step(direction) {
    if (list.children.length < 2) return;
    const stride = list.children[1].offsetLeft - list.children[0].offsetLeft;
    const end = list.scrollWidth - list.clientWidth;
    let left = list.scrollLeft + direction * stride;
    if (loop && direction < 0 && list.scrollLeft <= 1) left = end;
    if (loop && direction > 0 && list.scrollLeft >= end - 1) left = 0;
    list.scrollTo({ left, behavior: motionPreference.matches ? 'instant' : 'smooth' });
  }
  controls.addEventListener('click', (event) => {
    const button = event.target.closest('button[data-step]');
    if (button) step(Number(button.dataset.step));
  });
  if (loop && 'IntersectionObserver' in window) {
    let timer;
    const wrapper = list.parentElement;
    let visible = false;
    function schedule() {
      clearInterval(timer);
      if (visible && !controls.hidden && !document.hidden && !motionPreference.matches &&
          !wrapper.matches(':hover, :focus-within')) timer = setInterval(() => step(1), 5000);
    }
    new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      schedule();
    }).observe(list);
    for (const event of ['pointerenter', 'pointerleave', 'focusin', 'focusout']) {
      wrapper.addEventListener(event, () => requestAnimationFrame(schedule));
    }
    document.addEventListener('visibilitychange', schedule);
    motionPreference.addEventListener('change', schedule);
  }
  list.addEventListener('scroll', update, { passive: true });
  window.addEventListener('resize', update);
  update();
}

enableCarousel(document.getElementById('news-list'), document.querySelector('.company-news__controls'));
enableCarousel(document.getElementById('partners-list'), document.querySelector('.partners-controls'), true);
