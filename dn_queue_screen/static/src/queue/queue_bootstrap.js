(function bootstrapQueueScreen() {
    "use strict";

    const sessionElement = document.querySelector('meta[name="queue-screen-session"]');
    if (!sessionElement) {
        throw new Error("Queue screen session data is missing.");
    }
    window.odoo = JSON.parse(sessionElement.content);
})();
