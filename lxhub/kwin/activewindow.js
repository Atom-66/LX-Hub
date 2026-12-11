// Reports the active window to LX-Hub over D-Bus.
// Loaded at runtime by lxhub/context.py, which fills in SERVICE and IFACE.
const SERVICE = "%SERVICE%";
const IFACE = "%IFACE%";
let watched = null;

function report(window) {
    callDBus(SERVICE, "/Context", IFACE, "ActiveWindow",
             window ? String(window.resourceClass || "") : "",
             window ? String(window.caption || "") : "",
             window && window.pid ? String(window.pid) : "");
}

function captionChanged() {
    report(workspace.activeWindow);
}

function activated(window) {
    if (watched) {
        try {
            watched.captionChanged.disconnect(captionChanged);
        } catch (e) {
            // the previous window is already gone
        }
    }
    watched = window;
    if (window) {
        window.captionChanged.connect(captionChanged);
    }
    report(window);
}

workspace.windowActivated.connect(activated);
activated(workspace.activeWindow);
