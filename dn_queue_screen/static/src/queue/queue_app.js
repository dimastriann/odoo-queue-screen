import {Component, useState, onMounted, onWillUnmount, onWillStart} from "@odoo/owl";
import {useService} from "@web/core/utils/hooks";


export class QueueScreen extends Component {
    setup() {
        super.setup();
        this.busService = useService("bus_service");
        this.state = useState({
            queueList: [],
            clock: this.timeNow,
            activeQueue: {}
        })
        getOnNotified(this.busService, "queue.screen.channel")(
            "update_queue_screen", this.updateQueueList.bind(this),
        )

        onWillStart(this.onWillStart);
        onMounted(this.onMounted);
        onWillUnmount(this.onWillUnmount);
    }

    get timeNow() {
        return new Date().toLocaleTimeString("id-ID").replace(/\./g, ":");
    }

    async onWillStart() {
        this.state.queueList = [
            {id: 1, name: "A001"},
            {id: 2, name: "A002"},
            {id: 3, name: "A003"},
            {id: 4, name: "A004"},
            {id: 5, name: "A005"},
            {id: 6, name: "A006"},
            // {id: 7, name: "A007"},
            // {id: 8, name: "A008"},
            // {id: 9, name: "A009"},
            // {id: 10, name: "A010"},
            // {id: 11, name: "A011"},
            // {id: 12, name: "A012"},
        ]
        // await this.busService.addChannel("queue.screen.channel");
        // this.busService.subscribe("queue.screen.channel/1", (payload) => {
        //     console.info("this", this)
        //     console.info("payload", payload)
        // })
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

    updateQueueList(payload){
        this.state.queueList.push(payload);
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
