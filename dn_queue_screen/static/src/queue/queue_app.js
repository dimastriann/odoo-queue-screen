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
        // this.state.queueList = [
        //     {id: "1_demo", name: "A001"},
        //     {id: "2_demo", name: "A002"},
        //     {id: "3_demo", name: "A003"},
        //     {id: "4_demo", name: "A004"},
        //     {id: "5_demo", name: "A005"},
        //     {id: "6_demo", name: "A006"},
        //     {id: "7_demo", name: "A007"},
        //     {id: "8_demo", name: "A008"},
        // ]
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
        if (!this.checkQueueExists(payload)) {
            this.state.queueList.unshift(payload);
        } else {
            this.removeQueue(payload);
            this.state.queueList.unshift(payload);
        }
        if (this.state.queueList.length >= 7){
            this.state.queueList.pop();
        }
        const audio = new Audio("/point_of_sale/static/src/sounds/notification.mp3")
        audio.play()
    }

    actionQueueSkip(payload){
        console.info("payload skip", payload)
        if (!this.checkQueueExists(payload)) {
            return null;
        }
        this.removeQueue(payload);
        this.state.queueList.push(payload);
    }

    actionQueueDone(payload){
        console.info("payload done", payload)
        if(!this.checkQueueExists(payload)) {
            return null;
        }
        return this.removeQueue(payload);
    }

    removeQueue(payload){
        const payloadIndex = this.state.queueList.findIndex(queue => queue.id === payload.id);
        this.state.queueList.splice(payloadIndex, 1);
    }

    checkQueueExists(payload){
        return this.state.queueList.find(q => q.id === payload.id);
    }
}

QueueScreen.template = "dn_queue_screen.QueueScreen";
QueueScreen.props = {description: {type: String, optional: true}};
