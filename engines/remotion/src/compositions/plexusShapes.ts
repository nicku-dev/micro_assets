/**
 * Pure TypeScript deterministic silhouette geometry & Bowyer-Watson Delaunay
 * triangulation for PlexusSilhouette Remotion composition.
 * Zero third-party assets or runtime dependencies.
 */

export interface Point2D {
  x: number;
  y: number;
}

export type Polygon2D = Point2D[];

export interface TriangleIdx {
  a: number;
  b: number;
  c: number;
}

export interface PlexusMeshData {
  points: Point2D[];
  triangles: TriangleIdx[];
  edges: Array<[number, number]>;
}

export type SilhouetteKey =
  | "leaping_deer"
  | "stag_head"
  | "christmas_tree"
  | "snowflake"
  | "champagne_toast"
  | "custom_polygon";

export function seededRand(seed: number, index: number): number {
  const x = Math.sin(seed * 12.9898 + index * 78.233) * 43758.5453123;
  return x - Math.floor(x);
}

function pts(coords: Array<[number, number]>): Polygon2D {
  return coords.map(([x, y]) => ({ x, y }));
}

function mirrorX(poly: Polygon2D, axis = 0.5): Polygon2D {
  return poly
    .map((p) => ({ x: axis * 2 - p.x, y: p.y }))
    .reverse();
}

function buildSnowflakePolygons(): Polygon2D[] {
  const polys: Polygon2D[] = [];
  const cx = 0.5;
  const cy = 0.5;
  // Central hexagon
  const hex: Polygon2D = [];
  for (let i = 0; i < 6; i++) {
    const a = (i * Math.PI) / 3;
    hex.push({ x: cx + Math.cos(a) * 0.11, y: cy + Math.sin(a) * 0.11 });
  }
  polys.push(hex);

  // 6 crystalline arms with geometric chevron side-branches
  for (let i = 0; i < 6; i++) {
    const angle = (i * Math.PI) / 3 - Math.PI / 2;
    const cos = Math.cos(angle);
    const sin = Math.sin(angle);
    const px = -sin;
    const py = cos;

    const local: Array<[number, number]> = [
      [0.09, -0.024],
      [0.21, -0.02],
      [0.27, -0.095],
      [0.30, -0.08],
      [0.25, -0.018],
      [0.33, -0.016],
      [0.37, -0.06],
      [0.395, -0.045],
      [0.36, -0.012],
      [0.43, 0.0],
      [0.36, 0.012],
      [0.395, 0.045],
      [0.37, 0.06],
      [0.33, 0.016],
      [0.25, 0.018],
      [0.30, 0.08],
      [0.27, 0.095],
      [0.21, 0.02],
      [0.09, 0.024],
    ];
    polys.push(
      local.map(([r, w]) => ({
        x: cx + cos * r + px * w,
        y: cy + sin * r + py * w,
      }))
    );
  }
  return polys;
}

/**
 * Original geometric silhouette contours normalized in [0..1, 0..1].
 */
export function getSilhouettePolygons(
  key: SilhouetteKey,
  customPolygonStr?: string
): Polygon2D[] {
  if (key === "custom_polygon" && customPolygonStr && customPolygonStr.trim()) {
    const parsed = parseCustomPolygon(customPolygonStr);
    if (parsed.length > 0) return parsed;
  }

  switch (key) {
    case "leaping_deer": {
      // Original geometric leaping reindeer silhouette: body + legs + neck + head + branching antlers
      const body = pts([
        [0.22, 0.78], // hind hoof
        [0.28, 0.66],
        [0.34, 0.58], // flank
        [0.31, 0.50], // tail base
        [0.34, 0.45], // tail tip
        [0.38, 0.49],
        [0.49, 0.45], // back
        [0.57, 0.36], // neck base
        [0.60, 0.27], // head back
        [0.54, 0.27], // ear tip
        [0.59, 0.30],
        [0.65, 0.26], // forehead
        [0.72, 0.29], // nose bridge
        [0.73, 0.33], // muzzle
        [0.66, 0.34], // jaw
        [0.64, 0.43], // chest
        [0.72, 0.50], // front knee
        [0.74, 0.57], // front foreleg
        [0.66, 0.65], // front hoof
        [0.62, 0.62],
        [0.67, 0.55],
        [0.60, 0.53], // belly front
        [0.49, 0.58], // belly mid
        [0.41, 0.65], // hind knee
        [0.34, 0.80], // second hind leg
        [0.30, 0.79],
        [0.36, 0.64],
        [0.25, 0.79],
      ]);
      const antlerRear = pts([
        [0.59, 0.29],
        [0.55, 0.21],
        [0.47, 0.16],
        [0.43, 0.10],
        [0.46, 0.08],
        [0.51, 0.14],
        [0.52, 0.05],
        [0.56, 0.06],
        [0.56, 0.15],
        [0.61, 0.21],
        [0.63, 0.28],
      ]);
      const antlerFront = pts([
        [0.64, 0.26],
        [0.62, 0.17],
        [0.58, 0.09],
        [0.61, 0.08],
        [0.64, 0.15],
        [0.67, 0.11],
        [0.69, 0.13],
        [0.66, 0.20],
        [0.66, 0.26],
      ]);
      return [body, antlerRear, antlerFront];
    }

    case "stag_head": {
      // Sculpted noble stag head + tapered muzzle + broad chest/shoulders (symmetric around x=0.5)
      const headAndChest = pts([
        [0.50, 0.90], // chest center base
        [0.37, 0.85], // lower left chest
        [0.27, 0.77], // left shoulder outer
        [0.32, 0.67], // upper shoulder
        [0.40, 0.61], // neck base left
        [0.42, 0.53], // lower cheek/jaw left
        [0.44, 0.56], // jaw corner
        [0.46, 0.60], // muzzle side left
        [0.50, 0.62], // nose tip
        [0.54, 0.60], // muzzle side right
        [0.56, 0.56], // jaw corner right
        [0.58, 0.53], // lower cheek right
        [0.60, 0.61], // neck base right
        [0.68, 0.67], // upper shoulder right
        [0.73, 0.77], // right shoulder outer
        [0.63, 0.85], // lower right chest
      ]);
      // Upper skull & face (merged cleanly with neck/muzzle)
      const faceMask = pts([
        [0.50, 0.39], // crown center
        [0.43, 0.41], // brow left
        [0.41, 0.47], // eye/cheek left
        [0.44, 0.54], // snout left
        [0.47, 0.60], // nose left
        [0.50, 0.62], // nose tip
        [0.53, 0.60], // nose right
        [0.56, 0.54], // snout right
        [0.59, 0.47], // eye/cheek right
        [0.57, 0.41], // brow right
      ]);
      // Leaf-shaped ears angled gracefully outward
      const leftEar = pts([
        [0.43, 0.43],
        [0.36, 0.38],
        [0.29, 0.39],
        [0.33, 0.45],
        [0.41, 0.47],
      ]);
      const rightEar = mirrorX(leftEar, 0.5);

      // Wide sweeping majestic antlers (4 sharp tines sweeping outward & upward)
      const leftAntler = pts([
        [0.45, 0.41], // pedicle base inner
        [0.39, 0.36],
        [0.34, 0.32],
        [0.35, 0.25], // brow tine tip
        [0.33, 0.26],
        [0.31, 0.31],
        [0.24, 0.27], // main beam mid-outer
        [0.26, 0.17], // mid royal tine tip
        [0.23, 0.19],
        [0.21, 0.26],
        [0.15, 0.22], // outer elbow
        [0.14, 0.12], // upper inner royal fork
        [0.19, 0.06], // highest inward-curving crown tip
        [0.12, 0.11],
        [0.11, 0.19],
        [0.06, 0.09], // far outer sweeping tip
        [0.09, 0.20],
        [0.13, 0.26],
        [0.21, 0.31],
        [0.31, 0.36],
        [0.41, 0.42], // pedicle base outer
      ]);
      const rightAntler = mirrorX(leftAntler, 0.5);

      return [headAndChest, faceMask, leftEar, rightEar, leftAntler, rightAntler];
    }

    case "christmas_tree": {
      const tree = pts([
        [0.50, 0.12], // apex
        [0.60, 0.30],
        [0.54, 0.30],
        [0.66, 0.49],
        [0.58, 0.49],
        [0.73, 0.69],
        [0.63, 0.69],
        [0.79, 0.85],
        [0.54, 0.85],
        [0.54, 0.93],
        [0.46, 0.93],
        [0.46, 0.85],
        [0.21, 0.85],
        [0.37, 0.69],
        [0.27, 0.69],
        [0.42, 0.49],
        [0.34, 0.49],
        [0.46, 0.30],
        [0.40, 0.30],
      ]);
      return [tree];
    }

    case "snowflake":
      return buildSnowflakePolygons();

    case "champagne_toast": {
      const leftGlass = pts([
        [0.32, 0.20],
        [0.44, 0.24],
        [0.41, 0.48],
        [0.36, 0.56],
        [0.32, 0.57],
        [0.26, 0.80],
        [0.33, 0.83],
        [0.32, 0.86],
        [0.16, 0.81],
        [0.17, 0.78],
        [0.23, 0.80],
        [0.29, 0.56],
        [0.27, 0.45],
      ]);
      const rightGlass = mirrorX(leftGlass, 0.5);
      const star = pts([
        [0.50, 0.08],
        [0.52, 0.14],
        [0.58, 0.16],
        [0.52, 0.18],
        [0.50, 0.24],
        [0.48, 0.18],
        [0.42, 0.16],
        [0.48, 0.14],
      ]);
      return [leftGlass, rightGlass, star];
    }

    default:
      return getSilhouettePolygons("leaping_deer");
  }
}

/**
 * Parse custom polygon strings like "50,10 80,85 20,85" (0..100 coordinates)
 * or multiple polygons separated by ";".
 */
export function parseCustomPolygon(raw: string): Polygon2D[] {
  const groups = raw.split(";").map((s) => s.trim()).filter(Boolean);
  const result: Polygon2D[] = [];
  for (const g of groups) {
    const cleaned = g.replace(/[MLZmlz]/g, " ");
    const tokens = cleaned.trim().split(/\s+/);
    const poly: Polygon2D = [];
    for (const tok of tokens) {
      const parts = tok.split(",");
      if (parts.length === 2) {
        const x = parseFloat(parts[0]);
        const y = parseFloat(parts[1]);
        if (!Number.isNaN(x) && !Number.isNaN(y)) {
          poly.push({
            x: x > 1 ? x / 100 : x,
            y: y > 1 ? y / 100 : y,
          });
        }
      }
    }
    if (poly.length >= 3) {
      result.push(poly);
    }
  }
  return result;
}

export function pointInPolygon(pt: Point2D, poly: Polygon2D): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i].x;
    const yi = poly[i].y;
    const xj = poly[j].x;
    const yj = poly[j].y;
    const intersect =
      yi > pt.y !== yj > pt.y &&
      pt.x < ((xj - xi) * (pt.y - yi)) / (yj - yi + 1e-12) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

function pointInAnyPolygon(pt: Point2D, polygons: Polygon2D[]): boolean {
  return polygons.some((p) => pointInPolygon(pt, p));
}

function circumcircleContains(
  p: Point2D,
  a: Point2D,
  b: Point2D,
  c: Point2D
): boolean {
  const ax = a.x - p.x;
  const ay = a.y - p.y;
  const bx = b.x - p.x;
  const by = b.y - p.y;
  const cx = c.x - p.x;
  const cy = c.y - p.y;

  const det =
    (ax * ax + ay * ay) * (bx * cy - by * cx) -
    (bx * bx + by * by) * (ax * cy - ay * cx) +
    (cx * cx + cy * cy) * (ax * by - ay * bx);

  // Check orientation of (a, b, c)
  const orient = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
  return orient > 0 ? det > 0 : det < 0;
}

/**
 * Pure TypeScript Bowyer-Watson Delaunay triangulation.
 */
function triangulateBowyerWatson(points: Point2D[]): TriangleIdx[] {
  if (points.length < 3) return [];

  // Super-triangle enclosing normalized [0..1] space
  const st0: Point2D = { x: -4, y: -4 };
  const st1: Point2D = { x: 8, y: -4 };
  const st2: Point2D = { x: 0.5, y: 10 };
  const allPts = [...points, st0, st1, st2];
  const n = points.length;

  let triangles: TriangleIdx[] = [{ a: n, b: n + 1, c: n + 2 }];

  for (let pIdx = 0; pIdx < n; pIdx++) {
    const p = allPts[pIdx];
    const bad: TriangleIdx[] = [];
    const good: TriangleIdx[] = [];

    for (const tri of triangles) {
      if (circumcircleContains(p, allPts[tri.a], allPts[tri.b], allPts[tri.c])) {
        bad.push(tri);
      } else {
        good.push(tri);
      }
    }

    const edgeCounts = new Map<string, { u: number; v: number; count: number }>();
    const addEdge = (u: number, v: number) => {
      const lo = Math.min(u, v);
      const hi = Math.max(u, v);
      const key = `${lo}:${hi}`;
      const existing = edgeCounts.get(key);
      if (existing) {
        existing.count += 1;
      } else {
        edgeCounts.set(key, { u, v, count: 1 });
      }
    };

    for (const tri of bad) {
      addEdge(tri.a, tri.b);
      addEdge(tri.b, tri.c);
      addEdge(tri.c, tri.a);
    }

    for (const edge of edgeCounts.values()) {
      if (edge.count === 1) {
        good.push({ a: edge.u, b: edge.v, c: pIdx });
      }
    }
    triangles = good;
  }

  return triangles.filter((t) => t.a < n && t.b < n && t.c < n);
}

/**
 * Build a deterministic plexus triangulated mesh constrained strictly to the silhouette.
 */
export function buildPlexusMesh(
  polygons: Polygon2D[],
  meshDensity: number,
  seed: number
): PlexusMeshData {
  const spacing = Math.max(0.028, Math.min(0.11, 0.12 - (meshDensity / 100) * 0.085));
  const points: Point2D[] = [];

  const pushUnique = (pt: Point2D) => {
    const minDistSq = (spacing * 0.42) ** 2;
    for (const existing of points) {
      const dx = existing.x - pt.x;
      const dy = existing.y - pt.y;
      if (dx * dx + dy * dy < minDistSq) return;
    }
    points.push(pt);
  };

  // 1. Sample boundary vertices & intermediate edge subdivisions
  for (const poly of polygons) {
    for (let i = 0; i < poly.length; i++) {
      const a = poly[i];
      const b = poly[(i + 1) % poly.length];
      pushUnique(a);
      const dist = Math.hypot(b.x - a.x, b.y - a.y);
      const steps = Math.max(1, Math.floor(dist / (spacing * 0.95)));
      for (let s = 1; s < steps; s++) {
        const t = s / steps;
        pushUnique({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t });
      }
    }
  }

  // 1b. Inject symmetric centerline guide points for crisp facial/chest facets
  for (let y = 0.40; y <= 0.88; y += spacing * 0.9) {
    const centerPt = { x: 0.5, y };
    if (pointInAnyPolygon(centerPt, polygons)) {
      pushUnique(centerPt);
    }
  }

  // 2. Deterministic jittered interior points inside silhouette
  let sampleIdx = 1;
  for (let gy = 0.04; gy <= 0.96; gy += spacing) {
    for (let gx = 0.04; gx <= 0.96; gx += spacing) {
      const jx = (seededRand(seed, sampleIdx * 2) - 0.5) * spacing * 0.65;
      const jy = (seededRand(seed, sampleIdx * 2 + 1) - 0.5) * spacing * 0.65;
      sampleIdx += 1;
      const candidate = { x: gx + jx, y: gy + jy };
      if (pointInAnyPolygon(candidate, polygons)) {
        pushUnique(candidate);
      }
    }
  }

  // 3. Delaunay triangulation filtered strictly by centroid inside silhouette
  const rawTris = triangulateBowyerWatson(points);
  const triangles = rawTris.filter((t) => {
    const pA = points[t.a];
    const pB = points[t.b];
    const pC = points[t.c];
    const centroid = {
      x: (pA.x + pB.x + pC.x) / 3,
      y: (pA.y + pB.y + pC.y) / 3,
    };
    // Avoid spanning across huge empty gaps between separate antlers/legs
    const maxEdge = Math.max(
      Math.hypot(pA.x - pB.x, pA.y - pB.y),
      Math.hypot(pB.x - pC.x, pB.y - pC.y),
      Math.hypot(pC.x - pA.x, pC.y - pA.y)
    );
    return maxEdge < spacing * 3.1 && pointInAnyPolygon(centroid, polygons);
  });

  // Deduplicate edges
  const edgeSet = new Set<string>();
  const edges: Array<[number, number]> = [];
  for (const t of triangles) {
    for (const [u, v] of [
      [t.a, t.b],
      [t.b, t.c],
      [t.c, t.a],
    ] as Array<[number, number]>) {
      const lo = Math.min(u, v);
      const hi = Math.max(u, v);
      const key = `${lo}:${hi}`;
      if (!edgeSet.has(key)) {
        edgeSet.add(key);
        edges.push([lo, hi]);
      }
    }
  }

  return { points, triangles, edges };
}
