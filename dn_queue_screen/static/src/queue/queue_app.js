import { Component, onMounted, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { rpc } from "@web/core/network/rpc";
import { useService } from "@web/core/utils/hooks";
import { session } from "@web/session";

import { applyQueueEvent } from "@dn_queue_screen/queue/queue_state";

export class QueueScreen extends Component {
    setup() {
        this.busService = useService("bus_service");
        this.queueChannel = session.access_token;
        this.channelId = session.channel_id;
        this.historyLimit = session.queue_history_limit || 7;
        this.notificationTypes = [
            "queue_call",
            "queue_skip",
            "queue_done",
            "queue_cancel",
            "queue_reset",
        ];
        this.subscriptions = [];
        this.onBusReconnect = this.reloadQueueState.bind(this);
        this.state = useState({
            queueList: session.queue_list || [],
            clock: this.timeNow,
            activeQueue: session.active_queue || {},
        });

        onWillStart(() => this.onWillStart());
        onMounted(() => this.onMounted());
        onWillUnmount(() => this.onWillUnmount());
    }

    get timeNow() {
        return new Date().toLocaleTimeString("id-ID").replace(/\./g, ":");
    }

    get actionQueueMap() {
        return {
            queue_call: (payload) => this.actionQueueCall(payload),
            queue_skip: (payload) => this.actionQueueSkip(payload),
            queue_done: (payload) => this.actionQueueDone(payload),
            queue_cancel: (payload) => this.actionQueueCancel(payload),
            queue_reset: (payload) => this.actionQueueReset(payload),
        };
    }

    get bgScreenColor() {
        return session.background_color || "#ffffff";
    }

    get headerStyle() {
        const {
            header_font_color = "#ffffff",
            background_header_color = "#000000",
        } = session;
        return `background-color: ${background_header_color}; color: ${header_font_color}`;
    }

    get footerStyle() {
        const {
            footer_font_color = "#ffffff",
            background_footer_color = "#000000",
        } = session;
        return `background-color: ${background_footer_color}; color: ${footer_font_color}`;
    }

    async onWillStart() {
        this.busService.addEventListener("BUS:RECONNECT", this.onBusReconnect);
        await this.busService.addChannel(this.queueChannel);
        const actionQueueMap = this.actionQueueMap;
        for (const notification of this.notificationTypes) {
            const callback = actionQueueMap[notification];
            const notificationType = `${this.queueChannel}-${notification}`;
            this.busService.subscribe(notificationType, callback);
            this.subscriptions.push([notificationType, callback]);
        }
    }

    onMounted() {
        this.clockInterval = setInterval(() => this.setClockNow(), 1000);
    }

    onWillUnmount() {
        clearInterval(this.clockInterval);
        for (const [notificationType, callback] of this.subscriptions) {
            this.busService.unsubscribe(notificationType, callback);
        }
        this.busService.removeEventListener("BUS:RECONNECT", this.onBusReconnect);
        this.busService.deleteChannel(this.queueChannel);
    }

    setClockNow() {
        this.state.clock = this.timeNow;
    }

    async reloadQueueState() {
        const route = `/queue-screen/data/${this.channelId}/${this.queueChannel}`;
        try {
            const data = await rpc(route);
            this.historyLimit = data.queue_history_limit || this.historyLimit;
            this.state.queueList.splice(0, this.state.queueList.length, ...data.queue_list);
            this.state.activeQueue = data.active_queue || {};
        } catch {
            // The bus keeps reconnecting; a later reconnect will retry restoration.
        }
    }

    actionQueueCall(payload) {
        if (applyQueueEvent(this.state, "queue_call", payload, this.historyLimit)) {
            this.playNotificationSound();
        }
    }

    actionQueueSkip(payload) {
        applyQueueEvent(this.state, "queue_skip", payload, this.historyLimit);
    }

    actionQueueDone(payload) {
        applyQueueEvent(this.state, "queue_done", payload, this.historyLimit);
    }

    actionQueueCancel(payload) {
        applyQueueEvent(this.state, "queue_cancel", payload, this.historyLimit);
    }

    actionQueueReset(payload) {
        applyQueueEvent(this.state, "queue_reset", payload, this.historyLimit);
    }

    playNotificationSound() {
        try {
            const AudioContext = window.AudioContext || window.webkitAudioContext;
            if (!AudioContext) {
                return;
            }
            const audioContext = new AudioContext();
            const oscillator = audioContext.createOscillator();
            const gain = audioContext.createGain();
            oscillator.frequency.setValueAtTime(880, audioContext.currentTime);
            gain.gain.setValueAtTime(0.15, audioContext.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.001, audioContext.currentTime + 0.3);
            oscillator.connect(gain);
            gain.connect(audioContext.destination);
            oscillator.addEventListener("ended", () => audioContext.close(), { once: true });
            oscillator.start();
            oscillator.stop(audioContext.currentTime + 0.3);
        } catch {
            // Browsers may block audio until the display receives user input.
        }
    }
}

QueueScreen.template = "dn_queue_screen.QueueScreen";
QueueScreen.props = { description: { type: String, optional: true } };
