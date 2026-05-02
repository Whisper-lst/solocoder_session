/**
 * UUID 生成工具
 */

const hexLookup: Record<string, string> = {};
for (let i = 0; i < 256; i++) {
  hexLookup[i] = (i + 0x100).toString(16).substring(1);
}

/**
 * 生成 UUID v4
 */
export const generateUUID = (): string => {
  if (typeof crypto !== "undefined" && crypto.getRandomValues) {
    const buffer = new Uint8Array(16);
    crypto.getRandomValues(buffer);

    buffer[6] = (buffer[6] & 0x0f) | 0x40;
    buffer[8] = (buffer[8] & 0x3f) | 0x80;

    return bytesToUUID(buffer);
  }

  return generateUUIDFallback();
};

const bytesToUUID = (bytes: Uint8Array): string => {
  return [
    hexLookup[bytes[0]] + hexLookup[bytes[1]],
    hexLookup[bytes[2]] + hexLookup[bytes[3]],
    hexLookup[bytes[4]] + hexLookup[bytes[5]],
    hexLookup[bytes[6]] + hexLookup[bytes[7]],
    hexLookup[bytes[8]] + hexLookup[bytes[9]],
    hexLookup[bytes[10]] + hexLookup[bytes[11]],
    hexLookup[bytes[12]] + hexLookup[bytes[13]],
    hexLookup[bytes[14]] + hexLookup[bytes[15]],
  ].join("-");
};

const generateUUIDFallback = (): string => {
  const d =
    typeof Date !== "undefined" && Date.now
      ? Date.now()
      : new Date().getTime();

  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
    const r = (d + Math.random() * 16) % 16 | 0;
    return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
  });
};

/**
 * 生成短 ID
 */
export const generateShortId = (length: number = 8): string => {
  const chars =
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
  let result = "";

  if (typeof crypto !== "undefined" && crypto.getRandomValues) {
    const values = new Uint32Array(length);
    crypto.getRandomValues(values);

    for (let i = 0; i < length; i++) {
      result += chars[values[i] % chars.length];
    }
  } else {
    for (let i = 0; i < length; i++) {
      result += chars[Math.floor(Math.random() * chars.length)];
    }
  }

  return result;
};

/**
 * 验证是否为有效 UUID
 */
export const isValidUUID = (uuid: string): boolean => {
  const uuidRegex =
    /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
  return uuidRegex.test(uuid);
};
