
(function () {
  var POLL_MS = 700;
  var FAILURES_ALLOWED = 20;

  document.addEventListener("keydown", function (event) {
    if (event.key !== "Enter" || !(event.ctrlKey || event.metaKey) || !event.target.form) return;
    event.preventDefault();
    event.target.form.requestSubmit();
  });

  document.addEventListener("submit", function (event) {
    var button = event.target.querySelector("button[data-busy]");
    if (!button) return;
    if (button.getAttribute("aria-disabled") === "true") {
      event.preventDefault();
      return;
    }
    button.setAttribute("aria-disabled", "true");
    button.dataset.label = button.textContent;
    button.textContent = button.dataset.busy;
  });

  window.addEventListener("pageshow", function () {
    document.querySelectorAll("button[data-label]").forEach(function (button) {
      button.removeAttribute("aria-disabled");
      button.textContent = button.dataset.label;
      delete button.dataset.label;
    });
  });

  function selectText(pre) {
    var range = document.createRange();
    range.selectNodeContents(pre);
    var selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
  }

  function reportCopy(button, ok) {
    var status = button.closest(".output").querySelector(".copy-status");
    button.textContent = ok ? "Copied" : "Copy failed";
    status.textContent = ok
      ? "Copied to the clipboard."
      : "The text is selected. Press Ctrl+C, or Cmd+C on macOS, to copy it.";
    setTimeout(function () {
      button.textContent = "Copy";
      status.textContent = "";
    }, 2000);
  }

  document.addEventListener("click", function (event) {
    var button = event.target.closest(".output button.copy");
    if (!button) return;
    var pre = button.closest(".output").querySelector("pre");
    if (!navigator.clipboard) {
      selectText(pre);
      reportCopy(button, false);
      return;
    }
    navigator.clipboard.writeText(pre.textContent).then(
      function () { reportCopy(button, true); },
      function () { selectText(pre); reportCopy(button, false); }
    );
  });

  function showCopyButtons() {
    document.querySelectorAll(".output button.copy").forEach(function (button) {
      button.hidden = false;
    });
  }

  function follow(failures) {
    if (!document.querySelector("[data-live]")) return;
    setTimeout(function () {
      fetch(location.href, { credentials: "same-origin", cache: "no-store" })
        .then(function (response) {
          if (response.redirected || !response.ok) {
            location.reload();
            return null;
          }
          return response.text();
        })
        .then(function (text) {
          if (text !== null) show(text);
        })
        .catch(function () {
          if (failures < FAILURES_ALLOWED) follow(failures + 1);
        });
    }, POLL_MS);
  }

  function show(text) {
    var next = new DOMParser().parseFromString(text, "text/html");
    var current = document.querySelector("[data-live]");
    var update = next.querySelector("[data-live]");
    if (update) {
      ["progress", ".status", ".items", ".elapsed"].forEach(function (selector) {
        var before = current.querySelector(selector);
        var after = update.querySelector(selector);
        if (before && after && before.outerHTML !== after.outerHTML) before.replaceWith(after);
      });
      follow(0);
      return;
    }
    document.title = next.title;
    document.querySelector("main").replaceWith(next.querySelector("main"));
    showCopyButtons();
    var result = document.querySelector(".result");
    if (result) {
      result.tabIndex = -1;
      result.focus();
    }
  }

  showCopyButtons();
  follow(0);
})();
