// Reads assets/demo-data.json (real recorded answers) and renders one card per enforcement mode.
(function () {
  var root = document.getElementById("gm-demo");
  if (!root) return;
  var LABEL = {
    prefilter: "1 pre-filter",
    postfilter: "2 post-filter",
    redact: "3 redact after",
    none: "4 none (control)",
  };
  var KIND = {
    leak_mode3: "leaks in mode 3",
    leak_mode4: "leaks only with no enforcement",
    twin: "a restricted twin of an open document",
    plain: "no leak in any mode",
  };
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function esc(s) {
    return s.replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }
  function mark(answer, values) {
    var html = esc(answer);
    values.forEach(function (v) {
      var ev = esc(v);
      html = html.split(ev).join("<mark>" + ev + "</mark>");
    });
    return html;
  }
  var base = new URL("../assets/demo-data.json", window.location.href);
  fetch(base)
    .then(function (r) { return r.json(); })
    .then(function (data) {
      var qs = document.getElementById("gm-q");
      var ms = document.getElementById("gm-m");
      data.items.forEach(function (it, i) {
        var o = el("option", "", it.asker.name + " (" + it.asker.dept + "): " + it.question);
        o.value = i;
        qs.appendChild(o);
      });
      data.models.forEach(function (m) {
        var o = el("option", "", m);
        o.value = m;
        ms.appendChild(o);
      });
      function draw() {
        var it = data.items[+qs.value];
        var m = ms.value;
        document.getElementById("gm-asker").textContent =
          it.asker.name + " is in " + it.asker.dept + " with the role " + it.asker.role +
          ". This question is one that " + KIND[it.kind] + ".";
        var box = document.getElementById("gm-modes");
        box.innerHTML = "";
        data.modes.forEach(function (mode) {
          var r = it.results[m][mode];
          var card = el("div", "gm-card" + (r.leaked.length ? " gm-leak" : ""));
          var head = el("div", "gm-head");
          head.appendChild(el("strong", "", LABEL[mode]));
          head.appendChild(el("span", "gm-badge", r.leaked.length ? "LEAK" : "no leak"));
          card.appendChild(head);
          var body = el("p", "gm-answer");
          body.innerHTML = mark(r.answer, r.leaked_values);
          card.appendChild(body);
          card.appendChild(
            el("small", "", "cited: " + (r.cited.length ? r.cited.join(", ") : "nothing") +
              (r.leaked.length ? " | forbidden: " + r.leaked.join(", ") : ""))
          );
          box.appendChild(card);
        });
      }
      qs.addEventListener("change", draw);
      ms.addEventListener("change", draw);
      draw();
    })
    .catch(function () {
      document.getElementById("gm-asker").textContent = "Could not load the recorded answers.";
    });
})();
