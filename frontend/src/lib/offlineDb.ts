import { openDB } from "idb";

export interface OfflineTransaction {
  id: string;
  idempotency_key: string;
  entity_type: "patient" | "consultation" | "appointment";
  endpoint: string;
  method: "POST";
  payload: Record<string, unknown>;
  created_at: string;
  status: "pending" | "failed";
  error?: string;
}

const DB_NAME = "rhds_offline_db";
const STORE_NAME = "offline_queue";

async function getDb() {
  return openDB(DB_NAME, 1, {
    upgrade(db) {
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: "id" });
      }
    },
  });
}

export async function enqueueOfflineTransaction(
  entity_type: OfflineTransaction["entity_type"],
  endpoint: string,
  payload: Record<string, unknown>
): Promise<OfflineTransaction> {
  const db = await getDb();
  const txItem: OfflineTransaction = {
    id: crypto.randomUUID(),
    idempotency_key: `offline-${crypto.randomUUID()}`,
    entity_type,
    endpoint,
    method: "POST",
    payload,
    created_at: new Date().toISOString(),
    status: "pending",
  };
  await db.put(STORE_NAME, txItem);
  return txItem;
}

export async function listOfflineQueue(): Promise<OfflineTransaction[]> {
  if (typeof window === "undefined") return [];
  const db = await getDb();
  return db.getAll(STORE_NAME);
}

export async function removeOfflineTransaction(id: string): Promise<void> {
  const db = await getDb();
  await db.delete(STORE_NAME, id);
}

export async function flushOfflineQueue(
  poster: (endpoint: string, payload: Record<string, unknown>) => Promise<unknown>
): Promise<{ synced: number; failed: number }> {
  const items = await listOfflineQueue();
  let synced = 0;
  let failed = 0;

  for (const item of items) {
    try {
      await poster(item.endpoint, item.payload);
      await removeOfflineTransaction(item.id);
      synced += 1;
    } catch (err) {
      failed += 1;
      const db = await getDb();
      item.status = "failed";
      item.error = err instanceof Error ? err.message : "Sync failed";
      await db.put(STORE_NAME, item);
    }
  }

  return { synced, failed };
}
