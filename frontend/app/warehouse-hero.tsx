"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowDown, ArrowUpRight, Pause, Play } from "lucide-react";

type Point = [number, number, number];
type ScreenPoint = [number, number, number];
type Face = { corners: Point[]; fill: string; edge: string };

const columns = [
  { x: -3.9, z: -3.2, levels: 2 },
  { x: -2.0, z: -3.2, levels: 4 },
  { x: 2.0, z: -3.2, levels: 3 },
  { x: 3.9, z: -3.2, levels: 2 },
  { x: -3.9, z: -1.2, levels: 3 },
  { x: -2.0, z: -1.2, levels: 2 },
  { x: 2.0, z: -1.2, levels: 3, flagged: true },
  { x: 3.9, z: -1.2, levels: 2 },
  { x: -3.9, z: .8, levels: 2 },
  { x: -2.0, z: .8, levels: 2 },
  { x: 2.0, z: .8, levels: 2 },
  { x: 3.9, z: .8, levels: 3 },
  { x: -3.9, z: 2.8, levels: 2 },
  { x: -2.0, z: 2.8, levels: 1 },
  { x: 2.0, z: 2.8, levels: 1 },
  { x: 3.9, z: 2.8, levels: 1 },
];

const cargo = columns.flatMap(({ x, z, levels, flagged }) =>
  Array.from({ length: levels }, (_, level) => ({ x, z, y: .08 + level * .82, level, flagged }))
);

const particles = Array.from({ length: 48 }, (_, index) => ({
  x: Math.sin(index * 31.7) * 5.4,
  z: Math.cos(index * 17.3) * 4.1,
  y: .2 + ((index * 19) % 43) / 10,
}));

function block(x: number, y: number, z: number, w: number, h: number, d: number,
  palette: string[], edge: string): Face[] {
  const l = x - w / 2, r = x + w / 2, n = z + d / 2, f = z - d / 2, t = y + h;
  return [
    { corners: [[l,t,f],[r,t,f],[r,t,n],[l,t,n]], fill: palette[0], edge },
    { corners: [[l,t,n],[r,t,n],[r,y,n],[l,y,n]], fill: palette[1], edge },
    { corners: [[r,t,f],[l,t,f],[l,y,f],[r,y,f]], fill: palette[1], edge },
    { corners: [[r,t,n],[r,t,f],[r,y,f],[r,y,n]], fill: palette[2], edge },
    { corners: [[l,t,f],[l,t,n],[l,y,n],[l,y,f]], fill: palette[2], edge },
  ];
}

const clamp = (value: number) => Math.max(0, Math.min(1, value));
const lerp = (start: number, end: number, amount: number) => start + (end - start) * amount;
const dot = (a: Point, b: Point) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const unit = (v: Point): Point => {
  const length = Math.hypot(...v);
  return [v[0] / length, v[1] / length, v[2] / length];
};

function paint(ctx: CanvasRenderingContext2D, width: number, height: number, time: number,
  panX: number, panY: number, reveal: number, scroll: number) {
  const progress = scroll * scroll * (3 - 2 * scroll);
  const eye: Point = [
    lerp(7.75, 0, progress) + panX * lerp(.85, .28, progress),
    lerp(8.5, 1.65, progress) + panY * .40,
    lerp(13.7, 1.35, progress),
  ];
  const look: Point = [0, lerp(.55, 1.40, progress), lerp(0, -4.3, progress)];
  const forward = unit([look[0] - eye[0], look[1] - eye[1], look[2] - eye[2]]);
  const right = unit([-forward[2], 0, forward[0]]);
  const up: Point = [
    right[1] * forward[2] - right[2] * forward[1],
    right[2] * forward[0] - right[0] * forward[2],
    right[0] * forward[1] - right[1] * forward[0],
  ];
  const focal = Math.min(width * 1.08, height * 1.46);
  const centerY = height * lerp(.53, .47, progress);
  const near = .65;

  function cameraPoint([x, y, z]: Point): Point {
    const offset: Point = [x - eye[0], y - eye[1], z - eye[2]];
    return [dot(offset, right), dot(offset, up), dot(offset, forward)];
  }
  function screen([x, y, depth]: Point): ScreenPoint {
    return [width * .52 + x * focal / depth, centerY - y * focal / depth, depth];
  }
  function project(points: Point[], closed: boolean) {
    // Clip across the near plane as the camera passes the front row of crates.
    const transformed = points.map(cameraPoint);
    const visible: Point[] = [];
    for (let i = 0; i < transformed.length; i++) {
      const current = transformed[i];
      const previous = i > 0 ? transformed[i - 1] : closed ? transformed[transformed.length - 1] : null;
      if (previous && (current[2] >= near) !== (previous[2] >= near)) {
        const t = (near - previous[2]) / (current[2] - previous[2]);
        visible.push([lerp(previous[0], current[0], t), lerp(previous[1], current[1], t), near]);
      }
      if (current[2] >= near) visible.push(current);
    }
    return visible.map(screen);
  }
  function polygon(points: ScreenPoint[], fill: string | null, edge: string, closed = true) {
    if (points.length < (closed ? 3 : 2)) return;
    ctx.beginPath();
    points.forEach(([x, y], index) => index ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
    if (closed) ctx.closePath();
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    ctx.strokeStyle = edge;
    ctx.stroke();
  }
  const line = (points: Point[], edge: string) => polygon(project(points, false), null, edge, false);
  function drawFaces(faces: Face[]) {
    const visible = faces.map(face => ({ ...face, xy: project(face.corners, true) }))
      .filter(({ xy }) => {
        if (xy.length < 3) return false;
        const [a,b,c] = xy;
        return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) > 0;
      })
      .map(face => ({ ...face, depth: face.xy.reduce((sum, point) => sum + point[2], 0) / face.xy.length }))
      .sort((a, b) => b.depth - a.depth);
    visible.forEach(face => polygon(face.xy, face.fill, face.edge));
  }

  ctx.clearRect(0, 0, width, height);
  ctx.lineWidth = 1;
  for (let i = -10; i <= 10; i++) {
    line([[-10,-.55,i],[10,-.55,i]], "#62a9bd26");
    line([[i,-.55,-10],[i,-.55,10]], "#62a9bd26");
  }
  const floor = block(0, -.45, 0, 10.4, .45, 9.4, ["#102f40", "#0b1f2d", "#183d4c"], "#43838f");
  drawFaces(floor);
  for (let i = -4; i <= 4; i++) {
    line([[i,.012,-4.6],[i,.012,4.6]], "#65bbc442");
    line([[-5.1,.012,i],[5.1,.012,i]], "#65bbc442");
  }
  for (const side of [-1, 1]) {
    line([[side * .86,.022,-4.62],[side * .86,.022,4.62]], "#6affdeb5");
    for (let z = -4; z <= 4; z += .4) {
      line([[side * .86,.024,z],[side * 1.02,.024,z]], "#6affde75");
    }
  }

  // The lit doorway gives the camera a fixed landmark as it enters the aisle.
  const doorway: Point[] = [[-1.06,.03,-4.55],[-1.06,2.86,-4.55],
    [-.74,3.15,-4.55],[.74,3.15,-4.55],[1.06,2.86,-4.55],[1.06,.03,-4.55]];
  polygon(project(doorway, true), "#0b2b3e", "#60b7b290");
  ctx.lineWidth = 2;
  line([[-.92,.04,-4.52],[-.92,2.80,-4.52],[-.67,3.01,-4.52],
    [.67,3.01,-4.52],[.92,2.80,-4.52],[.92,.04,-4.52]], "#8cffdfc9");
  ctx.lineWidth = 1;
  for (let y = .38; y < 2.55; y += .33) {
    line([[-.79,y,-4.51],[.79,y,-4.51]], "#49889858");
  }
  line([[-.28,2.74,-4.51],[.28,2.74,-4.51]], "#caffea");

  // Warehouse frames sit behind the cargo and become more visible from inside the aisle.
  for (const z of [-4.35, -2.55, -.55, 1.55]) {
    line([[-5.08,0,z],[-5.08,4.25,z],[-3.62,5.05,z],[3.62,5.05,z],[5.08,4.25,z],[5.08,0,z]], "#66b9c457");
    line([[-5.08,4.25,z],[5.08,4.25,z]], "#66b9c431");
  }
  for (const x of [-3.62, 0, 3.62]) {
    line([[x,5.05,-4.35],[x,5.05,1.55]], "#66b9c444");
  }
  for (const z of [-3.7, -2.1, -.5, 1.1]) {
    ctx.lineWidth = 2;
    line([[-.49,4.88,z],[.49,4.88,z]], "#b2ffe6ba");
  }
  ctx.lineWidth = 1;

  const scanHeight = .12 + (time * .80 % 3.65);
  const boxes = cargo.flatMap(({ x, y, z, level, flagged }) => {
    const fill = clamp(reveal * 1.55 - .10 * level - .025 * (x + 4));
    const lift = (1 - fill) ** 3 * (1.25 + level * .18);
    const scan = Math.max(0, 1 - Math.abs(y + .4 - scanHeight) / .75);
    const top = flagged ? "#dbeaa0" : scan > .48 ? "#92fff0" : "#569ca9";
    return block(x, y + lift, z, 1.59, .70, 1.59,
      flagged ? [top, "#7c8958", "#3c514a"] : [top, "#2a5b70", "#18394c"],
      flagged ? "#e8ffcbdb" : "#9cece297");
  });
  drawFaces(boxes);
  ctx.globalAlpha = Math.min(1, scanHeight * 2, (3.8 - scanHeight) * 1.8) * (1 - scroll * .50);
  const sweep: Point[] = [[-5.14,scanHeight,-4.6],[5.14,scanHeight,-4.6],
    [5.14,scanHeight,4.6],[-5.14,scanHeight,4.6]];
  polygon(project(sweep, true), "#68ffee15", "#80ffeab5");
  ctx.globalAlpha = 1;

  for (const [index, particle] of particles.entries()) {
    const pos = cameraPoint([particle.x, particle.y + .13 * Math.sin(time + index), particle.z]);
    if (pos[2] < near) continue;
    const [x,y] = screen(pos);
    ctx.fillStyle = index % 7 === 0 ? "#d6ffdeac" : "#7cf7e680";
    const size = index % 7 === 0 ? 2 : 1;
    ctx.fillRect(x, y, size, size);
  }
}

export function WarehouseHero({ reduced, onInvestigate }: { reduced: boolean; onInvestigate: () => void }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const track = useRef<HTMLElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const pointer = useRef({ x: 0, y: 0 });
  const camera = useRef({ x: 0, y: 0 });
  const elapsed = useRef(0);
  const travel = useRef({ current: 0, target: 0 });
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    const element = canvas.current;
    const ctx = element?.getContext("2d");
    const wrapper = track.current;
    const panel = stage.current;
    if (!element || !ctx || !wrapper || !panel) return;
    let width = 0, height = 0, frame = 0, last = 0;
    let visible = false;
    const animate = !reduced && !paused;
    function updateTravel() {
      if (!wrapper || !panel) return;
      const distance = wrapper.clientHeight - panel.offsetHeight;
      const top = Number.parseFloat(getComputedStyle(panel).top) || 0;
      travel.current.target = distance > 0
        ? clamp((top - wrapper.getBoundingClientRect().top) / distance)
        : 0;
    }
    function draw() {
      if (!ctx || !width || !height) return;
      const t = reduced ? 1.75 : elapsed.current;
      const { x, y } = camera.current;
      paint(ctx, width, height, t, reduced ? 0 : x, reduced ? 0 : y, Math.min(1, .26 + t / 1.3 + travel.current.current), reduced ? 0 : travel.current.current);
    }
    function tick(now: number) {
      frame = 0;
      if (last) elapsed.current += Math.min((now - last) / 1000, .05);
      last = now;
      const journey = travel.current;
      journey.current += (journey.target - journey.current) * .115;
      const view = camera.current;
      view.x += (pointer.current.x - view.x) * .065;
      view.y += (pointer.current.y - view.y) * .065;
      draw();
      frame = requestAnimationFrame(tick);
    }
    function update() {
      if (animate && visible && !document.hidden) {
        if (!frame) frame = requestAnimationFrame(tick);
      } else {
        cancelAnimationFrame(frame);
        frame = 0;
        last = 0;
      }
    }
    function resize() {
      if (!element || !ctx) return;
      const bounds = element.getBoundingClientRect();
      width = bounds.width;
      height = bounds.height;
      const ratio = Math.min(window.devicePixelRatio || 1, 1.7);
      element.width = Math.round(width * ratio);
      element.height = Math.round(height * ratio);
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      updateTravel();
      draw();
    }
    resize();
    const resizeObserver = new ResizeObserver(resize);
    resizeObserver.observe(element);
    const intersectionObserver = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      update();
    });
    intersectionObserver.observe(element);
    document.addEventListener("visibilitychange", update);
    window.addEventListener("scroll", updateTravel, { passive: true });
    return () => {
      cancelAnimationFrame(frame);
      resizeObserver.disconnect();
      intersectionObserver.disconnect();
      document.removeEventListener("visibilitychange", update);
      window.removeEventListener("scroll", updateTravel);
    };
  }, [paused, reduced]);

  return <section ref={track} className="warehouse-track" aria-labelledby="warehouse-heading">
    <div ref={stage} className="warehouse-hero"
      onPointerMove={event => {
        if (event.pointerType !== "mouse") return;
        const size = event.currentTarget.getBoundingClientRect();
        pointer.current = { x: 2 * (event.clientX - size.left) / size.width - 1,
          y: 2 * (event.clientY - size.top) / size.height - 1 };
      }}
      onPointerLeave={() => { pointer.current = { x: 0, y: 0 }; }}>
      <div className="warehouse-scene"><canvas ref={canvas} aria-hidden="true" /></div>
      <div className="warehouse-copy">
        <h2 id="warehouse-heading">See where stock is standing still.</h2>
        <p>Track inventory health, sales inactivity, and capital at risk across your stores.</p>
        <button className="warehouse-cta" type="button" onClick={onInvestigate}>Explore inventory risk <ArrowUpRight size={17} aria-hidden="true" /></button>
      </div>
      <div className="warehouse-controls">
        {!reduced && <span className="warehouse-scroll"><ArrowDown size={16} aria-hidden="true" /> Scroll to enter the warehouse</span>}
        {!reduced && <button className="warehouse-motion" type="button"
          aria-label={paused ? "Play warehouse animation" : "Pause warehouse animation"}
          onClick={() => setPaused(value => !value)}>
          {paused ? <Play size={16} aria-hidden="true" /> : <Pause size={16} aria-hidden="true" />}
        </button>}
      </div>
    </div>
  </section>;
}
