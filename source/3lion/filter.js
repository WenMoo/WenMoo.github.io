(() => {
  const form = document.querySelector('.lc-filter');
  if (!form) return;
  const input = form.querySelector('input'), counter = form.querySelector('output');
  const sections = [...document.querySelectorAll('.lc-year')];
  const normalize = text => text.normalize('NFKC').toLowerCase().trim();
  function update() {
    const words = normalize(input.value).split(/\s+/).filter(Boolean);
    let total = 0;
    for (const section of sections) {
      let visible = 0;
      for (const card of section.querySelectorAll('.lc-card')) {
        const key = normalize(card.dataset.search);
        card.hidden = !words.every(w => key.includes(w));
        if (!card.hidden) visible++;
      }
      total += visible;
      section.hidden = !visible;
      form.parentNode.querySelector('a[href="#' + section.id + '"]').hidden = !visible;
    }
    counter.textContent = words.length ? '找到 ' + total + ' 组' : '';
    document.querySelector('#lc-empty').hidden = total !== 0;
  }
  form.hidden = false;
  form.addEventListener('submit', e => e.preventDefault());
  input.addEventListener('input', update);
  update();
})();