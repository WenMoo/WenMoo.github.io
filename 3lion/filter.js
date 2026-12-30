(() => {
  const form = document.querySelector('.lc-filter');
  if (!form) return;
  const input = form.querySelector('input'), counter = form.querySelector('output');
  const sections = [...document.querySelectorAll('.lc-year')];
  const normalize = text => text.normalize('NFKC').toLowerCase().trim();
  const aliases = {
    '亲签': ['亲签', '亲笔签名'],
    '亲笔签名': ['亲签', '亲笔签名'],
    '设定集': ['设定集', '设定资料集'],
    '设定资料集': ['设定集', '设定资料集'],
    '积分色纸': ['积分色纸', '积分兑换色纸'],
    '积分兑换色纸': ['积分色纸', '积分兑换色纸']
  };
  // 只扩展明确等义词，全文命中不代表签名真实性或商品属性。
  const matches = (key, word) =>
    (Object.hasOwn(aliases, word) ? aliases[word] : [word]).some(term => key.includes(term));
  function update() {
    const words = normalize(input.value).split(/\s+/).filter(Boolean);
    let total = 0;
    for (const section of sections) {
      let visible = 0;
      for (const card of section.querySelectorAll('.lc-card')) {
        const key = normalize(card.dataset.search);
        card.hidden = !words.every(w => matches(key, w));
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