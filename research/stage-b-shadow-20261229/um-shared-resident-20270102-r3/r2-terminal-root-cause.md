# UM R2 pre-connect self-exclusion

Actual metadata-only investigation confirmed the failure occurred before opening a WebSocket or initializing the new shared journal. The fresh directory, time and authorization preconditions were valid; launch began approximately 540 ms after the directory capture.

The independent preflight obtained the existing cooperative source fence. That operation persisted a fence file even after closing the lock descriptor. The exact inherited exclusion logic treats persisted fence names as prior source identities. Final directory replay then saw one additional exclusion, specifically its own newly selected product, and refused the prelock. The process exited 78. The old marker and capture are retained; they are not deleted or reused.

R3 correction: independent census only verifies the selected fence path is absent; it must never create it. The actual service alone first-creates the unchanged cooperative fence path after the valid proof using O_CREAT | O_EXCL | O_NOFOLLOW, verifies mode, owner and inode, holds flock and rechecks inode on reconnect. An existing or concurrently created marker refuses admission rather than being adopted. No relaxation of frozen scope or public directory freshness.
