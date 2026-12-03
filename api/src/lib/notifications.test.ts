import { describe, expect, it } from "vitest";
import { describeLoginContext } from "./notifications.js";

describe("describeLoginContext", () => {
    it("includes user agent and ip hint", () => {
        const msg = describeLoginContext("Mozilla/5.0", "203.0.113.1");
        expect(msg).toContain("Mozilla");
        expect(msg).toContain("203.0.113.1");
    });
});