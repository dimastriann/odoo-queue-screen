import {Component, whenReady} from "@odoo/owl";
import {session} from "@web/session";
import { mountComponent } from "@web/env";

import {QueueScreen} from "@dn_queue_screen/queue/queue_app";


(async function startQueueApp(){
    odoo.info = {
        db: session.db,
        server_version: session.server_version,
        server_version_info: session.server_version_info,
        isEnterprise: session.server_version_info?.slice(-1)[0] === "e",
    };
    await whenReady();
    const app = await mountComponent(QueueScreen, document.body, {name: "Queue Screen"});
    const { env } = app;
    Component.env = env;
    // const classList = document.body.classList;
    // if (localization.direction === "rtl") {
    //     classList.add("o_rtl");
    // }
    // if (user.userId === 1) {
    //     classList.add("o_is_superuser");
    // }
    // if (env.debug) {
    //     classList.add("o_debug");
    // }
    // if (hasTouch()) {
    //     classList.add("o_touch_device");
    // }
})();