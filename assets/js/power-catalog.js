const picker = document.querySelector('.catalog-picker');
if (picker) {
  const buttons = picker.querySelectorAll('button');
  const figures = document.querySelectorAll('.catalog-figures figure');
  picker.hidden = false;
  picker.addEventListener('click', event => {
    const selected = event.target.closest('button[data-model]');
    if (!selected) return;
    for (const figure of figures) figure.hidden = figure.dataset.amps !== selected.dataset.model;
    for (const button of buttons) button.setAttribute('aria-pressed', String(button === selected));
  });
}
