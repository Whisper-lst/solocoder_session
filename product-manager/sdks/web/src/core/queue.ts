import type { QueueItem, QueueStats, Event } from "../types";
import { getBestStorage } from "../utils/storage";
import * as logger from "../utils/logger";
import { generateUUID } from "../utils/uuid";

const STORAGE_KEY = "event_queue";
const MAX_QUEUE_SIZE = 10000;

export class EventQueue {
  private queue: QueueItem[] = [];
  private inFlight: QueueItem[] = [];
  private storage = getBestStorage();
  private maxQueueSize: number;

  constructor(maxQueueSize: number = MAX_QUEUE_SIZE) {
    this.maxQueueSize = maxQueueSize;
    this.loadFromStorage();
  }

  enqueue(event: Event): QueueItem {
    const item: QueueItem = {
      id: generateUUID(),
      event,
      timestamp: Date.now(),
      attempts: 0,
    };

    if (this.queue.length >= this.maxQueueSize) {
      logger.warn(
        "Event queue is full, dropping oldest event:",
        this.queue[0]?.event.event_name
      );
      this.queue.shift();
    }

    this.queue.push(item);
    this.saveToStorage();

    logger.debug("Enqueued event:", event.event_name);
    return item;
  }

  dequeue(count: number = 1): QueueItem[] {
    const items: QueueItem[] = [];

    for (let i = 0; i < count && this.queue.length > 0; i++) {
      const item = this.queue.shift()!;
      this.inFlight.push(item);
      items.push(item);
    }

    if (items.length > 0) {
      this.saveToStorage();
    }

    return items;
  }

  getBatch(size: number = 20): QueueItem[] {
    return this.queue.slice(0, size);
  }

  markAsSent(ids: string[]): void {
    for (const id of ids) {
      const index = this.inFlight.findIndex((item) => item.id === id);
      if (index > -1) {
        this.inFlight.splice(index, 1);
      }
    }
    this.saveToStorage();
  }

  markAsFailed(ids: string[], retry: boolean = true): void {
    for (const id of ids) {
      const index = this.inFlight.findIndex((item) => item.id === id);
      if (index > -1) {
        const item = this.inFlight[index];
        this.inFlight.splice(index, 1);

        if (retry) {
          item.attempts++;
          item.last_attempt = Date.now();

          if (item.attempts <= 3) {
            this.queue.push(item);
            logger.debug(
              `Requeued event ${item.id} (attempt ${item.attempts})`
            );
          } else {
            logger.warn(
              `Dropping event ${item.id} after ${item.attempts} attempts`
            );
          }
        }
      }
    }
    this.saveToStorage();
  }

  requeueInFlight(): void {
    while (this.inFlight.length > 0) {
      const item = this.inFlight.pop()!;
      item.attempts++;
      this.queue.push(item);
    }
    this.saveToStorage();
  }

  clear(): void {
    this.queue = [];
    this.inFlight = [];
    this.saveToStorage();
  }

  getStats(): QueueStats {
    return {
      total: this.queue.length + this.inFlight.length,
      queued: this.queue.length,
      in_flight: this.inFlight.length,
      failed: 0,
    };
  }

  isEmpty(): boolean {
    return this.queue.length === 0;
  }

  size(): number {
    return this.queue.length;
  }

  private loadFromStorage(): void {
    try {
      const data = this.storage.get(STORAGE_KEY);
      if (data) {
        const parsed = JSON.parse(data);
        if (Array.isArray(parsed.queue)) {
          this.queue = parsed.queue;
        }
        if (Array.isArray(parsed.inFlight)) {
          this.requeueInFlight();
        }
        logger.debug(`Loaded ${this.queue.length} events from storage`);
      }
    } catch (e) {
      logger.error("Failed to load queue from storage:", e);
      this.queue = [];
    }
  }

  private saveToStorage(): void {
    try {
      const data = {
        queue: this.queue,
        inFlight: this.inFlight,
      };
      this.storage.set(STORAGE_KEY, JSON.stringify(data));
    } catch (e) {
      logger.error("Failed to save queue to storage:", e);
    }
  }
}
