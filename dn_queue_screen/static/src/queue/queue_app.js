import {Component, useState, onMounted, onWillUnmount, onWillStart} from "@odoo/owl";
import {useService} from "@web/core/utils/hooks";
import {session} from "@web/session";


export class QueueScreen extends Component {
    setup() {
        super.setup();
        this.busService = useService("bus_service");
        // this.channelId = session.channel_id;
        this.queueChannel = session.access_token;
        this.notificationTypes = ["queue_call", "queue_skip", "queue_done"];
        this.state = useState({
            queueList: [],
            clock: this.timeNow,
            activeQueue: {}
        })
        // getOnNotified(this.busService, this.queueChannel)(
        //     "update_queue_screen", this.updateQueueList.bind(this),
        // )

        onWillStart(this.onWillStart);
        onMounted(this.onMounted);
        onWillUnmount(this.onWillUnmount);
    }

    get timeNow() {
        return new Date().toLocaleTimeString("id-ID").replace(/\./g, ":");
    }

    get actionQueueMap(){
        return {
            queue_call: this.actionQueueCall.bind(this),
            queue_skip: this.actionQueueSkip.bind(this),
            queue_done: this.actionQueueDone.bind(this),
        }
    }

    // Getter for UI config
    get bgScreenColor(){
        return session.background_color || "#ffffff";
    }

    get headerStyle(){
        const {header_font_color="#ffffff", background_header_color = "#000000"} = session;
        return `background-color: ${background_header_color}; color: ${header_font_color}`;
    }

    get footerStyle(){
        const {footer_font_color="#ffffff", background_footer_color = "#000000"} = session;
        return `background-color: ${background_footer_color}; color: ${footer_font_color}`;
    }

    async onWillStart() {
        await this.busService.addChannel(this.queueChannel);
        this.notificationTypes.forEach((notification) => {
            const callback = this.actionQueueMap[notification];
            this.busService.subscribe(`${this.queueChannel}-${notification}`, callback)
        })
        this.state.queueList = [
            {id: 1, name: "A001"},
            {id: 2, name: "A002"},
            {id: 3, name: "A003"},
            {id: 4, name: "A004"},
            {id: 5, name: "A005"},
            {id: 6, name: "A006"},
            {id: 7, name: "A007"},
            {id: 8, name: "A008"},
        ]
        return Promise.resolve();
    }

    onMounted() {
        this.clockInt = setInterval(() => this.setClockNow(), 1000);
    }

    onWillUnmount() {
        clearInterval(this.clockInt);
    }

    setClockNow() {
        this.state.clock = this.timeNow;
    }

    actionQueueCall(payload){
        console.info("payload call", payload);
        // this.state.queueList.unshift(payload);
        const audio = new Audio("/point_of_sale/static/src/sounds/notification.mp3")
        audio.play()
    }

    actionQueueSkip(payload){
        console.info("payload skip", payload)
    }

    actionQueueDone(payload){
        console.info("payload done", payload)
    }
}

QueueScreen.template = "dn_queue_screen.QueueScreen";

// Add Channel and Subscribe
export function getOnNotified(bus, channel) {
    if (!channel || typeof channel !== "string") {
        return () => false;
    }

    bus.addChannel(channel);
    return (notif, callback) => bus.subscribe(`${channel}-${notif}`, callback);
}
