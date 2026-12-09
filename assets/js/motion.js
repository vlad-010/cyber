// The original desktop layout animates headings, calls to action and rows of cards.
const motionRules = [
  { selector: '.t997__title, .t489__title, .t842 .t-section__title, #news-title, .t712__title', x: -100, duration: 1200 },
  { selector: '.t997__descr', x: -100, duration: 700 },
  { selector: '.t997__buttons .t-btnflex_type_button', x: -100, duration: 1000 },
  { selector: '.t997__buttons .t-btnflex_type_button2', x: -100, duration: 1000, delay: 300 },
  { selector: '.t489__descr', x: 100, duration: 700, delay: 500 },
  { selector: '.t851__col, .t842__col', y: 100, duration: 500, stagger: 160 },
  { selector: '.t712__descr', x: -100, duration: 700, delay: 300 },
  { selector: '.t712__formwrapper', x: 100, duration: 1000, delay: 700 },
];

if ('IntersectionObserver' in window && 'animate' in Element.prototype) {
  const preference = matchMedia('screen and (min-width: 980px) and (prefers-reduced-motion: no-preference)');
  const rules = new Map();
  const seen = new WeakSet();
  const running = new Set();
  for (const rule of motionRules) {
    for (const element of document.querySelectorAll(rule.selector)) rules.set(element, rule);
  }
  const observer = new IntersectionObserver(entries => {
    if (!preference.matches) return;
    const groups = new Map();
    for (const { target, isIntersecting } of entries) {
      if (!isIntersecting || !target.getClientRects().length || seen.has(target)) continue;
      observer.unobserve(target);
      seen.add(target);
      const { x = 0, y = 0, duration, delay = 0, stagger = 0 } = rules.get(target);
      const group = target.parentElement;
      const index = stagger ? groups.get(group) || 0 : 0;
      if (stagger) groups.set(group, index + 1);
      const animation = target.animate([
        { opacity: 0, transform: `translate(${x}px, ${y}px)` },
        { opacity: 1, transform: 'none' },
      ], { duration, delay: delay + index * stagger, easing: 'cubic-bezier(.19, 1, .22, 1)', fill: 'backwards' });
      running.add(animation);
      animation.onfinish = animation.oncancel = () => running.delete(animation);
    }
  });
  function syncMotion() {
    observer.disconnect();
    if (preference.matches) {
      for (const element of rules.keys()) if (!seen.has(element)) observer.observe(element);
    } else {
      for (const animation of running) animation.cancel();
    }
  }
  preference.addEventListener('change', syncMotion);
  syncMotion();
}
