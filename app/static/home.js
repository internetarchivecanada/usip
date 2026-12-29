// Home page, the chart "When each page last worked".
(function () {
  var chart = document.getElementById('chart');
  if (!chart) return;

  // Pointing at a bar shows its year and count. Esc puts that label away without moving the pointer;
  // it comes back once the pointer has left the bar.
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') chart.classList.add('quiet');
  });
  chart.addEventListener('pointerout', function (e) {
    if (e.target.classList && e.target.classList.contains('bar')) chart.classList.remove('quiet');
  });

  // The bars rise once, when the chart first comes into view. Without this script, with reduced motion asked for,
  // or when the chart is already on screen, the bars are simply there.
  if (!('IntersectionObserver' in window)) return;
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if (chart.getBoundingClientRect().top < window.innerHeight) return;
  chart.classList.add('armed');
  var show = function () {
    chart.classList.remove('armed');
    chart.classList.add('risen');
  };
  var io = new IntersectionObserver(function (entries) {
    if (!entries[0].isIntersecting) return;
    show();
    io.disconnect();
  }, {threshold: 0.25});
  io.observe(chart);
  // a page that is printed or read by a tool that never scrolls still gets its bars
  window.addEventListener('beforeprint', show);
})();
