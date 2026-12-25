/* Slow spin for the radial tree graph. Without this file, or with reduced motion asked for, the graph stays still.
   It also holds still while the pointer or the keyboard focus is on it, so that entries can be read and chosen. */
(function () {
  "use strict";
  var box = document.querySelector(".radial"), button = document.getElementById("spin");
  if (!box || !button) return;
  var wheel = box.querySelector(".wheel"), speed = 3; // degrees a second: one turn in two minutes
  var labels = Array.prototype.map.call(wheel.querySelectorAll("text[data-a]"), function (el) {
    return { el: el, a: Number(el.getAttribute("data-a")), r: Math.abs(Number(el.getAttribute("x"))),
             inward: el.getAttribute("data-in") === "1", left: Number(el.getAttribute("data-a")) > 180 };
  });
  var still = window.matchMedia("(prefers-reduced-motion: reduce)");
  var on = !still.matches, over = false, turned = 0, last = null, frame = 0;

  function draw() {
    wheel.setAttribute("transform", "rotate(" + turned.toFixed(2) + ")");
    labels.forEach(function (l) {
      // a label that has come round to the other side is turned over, so that it never reads upside down
      var left = (l.a + turned) % 360 > 180;
      if (left === l.left) return;
      l.left = left;
      l.el.setAttribute("transform", "rotate(" + (left ? l.a + 90 : l.a - 90) + ")");
      l.el.setAttribute("x", left ? -l.r : l.r);
      l.el.setAttribute("text-anchor", left === l.inward ? "start" : "end");
    });
  }
  function step(now) {
    if (last !== null && !box.contains(document.activeElement)) turned = (turned + speed * Math.min(now - last, 100) / 1000) % 360;
    last = now;
    draw();
    frame = requestAnimationFrame(step);
  }
  function update() {
    var run = on && !over && !box.contains(document.activeElement);
    button.textContent = on ? "Pause spin" : "Spin the graph";
    if (run && !frame) { last = null; frame = requestAnimationFrame(step); }
    if (!run && frame) { cancelAnimationFrame(frame); frame = 0; }
  }
  button.hidden = false;
  button.addEventListener("click", function () { on = !on; update(); });
  box.addEventListener("pointerenter", function () { over = true; update(); });
  box.addEventListener("pointerleave", function () { over = false; update(); });
  box.addEventListener("focusin", update);
  box.addEventListener("focusout", function () { setTimeout(update, 0); });
  still.addEventListener("change", function () { on = !still.matches; update(); });
  update();

  // the pointed-at or focused entry in words, so that its group does not rest on color alone
  var said = document.querySelector(".radial-said");
  function say(e) {
    var link = e.target.closest("a[aria-label]");
    if (link) said.textContent = link.getAttribute("aria-label");
  }
  said.hidden = false;
  box.addEventListener("pointerover", say);
  box.addEventListener("focusin", say);
  // start a narrow window at the middle of the graph rather than at its left edge
  box.scrollLeft = (box.scrollWidth - box.clientWidth) / 2;
})();
