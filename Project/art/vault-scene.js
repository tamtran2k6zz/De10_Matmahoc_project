// Three.js supplies the scene graph, camera, lighting vectors and projection.
// Tk paints the projected faces so the desktop app needs neither a browser nor WebGL.
import { Color } from "three/src/math/Color.js";
import { Group } from "three/src/objects/Group.js";
import { Matrix4 } from "three/src/math/Matrix4.js";
import { OrthographicCamera } from "three/src/cameras/OrthographicCamera.js";
import { Vector3 } from "three/src/math/Vector3.js";

const model = new Group();
const surfaces = [];
const camera = new OrthographicCamera(-1.85, 1.85, 1.85, -1.85, 0.1, 30);
const light = new Vector3(-0.25, 0.82, 0.65).normalize();

function ring(radius, count = 40) {
  return Array.from({ length: count }, (_, i) => {
    const a = (i / count) * 2 * Math.PI;
    return [radius * Math.cos(a), radius * Math.sin(a)];
  });
}

function roundedRect(w, h, r) {
  const points = [];
  const corners = [[1, 1], [-1, 1], [-1, -1], [1, -1]];
  corners.forEach(([sx, sy], corner) => {
    for (let step = 0; step <= 4; step++) {
      const a = (corner + step / 4) * Math.PI / 2;
      points.push([sx * (w / 2 - r) + r * Math.cos(a), sy * (h / 2 - r) + r * Math.sin(a)]);
    }
  });
  return points;
}

function part(parent, x, y, z) {
  const group = new Group();
  group.position.set(x, y, z);
  parent.add(group);
  return group;
}

// Each convex extrusion has one front face and a strip of side faces.
function solid(group, outline, z, depth, front, side) {
  const frontRing = outline.map(([x, y]) => new Vector3(x, y, z + depth));
  const backRing = outline.map(([x, y]) => new Vector3(x, y, z));
  for (let i = 0; i < outline.length; i++) {
    const j = (i + 1) % outline.length;
    face(group, [backRing[i], backRing[j], frontRing[j], frontRing[i]], side);
  }
  face(group, frontRing, front);
}

function face(group, points, color) {
  const normal = new Vector3().subVectors(points[1], points[0])
    .cross(new Vector3().subVectors(points[2], points[0])).normalize();
  surfaces.push({ group, points, normal, color: new Color(color) });
}

const plinth = part(model, 0, -1.02, 0);
plinth.rotation.x = -Math.PI / 2;
solid(plinth, roundedRect(2.83, 2.20, 0.19), 0, 0.09, "#278071", "#142f37");
solid(plinth, roundedRect(2.81, 2.18, 0.19), 0.09, 0.045, "#203b43", "#4fcbb0");

solid(model, roundedRect(2.00, 1.77, 0.16), -0.65, 1.26, "#526b7a", "#446674");
solid(model, roundedRect(1.87, 1.64, 0.14), 0.611, 0.03, "#152e37", "#80a49f");
solid(model, roundedRect(1.68, 1.45, 0.10), 0.642, 0.01, "#0e222b", "#334f56");

const hinge = part(model, -0.87, 0, 0.66);
const door = part(hinge, 0.87, 0, 0);
solid(door, roundedRect(1.79, 1.55, 0.13), 0, 0.095, "#71928f", "#35565c");
solid(door, roundedRect(1.72, 1.48, 0.105), 0.095, 0.045, "#36595e", "#9ab9ac");
const dial = part(door, 0.04, -0.02, 0.142);
solid(dial, ring(0.49), 0, 0.055, "#9dbcb0", "#213b40");
solid(dial, ring(0.45), 0.055, 0.024, "#143439", "#63958b");
for (let i = 0; i < 24; i++) {
  const a = i * Math.PI / 12;
  const major = i % 3 === 0;
  const tick = part(dial, -Math.sin(a) * 0.395, Math.cos(a) * 0.395, 0.081);
  tick.rotation.z = a;
  solid(tick, roundedRect(major ? 0.021 : 0.013, major ? 0.09 : 0.044, 0.004),
    0, 0, major ? "#d2ece1" : "#7b9d96", "#72958c");
}
const knob = part(dial, 0, 0, 0.083);
solid(knob, ring(0.305), 0, 0.12, "#7ee8bc", "#328676");
solid(knob, ring(0.25), 0.121, 0.025, "#285750", "#a2dbc1");
solid(knob, roundedRect(0.09, 0.40, 0.04), 0.148, 0.025, "#a7f3ce", "#4d9784");
for (const y of [-0.48, 0.48]) {
  const pin = part(hinge, 0.015, y, 0.093);
  solid(pin, roundedRect(0.11, 0.235, 0.032), 0, 0.08, "#96b5a9", "#4f716b");
}
const indicator = part(door, 0.59, 0.54, 0.143);
solid(indicator, roundedRect(0.20, 0.055, 0.025), 0, 0.01, "#77f4bf", "#548779");

globalThis.drawVault = function (opened, angle) {
  hinge.rotation.y = opened ? -0.77 : 0;
  knob.rotation.z = opened ? 0.77 : -0.24;
  const azimuth = 0.48 + angle * 0.23;
  camera.position.set(7 * Math.sin(azimuth), 3.1, 7 * Math.cos(azimuth));
  camera.lookAt(0, -0.04, 0);
  camera.updateMatrixWorld();
  model.updateMatrixWorld(true);
  const vp = new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
  const view = camera.getWorldDirection(new Vector3()).negate();
  const matrix = new Matrix4();
  const result = [];
  for (const surface of surfaces) {
    const normal = surface.normal.clone().transformDirection(surface.group.matrixWorld);
    if (normal.dot(view) <= 0.00001) continue;
    matrix.multiplyMatrices(vp, surface.group.matrixWorld);
    const coords = [];
    for (const point of surface.points) {
      const p = point.clone().applyMatrix4(matrix);
      coords.push(Math.round(p.x * 1000), Math.round(-p.y * 1000));
    }
    const shade = 0.55 + 0.5 * Math.max(0, normal.dot(light));
    result.push(["#" + surface.color.clone().multiplyScalar(shade).getHexString(), coords]);
  }
  return JSON.stringify(result);
};
