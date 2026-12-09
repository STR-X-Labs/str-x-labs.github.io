// Open Anatomy Tools: search and category filter. Works on the static cards, so the page still lists everything without JavaScript.
(function () {
  var grid = document.getElementById('tools-grid');
  if (!grid) return;
  var cards = Array.prototype.slice.call(grid.querySelectorAll('.tool'));
  var chips = Array.prototype.slice.call(document.querySelectorAll('.tool-controls .chip'));
  var input = document.getElementById('tool-search');
  var count = document.getElementById('tool-count');
  var empty = document.getElementById('tool-empty');
  var active = 'all';

  function apply() {
    var q = (input.value || '').trim().toLowerCase();
    var terms = q ? q.split(/\s+/) : [];
    var shown = 0;
    cards.forEach(function (c) {
      var tags = c.getAttribute('data-tags').split(' ');
      var text = c.getAttribute('data-search');
      var okCat = active === 'all' || tags.indexOf(active) !== -1;
      var okText = terms.every(function (t) { return text.indexOf(t) !== -1; });
      var ok = okCat && okText;
      c.hidden = !ok;
      if (ok) shown++;
    });
    count.textContent = shown + (shown === 1 ? ' tool' : ' tools');
    empty.hidden = shown !== 0;
  }

  chips.forEach(function (b) {
    b.addEventListener('click', function () {
      active = b.getAttribute('data-filter');
      chips.forEach(function (o) { o.setAttribute('aria-pressed', o === b ? 'true' : 'false'); });
      apply();
    });
  });
  input.addEventListener('input', apply);

  // Deep link: tools/#library?cat=vascular
  var m = /[?&]cat=([a-z]+)/.exec(location.hash + location.search);
  if (m) {
    var target = chips.filter(function (b) { return b.getAttribute('data-filter') === m[1]; })[0];
    if (target) target.click();
  }
})();
