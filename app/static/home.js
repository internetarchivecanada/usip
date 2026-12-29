// Home page: the bars of "When each page last worked" rise once, when the chart first comes into view.
// Without this script, with reduced motion asked for, or when the chart is already on screen, the bars are simply there.
(function () {
  var chart = document.getElementById('chart');
  if (!chart || !('IntersectionObserver' in window)) return;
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
