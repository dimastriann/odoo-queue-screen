import { describe, expect, test } from "@odoo/hoot";

import { applyQueueEvent } from "@dn_queue_screen/queue/queue_state";

function makeState(queueList = [], activeQueue = {}) {
    return { queueList, activeQueue };
}

describe("queue display event state", () => {
    test("call updates active queue, deduplicates, and caps history", () => {
        const state = makeState([
            { id: 1, name: "A001" },
            { id: 2, name: "A002" },
            { id: 3, name: "A003" },
        ]);

        expect(applyQueueEvent(state, "queue_call", { id: 2, name: "A002" }, 3)).toBe(
            true
        );
        expect(state.activeQueue.id).toBe(2);
        expect(state.queueList.map((queue) => queue.id)).toEqual([2, 1, 3]);

        applyQueueEvent(state, "queue_call", { id: 4, name: "A004" }, 3);
        expect(state.queueList.map((queue) => queue.id)).toEqual([4, 2, 1]);
    });

    test("skip preserves history position and clears the active queue", () => {
        const state = makeState(
            [
                { id: 1, state: "on_call" },
                { id: 2, state: "on_call" },
            ],
            { id: 1, state: "on_call" }
        );

        applyQueueEvent(state, "queue_skip", { id: 1, state: "skip" }, 7);

        expect(state.activeQueue).toEqual({});
        expect(state.queueList).toEqual([
            { id: 1, state: "skip" },
            { id: 2, state: "on_call" },
        ]);
    });

    test("done and cancel remove matching records", () => {
        const state = makeState(
            [
                { id: 1 },
                { id: 2 },
            ],
            { id: 1 }
        );

        applyQueueEvent(state, "queue_done", { id: 1 }, 7);
        applyQueueEvent(state, "queue_cancel", { id: 2 }, 7);

        expect(state.queueList).toEqual([]);
        expect(state.activeQueue).toEqual({});
    });

    test("reset clears all display state", () => {
        const state = makeState([{ id: 1 }], { id: 1 });

        expect(applyQueueEvent(state, "queue_reset")).toBe(true);
        expect(state).toEqual({ queueList: [], activeQueue: {} });
    });

    test("unknown events and malformed payloads are ignored", () => {
        const state = makeState([{ id: 1 }], { id: 1 });

        expect(applyQueueEvent(state, "queue_unknown", { id: 1 })).toBe(false);
        expect(applyQueueEvent(state, "queue_call", { id: "1" })).toBe(false);
        expect(state).toEqual({ queueList: [{ id: 1 }], activeQueue: { id: 1 } });
    });
});
