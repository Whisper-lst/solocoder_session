import type { Event, APIResponse, SDKConfig } from "../types";
import * as logger from "../utils/logger";

interface TransportConfig {
  apiHost: string;
  apiPath: string;
  apiKey: string;
  maxRetries?: number;
  retryDelay?: number;
}

export class Transport {
  private config: TransportConfig;
  private inFlight: Map<string, Event[]> = new Map();
  private nextRequestId = 0;

  constructor(config: TransportConfig) {
    this.config = {
      maxRetries: 3,
      retryDelay: 1000,
      ...config,
    };
  }

  async send(events: Event[]): Promise<APIResponse> {
    const requestId = String(this.nextRequestId++);
    this.inFlight.set(requestId, events);

    try {
      const response = await this.makeRequest(events);
      this.inFlight.delete(requestId);
      return response;
    } catch (error) {
      this.inFlight.delete(requestId);
      throw error;
    }
  }

  async sendBatch(events: Event[]): Promise<APIResponse> {
    if (events.length === 0) {
      return { success: true, message: "No events to send" };
    }

    return this.send(events);
  }

  private async makeRequest(
    events: Event[],
    retryCount: number = 0
  ): Promise<APIResponse> {
    const url = `${this.config.apiHost}${this.config.apiPath}/product-analytics/events/batch`;

    const batch = {
      events,
      sent_at: new Date().toISOString(),
    };

    logger.debug(`Sending ${events.length} events to ${url}`);

    try {
      const response = await this.fetchWithTimeout(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-API-Key": this.config.apiKey,
        },
        body: JSON.stringify(batch),
        keepalive: true,
      });

      if (!response.ok) {
        const errorText = await response.text().catch(() => "");
        logger.error(
          `HTTP ${response.status}: ${response.statusText} - ${errorText}`
        );

        if (
          this.shouldRetry(response.status) &&
          retryCount < (this.config.maxRetries || 3)
        ) {
          logger.debug(
            `Retrying request (attempt ${retryCount + 1}/${this.config.maxRetries})`
          );
          await this.delay(
            (this.config.retryDelay || 1000) * Math.pow(2, retryCount)
          );
          return this.makeRequest(events, retryCount + 1);
        }

        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json().catch(() => ({}));
      return {
        success: true,
        message: `Sent ${events.length} events successfully`,
        data,
      };
    } catch (error) {
      logger.error("Request failed:", error);

      if (
        this.isNetworkError(error) &&
        retryCount < (this.config.maxRetries || 3)
      ) {
        logger.debug(
          `Retrying network error (attempt ${retryCount + 1}/${this.config.maxRetries})`
        );
        await this.delay(
          (this.config.retryDelay || 1000) * Math.pow(2, retryCount)
        );
        return this.makeRequest(events, retryCount + 1);
      }

      throw error;
    }
  }

  private async fetchWithTimeout(
    url: string,
    options: RequestInit,
    timeout: number = 10000
  ): Promise<Response> {
    const controller = new AbortController();
    const id = setTimeout(() => controller.abort(), timeout);

    try {
      const response = await fetch(url, {
        ...options,
        signal: controller.signal,
      });
      clearTimeout(id);
      return response;
    } catch (error) {
      clearTimeout(id);
      throw error;
    }
  }

  private shouldRetry(status: number): boolean {
    return (
      status === 408 ||
      status === 429 ||
      status >= 500
    );
  }

  private isNetworkError(error: any): boolean {
    return (
      error instanceof TypeError ||
      error.name === "AbortError" ||
      (error as Error).message?.includes("network")
    );
  }

  private delay(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  getInFlightCount(): number {
    return this.inFlight.size;
  }
}

export function createTransportFromConfig(
  config: SDKConfig
): Transport {
  return new Transport({
    apiHost: config.api_host || "https://api.productmanager.com",
    apiPath: config.api_path || "/api/v1",
    apiKey: config.api_key,
    maxRetries: config.max_retries,
    retryDelay: config.retry_delay,
  });
}
