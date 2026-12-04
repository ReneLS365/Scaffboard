'use strict';
const caseRecords = new Map();
let notifyCase = false;
function changedCase() {
    if (notifyCase) return;
    notifyCase = true;
    queueMicrotask(() => {
        notifyCase = false;
        parent.scaffboard.changed();
    });
}
const localStorage = {
    get length() { return caseRecords.size; },
    key(index) { return [...caseRecords.keys()][index] ?? null; },
    getItem(key) { return caseRecords.get(key) ?? null; },
    setItem(key, value) {
        if (caseRecords.get(key) === String(value)) return;
        caseRecords.set(key, String(value));
        changedCase();
    },
    removeItem(key) { if (caseRecords.delete(key)) changedCase(); }
};
