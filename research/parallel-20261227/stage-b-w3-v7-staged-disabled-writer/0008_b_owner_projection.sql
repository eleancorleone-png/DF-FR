-- Separate research-only read projection, same Site DB, never an economic ledger.
CREATE TABLE b_owner_projection (
 lineage TEXT NOT NULL,
 epoch INTEGER NOT NULL CHECK(epoch=1),
 revision INTEGER NOT NULL CHECK(revision=1),
 envelope TEXT NOT NULL,
 envelope_sha TEXT NOT NULL,
 content_sha TEXT NOT NULL,
 source_ms INTEGER NOT NULL,
 received_ms INTEGER NOT NULL CHECK(received_ms>=source_ms),
 PRIMARY KEY(lineage,epoch,revision),
 UNIQUE(lineage,epoch,content_sha)
);
