/** @odoo-module **/

/**
 * Apply one server queue event to reactive display state.
 *
 * @param {{ queueList: Array, activeQueue: Object }} state
 * @param {string} eventType
 * @param {Object} payload
 * @param {number} historyLimit
 * @returns {boolean} whether the event was accepted
 */
export function applyQueueEvent(state, eventType, payload = {}, historyLimit = 7) {
    const limit = Math.max(1, Number.parseInt(historyLimit, 10) || 7);
    if (eventType === "queue_reset") {
        state.queueList.splice(0);
        state.activeQueue = {};
        return true;
    }
    if (!Number.isInteger(payload.id)) {
        return false;
    }

    const existingIndex = state.queueList.findIndex((queue) => queue.id === payload.id);
    if (eventType === "queue_call") {
        if (existingIndex !== -1) {
            state.queueList.splice(existingIndex, 1);
        }
        state.queueList.unshift({ ...payload });
        state.queueList.splice(limit);
        state.activeQueue = { ...payload };
        return true;
    }
    if (eventType === "queue_skip") {
        if (existingIndex === -1) {
            state.queueList.push({ ...payload });
            state.queueList.splice(limit);
        } else {
            state.queueList.splice(existingIndex, 1, { ...payload });
        }
        if (state.activeQueue.id === payload.id) {
            state.activeQueue = {};
        }
        return true;
    }
    if (eventType === "queue_done" || eventType === "queue_cancel") {
        if (existingIndex !== -1) {
            state.queueList.splice(existingIndex, 1);
        }
        if (state.activeQueue.id === payload.id) {
            state.activeQueue = {};
        }
        return true;
    }
    return false;
}
