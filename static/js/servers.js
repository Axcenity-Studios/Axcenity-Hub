// A game server's page (templates/servers/detail.html), made live. Without JavaScript the
// page works as plain forms: power and commands post and come back with a message.
//
// 1. The console: the Hub hands out the server's console address and a short-lived token
//    (servers:console, only for the server's owner); the browser then talks to the
//    server's node (Pterodactyl's Wings) directly over its websocket: "auth" with the
//    token, then "send logs" for the recent output. Output lines are shown as plain text
//    (colour codes removed). When the node says the token is expiring, a new one is
//    fetched and sent; a dropped connection is retried a few times, then reported.
// 2. Live state and usage from the same socket ("status" and "stats" events).
// 3. Commands sent without a reload (the form's POST with Accept: application/json).
(function () {
  var section = document.querySelector("[data-console]");
  if (!section) return;
  var log = section.querySelector("[data-console-log]");
  var badge = section.querySelector("[data-console-status]");
  var tokenUrl = section.getAttribute("data-console-url");
  var MAX_LINES = 1000;
  var ESCAPES = /\u001b\[[0-9;?]*[ -\/]*[@-~]|\u001b[@-_]|[\u0000-\u0008\u000b-\u001f\u007f]/g;
  var socket = null;
  var retries = 0;
  var closedOnPurpose = false;

  function status(text) {
    if (!badge) return;
    badge.textContent = text;
    badge.hidden = !text;
  }

  function append(text, note) {
    var atBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 24;
    String(text).replace(/\r\n?/g, "\n").split("\n").forEach(function (line) {
      var row = document.createElement("span");
      row.textContent = line.replace(ESCAPES, "") + "\n";
      if (note) row.className = "gs-note";
      log.appendChild(row);
    });
    while (log.childNodes.length > MAX_LINES) log.removeChild(log.firstChild);
    if (atBottom) log.scrollTop = log.scrollHeight;
  }

  function fetchToken() {
    return fetch(tokenUrl, { credentials: "same-origin", headers: { Accept: "application/json" } })
      .then(function (response) {
        return response.json().then(function (body) {
          if (!response.ok) throw new Error(body && body.message ? body.message : "The console isn't available.");
          return body;
        });
      });
  }

  function send(event, args) {
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ event: event, args: args }));
    }
  }

  // ---------- Live state and usage ----------
  var stateTag = document.querySelector("[data-live-state]");
  var STATES = { running: "Running", starting: "Starting", stopping: "Stopping", offline: "Offline" };

  function showState(state) {
    if (!stateTag || !STATES[state]) return;
    stateTag.textContent = STATES[state];
    stateTag.setAttribute("data-state", state);
    if (state === "running") stateTag.setAttribute("data-complete", "");
    else stateTag.removeAttribute("data-complete");
  }

  function size(bytes) {
    var units = [["GiB", 1073741824], ["MiB", 1048576], ["KiB", 1024]];
    for (var i = 0; i < units.length; i++) {
      if (bytes >= units[i][1]) {
        var n = bytes / units[i][1];
        return (n < 10 ? n.toFixed(1) : n.toFixed(0)) + " " + units[i][0];
      }
    }
    return Math.round(bytes) + " B";
  }

  function showUsage(stats) {
    var values = [Math.round(stats.cpu_absolute || 0) + "%", size(stats.memory_bytes || 0), size(stats.disk_bytes || 0)];
    values.forEach(function (value, index) {
      var cell = document.querySelector('[data-meters] [data-meter="' + index + '"] [data-meter-used]');
      if (cell) cell.textContent = value;
    });
  }

  // ---------- The socket ----------
  function connect() {
    status("…");
    fetchToken().then(function (details) {
      socket = new WebSocket(details.socket);
      socket.addEventListener("open", function () { send("auth", [details.token]); });
      socket.addEventListener("message", function (message) {
        var data;
        try { data = JSON.parse(message.data); } catch (error) { return; }
        var args = data.args || [];
        switch (data.event) {
          case "auth success":
            retries = 0;
            status("");
            send("send logs", [null]);
            break;
          case "console output":
          case "install output":
            append(args[0] || "");
            break;
          case "daemon message":
          case "daemon error":
            append(args[0] || "", true);
            break;
          case "status":
            showState(args[0]);
            append("[" + (STATES[args[0]] || args[0]) + "]", true);
            break;
          case "stats":
            try { showUsage(JSON.parse(args[0])); } catch (error) { /* a malformed sample is skipped */ }
            break;
          case "token expiring":
          case "token expired":
            fetchToken().then(function (fresh) { send("auth", [fresh.token]); }).catch(function () {});
            break;
        }
      });
      socket.addEventListener("close", function () {
        if (closedOnPurpose) return;
        if (retries < 5) {
          retries += 1;
          status("…");
          setTimeout(connect, 2000 * retries);
        } else {
          status("Offline");
          append("The console lost its connection. Reload the page to try again.", true);
        }
      });
    }).catch(function (error) {
      status("Offline");
      append(error.message, true);
    });
  }

  window.addEventListener("pagehide", function () {
    closedOnPurpose = true;
    if (socket) socket.close();
  });
  connect();

  // ---------- Commands without a reload ----------
  var form = document.querySelector("[data-command-form]");
  var message = form && form.querySelector("[data-command-message]");
  var help = message ? message.textContent : "";
  if (form) {
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var input = form.querySelector('input[name="command"]');
      var text = input.value.trim();
      if (!text) { message.textContent = "Type a command first."; return; }
      fetch(form.action, {
        method: "POST",
        credentials: "same-origin",
        headers: { Accept: "application/json" },
        body: new FormData(form),
      }).then(function (response) {
        if (response.status === 204) {
          input.value = "";
          message.textContent = help;
          return;
        }
        return response.json().then(function (body) { message.textContent = body.message || help; });
      }).catch(function () {
        message.textContent = "The command wasn't sent. Try again.";
      });
    });
  }
})();
