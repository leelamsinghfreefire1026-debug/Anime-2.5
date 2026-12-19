import fs from "node:fs";
import path from "node:path";
import { evalPipe } from "bonedry-3d";

const outputDir = path.resolve(process.argv[2] || "output/bonedry");
fs.mkdirSync(outputDir, { recursive: true });

const { result, artifacts } = await evalPipe(
  `rig = biped_rig("anime_ai_original", res=36, stiffness=0.55, cor=true, mode="cor")
clip = rig
  | animate(name="walk", duration=1.0, fps=30, loop=true)
  | walk_cycle(speed=1.35, stride=0.68, step_height=0.11, bounce=0.04)
  | lint(swept_collision=false, foot_slide=true, skin_collapse=true)`,
  { strict: true, out: ["anime-ai-bonedry-walk.png", "anime-ai-bonedry-walk.glb"] }
);

const glb = artifacts.find((item) => item.path === "anime-ai-bonedry-walk.glb");
if (!glb || glb.bytes.length < 16) throw new Error("BoneDry did not produce a non-empty GLB");
if (Buffer.from(glb.bytes.slice(0, 4)).toString("ascii") !== "glTF") {
  throw new Error("BoneDry output is not a GLB file");
}
fs.writeFileSync(path.join(outputDir, "anime-ai-bonedry-walk.glb"), Buffer.from(glb.bytes));
const preview = artifacts.find((item) => item.path === "anime-ai-bonedry-walk.png");
if (preview) fs.writeFileSync(path.join(outputDir, "anime-ai-bonedry-walk.png"), Buffer.from(preview.bytes));
fs.writeFileSync(path.join(outputDir, "result.json"), JSON.stringify(result, null, 2));
console.log(JSON.stringify({ output: path.join(outputDir, "anime-ai-bonedry-walk.glb"), bytes: glb.bytes.length, result }, null, 2));
