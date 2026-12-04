import { describe, it, expect } from "vitest";
import {
  BLOCK_COUNT,
  GLOBAL_CHANGED_RATIO,
  MIN_CHANGED_RATIO,
  blockMeans,
  changedRatio,
  computeBoundingBox,
  meanDifference,
} from "../app/lib/motion";
import { makeFrame } from "./frames";

describe("motion analysis", () => {
  it("averages the gray level of each 8x8 block", () => {
    const means = blockMeans(makeFrame({ base: 100, texture: 40 }));

    expect(means).toHaveLength(BLOCK_COUNT);
    expect(new Set(Array.from(means))).toEqual(new Set([100, 140]));
  });

  it("reports no change between identical frames", () => {
    const a = blockMeans(makeFrame());
    const b = blockMeans(makeFrame());

    expect(changedRatio(a, b, 5)).toBe(0);
    expect(meanDifference(a, b)).toBe(0);
  });

  it("sees a small object as a small fraction of the frame", () => {
    const empty = blockMeans(makeFrame());
    const withDie = blockMeans(makeFrame({ blobs: [{ x: 40, y: 40 }] }));

    const ratio = changedRatio(empty, withDie, 15);
    expect(ratio).toBeGreaterThanOrEqual(MIN_CHANGED_RATIO);
    expect(ratio).toBeLessThan(GLOBAL_CHANGED_RATIO);
  });

  it("sees a shaken camera (textured background shifted) as a global change", () => {
    const still = blockMeans(makeFrame());
    const shaken = blockMeans(makeFrame({ shiftX: 4 }));

    expect(changedRatio(still, shaken, 15)).toBeGreaterThanOrEqual(GLOBAL_CHANGED_RATIO);
  });

  it("sees a lighting jump as a global change", () => {
    const still = blockMeans(makeFrame());
    const brighter = blockMeans(makeFrame({ brightness: 50 }));

    expect(changedRatio(still, brighter, 15)).toBe(1);
    expect(meanDifference(still, brighter)).toBeCloseTo(50);
  });

  it("ignores changes below the sensitivity threshold", () => {
    const still = blockMeans(makeFrame());
    const slightly = blockMeans(makeFrame({ brightness: 10 }));

    expect(changedRatio(still, slightly, 15)).toBe(0);
    expect(changedRatio(still, slightly, 5)).toBe(1);
  });

  describe("computeBoundingBox", () => {
    it("returns null when there is no change between frames", () => {
      const a = blockMeans(makeFrame());
      const b = blockMeans(makeFrame());

      expect(computeBoundingBox(a, b, 15)).toBeNull();
    });

    it("returns null on global changes (shaken camera or lighting jump)", () => {
      const still = blockMeans(makeFrame());
      const shaken = blockMeans(makeFrame({ shiftX: 4 }));
      const brighter = blockMeans(makeFrame({ brightness: 50 }));

      expect(computeBoundingBox(still, shaken, 15)).toBeNull();
      expect(computeBoundingBox(still, brighter, 15)).toBeNull();
    });

    it("computes a normalized bounding box with padding for a detected die blob", () => {
      const empty = blockMeans(makeFrame());
      // Blob 16x16 em (40, 40)
      const withDie = blockMeans(makeFrame({ blobs: [{ x: 40, y: 40, size: 16 }] }));

      const box = computeBoundingBox(empty, withDie, 15, 0.3);
      expect(box).not.toBeNull();
      if (!box) return;

      // O blob está em x=40 (25% de 160) e y=40 (33% de 120)
      expect(box.x).toBeGreaterThan(0.15);
      expect(box.x).toBeLessThan(0.35);
      expect(box.y).toBeGreaterThan(0.15);
      expect(box.y).toBeLessThan(0.45);
      expect(box.width).toBeGreaterThan(0.1);
      expect(box.width).toBeLessThan(0.6);
      expect(box.height).toBeGreaterThan(0.1);
      expect(box.height).toBeLessThan(0.6);
    });

    it("clamps bounding box within [0, 1] borders when blob is near corner", () => {
      const empty = blockMeans(makeFrame());
      const withDieNearBorder = blockMeans(makeFrame({ blobs: [{ x: 4, y: 4, size: 16 }] }));

      const box = computeBoundingBox(empty, withDieNearBorder, 15, 0.4);
      expect(box).not.toBeNull();
      if (!box) return;

      expect(box.x).toBeGreaterThanOrEqual(0);
      expect(box.y).toBeGreaterThanOrEqual(0);
      expect(box.x + box.width).toBeLessThanOrEqual(1);
      expect(box.y + box.height).toBeLessThanOrEqual(1);
    });
  });
});
