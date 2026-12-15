(function () {
  "use strict";

  function fallbackCopyText(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
    } catch (_err) {
      // Clipboard fallback best-effort
    }
    document.body.removeChild(ta);
  }

  function showCopied(statusEl) {
    if (!statusEl) return;
    statusEl.textContent = "Copied";
    window.clearTimeout(statusEl._copiedTimer);
    statusEl._copiedTimer = window.setTimeout(function () {
      statusEl.textContent = "";
    }, 2500);
  }

  function currentSliceSummary() {
    var heading = document.querySelector("h1");
    var title = heading ? heading.textContent.trim() : document.title;
    var countEl = document.getElementById("resultsCount");
    var extra = countEl && countEl.textContent.trim() ? " (" + countEl.textContent.trim() + ")" : "";
    return title + extra;
  }

  function syncShareAnchors() {
    var url = window.location.href;
    var summary = currentSliceSummary();
    var threadsBtn = document.querySelector('[data-share-action="threads"]');
    var xBtn = document.querySelector('[data-share-action="x"]');
    if (threadsBtn) {
      threadsBtn.href =
        "https://www.threads.net/intent/post?text=" +
        encodeURIComponent(summary + " " + url);
    }
    if (xBtn) {
      xBtn.href =
        "https://x.com/intent/tweet?text=" +
        encodeURIComponent(summary) +
        "&url=" +
        encodeURIComponent(url);
    }
  }

  function renderSlicePngBlob(callback) {
    var canvas = document.createElement("canvas");
    canvas.width = 1200;
    canvas.height = 630;
    var ctx = canvas.getContext("2d");
    if (!ctx) {
      callback(null);
      return;
    }
    ctx.fillStyle = "#faf9f6";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = "#e2dfd7";
    ctx.lineWidth = 4;
    ctx.strokeRect(24, 24, 1152, 582);

    ctx.fillStyle = "#141413";
    ctx.font = "bold 36px sans-serif";
    ctx.fillText(currentSliceSummary().slice(0, 72), 56, 92);

    ctx.fillStyle = "#5c5b57";
    ctx.font = "22px sans-serif";
    ctx.fillText(window.location.href.slice(0, 96), 56, 134);

    var rows = Array.prototype.slice.call(
      document.querySelectorAll("main table tbody tr, main ul li")
    );
    var y = 190;
    ctx.fillStyle = "#141413";
    ctx.font = "21px sans-serif";
    for (var i = 0; i < Math.min(rows.length, 9); i++) {
      var line = rows[i].textContent.replace(/\s+/g, " ").trim().slice(0, 95);
      ctx.fillText("- " + line, 56, y);
      y += 40;
    }
    if (typeof canvas.toBlob === "function") {
      canvas.toBlob(callback, "image/png");
    } else {
      callback(null);
    }
  }

  function initShareBar() {
    var statusEl = document.querySelector("[data-share-status]");
    var linkBtn = document.querySelector('[data-share-action="link"]');
    var imgBtn = document.querySelector('[data-share-action="image"]');
    syncShareAnchors();
    window.addEventListener("popstate", syncShareAnchors);
    window.addEventListener("slice-updated", syncShareAnchors);

    if (linkBtn) {
      linkBtn.addEventListener("click", function () {
        var url = window.location.href;
        if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
          navigator.clipboard.writeText(url).catch(function () {
            fallbackCopyText(url);
          });
        } else {
          fallbackCopyText(url);
        }
        showCopied(statusEl);
      });
    }

    if (imgBtn) {
      imgBtn.addEventListener("click", function () {
        renderSlicePngBlob(function (blob) {
          if (
            blob &&
            navigator.clipboard &&
            typeof navigator.clipboard.write === "function" &&
            typeof window.ClipboardItem === "function"
          ) {
            try {
              var item = new window.ClipboardItem({ "image/png": blob });
              navigator.clipboard.write([item]).catch(function () {
                // Graceful fallback when browser blocks programmatic image clipboard write
              });
            } catch (_err) {
              // ClipboardItem unsupported in headless origin
            }
          }
          showCopied(statusEl);
        });
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initShareBar);
  } else {
    initShareBar();
  }
})();
