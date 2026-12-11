// The codebook: one fixed visual code per person and per recurring item of a project, so the same code means the same
// thing in every shot and every clip. A code is a loud colour and a pattern. People are always diagonal stripes (the
// striped pill); items are checks, dots, bands or solid, painted on the item's own rough shape. The prompt names every
// code (tools/seedance/codebook.py writes those lines from the same file), so the video model is told what each code is,
// and the code itself is only a label: it carries where the thing is, how big it is and which way it turns.
//
// The file (JSON) is passed with `node render.mjs ... --codebook <file>` (or `tools/render-pill.sh <ID> --codebook <file>`).
// An entry's id is the actor id in the template (ActorSpec.id), or the id given to a set piece with `coded(obj, id)`;
// `also` lists more ids that are the same real thing (a coat worn in one shot and lying on a table in the next).
// The colours and pattern names live in codebook-palette.json, shared with render.mjs and tools/seedance/codebook.py.
import * as THREE from "three";
import PAL from "./codebook-palette.json";

/** the loud colours a code can take (the first seven are the stand-in colours the gallery prompts already use) */
export const PALETTE = PAL.colors as Record<string, string>;
/** the second colour of every pattern (the near-black of the stand-in stripes) */
export const CODE_DARK = PAL.dark;
export type CodePattern = "stripes" | "checks" | "dots" | "bands" | "solid";

export type CodeEntry = {
  id: string; also?: string[]; kind: "person" | "item"; name: string; color: string; pattern?: CodePattern;
  /** what it really is, for the prompt (not used by the engine) */ real?: string;
  /** its reference picture, for the prompt (not used by the engine) */ ref?: string; ref_use?: string;
};
export type Codebook = { project?: string; entries: CodeEntry[] };

let BOOK = new Map<string, CodeEntry>();
/** set the project's codebook (from the render's input props); an empty or missing book leaves every render as it was */
export function setCodebook(cb?: Codebook | null) {
  BOOK = new Map();
  for (const e of cb?.entries ?? []) for (const id of [e.id, ...(e.also ?? [])]) BOOK.set(id, e);
}
/** the code for an actor or set-piece id, if the codebook has one */
export const codeFor = (id?: string) => (id ? BOOK.get(id) : undefined);
export const hasCodebook = () => BOOK.size > 0;
/** the hex of a code's colour */
export const codeHex = (e: CodeEntry) => PALETTE[e.color] ?? PALETTE.red;
/** a code's pattern: people are always stripes, items default to solid */
export const codePattern = (e: CodeEntry): CodePattern => (e.kind === "person" ? "stripes" : e.pattern && e.pattern !== "stripes" ? e.pattern : "solid");

/** mark a set piece (anything built in a world that is not an actor) as a coded item: `coded(car, "CAR")` */
export function coded<T extends THREE.Object3D>(o: T, id: string): T { o.userData.code = id; return o; }

const PATTERN_ID: Record<CodePattern, number> = { stripes: 0, checks: 1, dots: 2, bands: 3, solid: 4 };

/** a matte material that paints an item's pattern in the item's own space, so it moves and turns with the item, stays
 *  continuous across its parts and needs no UVs. `tile` is the size of one square, dot cell or band in metres; set
 *  `userData.codeUniforms.uToRoot` (mesh space to item space) before each render. */
export function codeMaterial(e: CodeEntry, tile: number) {
  const pattern = codePattern(e);
  const m = new THREE.MeshStandardMaterial({ color: "#ffffff", roughness: 0.8, metalness: 0 });
  const uniforms = { uCodeA: { value: new THREE.Color(codeHex(e)) }, uCodeB: { value: new THREE.Color(CODE_DARK) }, uTile: { value: tile }, uToRoot: { value: new THREE.Matrix4() } };
  m.userData.codeUniforms = uniforms;
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader
      .replace("#include <common>", "#include <common>\nuniform mat4 uToRoot;\nvarying vec3 vCodeP;\nvarying vec3 vCodeN;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nvCodeP = (uToRoot * vec4(transformed, 1.0)).xyz;\nvCodeN = normalize(mat3(uToRoot) * objectNormal);");
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <common>", `#include <common>\nuniform vec3 uCodeA, uCodeB;\nuniform float uTile;\nvarying vec3 vCodeP;\nvarying vec3 vCodeN;\n#define CODE_PATTERN ${PATTERN_ID[pattern]}`)
      .replace("#include <color_fragment>", `#include <color_fragment>
      {
        vec3 p = vCodeP / uTile, an = abs(normalize(vCodeN));
        // the face's own plane: the two axes across the face, so a pattern reads flat on every side of a box
        vec2 q = an.x > an.y && an.x > an.z ? p.zy : (an.y > an.z ? p.xz : p.xy);
        float k = 0.0;
        #if CODE_PATTERN == 1
          k = mod(floor(q.x) + floor(q.y), 2.0);                         // checks
        #elif CODE_PATTERN == 2
          k = step(length(fract(q) - 0.5), 0.3);                           // black dots on the colour
        #elif CODE_PATTERN == 3
          k = mod(floor(an.y > max(an.x, an.z) ? q.x : p.y), 2.0);          // bands: level round the sides, across the top
        #elif CODE_PATTERN == 0
          k = step(0.5, fract((q.x + q.y) * 0.5));                         // diagonal stripes
        #endif
        diffuseColor.rgb = mix(uCodeA, uCodeB, k);
      }`);
  };
  m.customProgramCacheKey = () => "code-" + pattern;
  return m;
}

/** one tile size for an item: about six squares across its longest side, never under 1 cm or over 0.5 m */
export function tileFor(size: THREE.Vector3) {
  return THREE.MathUtils.clamp(Math.max(size.x, size.y, size.z) / 6, 0.01, 0.5);
}
