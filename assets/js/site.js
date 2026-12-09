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
const portalButton = document.querySelector('.portal-screen button');
if (portalButton) portalButton.addEventListener('click', () => {
  const note = document.getElementById('access-note');
  note.hidden = false; note.focus();
});
// The poster is always available. Load the shared SDK only for a visible video.
let videoFactory;
function loadVideoFactory() {
  if (!videoFactory) {
    videoFactory = new Promise((resolve, reject) => {
      window.onKinescopeIframeAPIReady = resolve;
      const sdk = document.createElement('script');
      sdk.src = 'https://player.kinescope.io/latest/iframe.player.js';
      sdk.async = true;
      sdk.onerror = () => {
        videoFactory = undefined;
        sdk.remove();
        reject(new Error('Video player unavailable'));
      };
      document.head.append(sdk);
    });
  }
  return videoFactory;
}

function observeBackgroundVideo(cover, motion) {
  let visible = false;
  let player;
  let loading = false;
  const active = () => visible && !document.hidden && !motion.matches;

  async function syncPlayback() {
    if (player) {
      try {
        if (active()) await player.play();
        else await player.pause();
      } catch {
        cover.classList.remove('playing');
      }
      return;
    }
    if (!active() || loading) return;
    loading = true;
    let frame;
    try {
      const factory = await loadVideoFactory();
      if (!active()) return;
      frame = document.createElement('iframe');
      frame.id = cover.id + '-video';
      frame.title = 'Background video';
      frame.tabIndex = -1;
      frame.allow = 'autoplay';
      frame.setAttribute('aria-hidden', 'true');
      cover.append(frame);
      player = await factory.create(frame.id, {
        url: 'https://kinescope.io/' + encodeURIComponent(cover.dataset.backgroundVideo),
        size: { width: '100%', height: '100%' },
        behavior: { autoPlay: true, muted: true, playsInline: true, loop: true, keyboard: false },
        ui: { controls: false, mainPlayButton: false }
      });
      player.on(player.Events.TimeUpdate, ({ data }) => {
        if (active() && data.currentTime > 0.3) cover.classList.add('playing');
      });
      player.on(player.Events.Error, () => cover.classList.remove('playing'));
      await syncPlayback();
    } catch {
      frame?.remove();
      cover.classList.remove('playing');
    } finally {
      loading = false;
    }
  }
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting && entry.intersectionRect.width > 0 && entry.intersectionRect.height > 0;
    syncPlayback();
  }).observe(cover);
  document.addEventListener('visibilitychange', syncPlayback);
  motion.addEventListener('change', () => {
    if (motion.matches) cover.classList.remove('playing');
    syncPlayback();
  });
}

if ('IntersectionObserver' in window) {
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  document.querySelectorAll('[data-background-video]').forEach(cover => observeBackgroundVideo(cover, motion));
}
