import type { LabeledZigZagSwing, ZigZagSwing } from "@/lib/zigzag/types";

export function labelZigZagSwings(swings: readonly ZigZagSwing[]): LabeledZigZagSwing[] {
  let previousHigh: number | null = null;
  let previousLow: number | null = null;

  return [...swings]
    .sort((left, right) => Date.parse(left.pivot_time) - Date.parse(right.pivot_time))
    .map((swing) => {
      if (swing.kind === "high") {
        const structureLabel = previousHigh == null ? "H" : swing.price > previousHigh ? "HH" : "LH";
        previousHigh = swing.price;
        return { ...swing, structure_label: structureLabel };
      }

      const structureLabel = previousLow == null ? "L" : swing.price > previousLow ? "HL" : "LL";
      previousLow = swing.price;
      return { ...swing, structure_label: structureLabel };
    });
}
