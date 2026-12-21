# vehicles-lifecycle

- Time (Asia/Tehran): 2026-11-25T20:42:58.084491+03:30
- URL: http://localhost:5174
- Result: PASS
- Backend: original vehicles-development cd0eab6; disposable SQLite and original seed catalog.

Original API: register/login, server catalog, create exact five-field payload with Persian/Arabic digit normalization, leading zeros, server list after reload; no local vehicle storage.

Edit prefills saved brand/model/plate, blocks unchanged PATCH, sends only changed plate_region or model_id, and resets the old model on brand change.

No horizontal overflow at 320/390/1024/1440/1920; screenshot artifacts saved. Booking uses real vehicle labels. Delete requires confirmation, cancellation preserves the car, failed delete preserves it, successful 204 delete persists after reload.
