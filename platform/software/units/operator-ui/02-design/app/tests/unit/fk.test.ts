// SW-UI renders the arm from SW-ORC's kinematics (owner direction 2026-12-15): every URDF link frame the vendor
// meshes are modelled in must map local -> bench exactly as SW-ORC fk_frames does, within 0.1 mm, for park and random
// poses. Link1..link6 use the streamed arm.bodies poses; base_link is derived from link1 and J1 (twin/math.ts).
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { apply, baseFromLink1 } from "@/twin/math";

interface Case {
  q_deg: number[];
  bodies: Record<string, number[]>;
  links: Record<string, Array<{ local: [number, number, number]; bench: [number, number, number] }>>;
}
const fx = JSON.parse(readFileSync(resolve(__dirname, "../fixtures/fk_poses.json"), "utf8")) as { cases: Case[] };

describe("UI link transforms = SW-ORC forward kinematics", () => {
  it("has park and random poses", () => {
    expect(fx.cases.length).toBeGreaterThanOrEqual(6);
    expect(fx.cases[0]!.q_deg).toEqual([0, -75, -10, 70, 0, 0]);
  });
  for (const [i, c] of fx.cases.entries()) {
    it(`pose ${i} ${JSON.stringify(c.q_deg)}: every link within 0.1 mm`, () => {
      for (const [link, pts] of Object.entries(c.links)) {
        const m = link === "base_link" ? baseFromLink1(c.bodies.link1!, c.q_deg[0]!) : c.bodies[link]!;
        for (const p of pts) {
          const got = apply(m, p.local);
          const err = Math.hypot(got[0] - p.bench[0], got[1] - p.bench[1], got[2] - p.bench[2]);
          expect(err, `${link} ${JSON.stringify(p.local)}`).toBeLessThan(0.1);
        }
      }
    });
  }
});
