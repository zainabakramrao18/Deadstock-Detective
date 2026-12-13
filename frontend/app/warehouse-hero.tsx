"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, Pause, Play } from "lucide-react";

type Point = [number, number, number];
type ScreenPoint = [number, number, number];
type Face = { corners: Point[]; fill: string; edge: string };

const columns = [
  { x: -2.80, z: -1.9, levels: 2 },
  { x: -.94, z: -1.9, levels: 4 },
  { x: .94, z: -1.9, levels: 3 },
  { x: 2.80, z: -1.9, levels: 2 },
  { x: -2.80, z: 0, levels: 1 },
  { x: -.94, z: 0, levels: 2 },
  { x: .94, z: 0, levels: 3, flagged: true },
  { x: 2.80, z: 0, levels: 2 },
  { x: -2.80, z: 1.9, levels: 1 },
  { x: -.94, z: 1.9, levels: 2 },
  { x: .94, z: 1.9, levels: 1 },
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

function paint(ctx: CanvasRenderingContext2D, width: number, height: number, time: number,
  panX: number, panY: number, reveal: number) {
  const angle = -.62 + .16 * Math.sin(time * .48) + panX * .30;
  const pitch = .53 + panY * .12;
  const ca = Math.cos(angle), sa = Math.sin(angle), cp = Math.cos(pitch), sp = Math.sin(pitch);
  const scale = Math.min(width / 12.0, height / 8.4);
  const centerY = height * .59;
  function project([x, y, z]: Point): ScreenPoint {
    const horizontal = x * ca - z * sa;
    const forward = x * sa + z * ca;
    const depth = forward * cp + y * sp;
    const perspective = scale * 18 / (18 - depth);
    return [width * .50 + horizontal * perspective,
      centerY - (y * cp - forward * sp) * perspective, depth];
  }
  function polygon(points: ScreenPoint[], fill: string | null, edge: string, closed = true) {
    ctx.beginPath();
    points.forEach(([x, y], index) => index ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
    if (closed) ctx.closePath();
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    ctx.strokeStyle = edge;
    ctx.stroke();
  }
  ctx.clearRect(0, 0, width, height);
  ctx.lineWidth = 1;
  for (let i = -8; i <= 8; i++) {
    polygon([project([-8, -.58, i]), project([8, -.58, i])], null, "#4a99ae1e", false);
    polygon([project([i, -.58, -8]), project([i, -.58, 8])], null, "#4a99ae1e", false);
  }
  for (const radius of [5.0, 5.5]) {
    const ring = Array.from({ length: 96 }, (_, i) => {
      const a = i * Math.PI / 48;
      return project([Math.cos(a) * radius, -.56, Math.sin(a) * radius]);
    });
    polygon(ring, null, "#5bdcdb39");
  }

  const scanHeight = .12 + (time * .78 % 3.65);
  const floor = block(0, -.42, 0, 8, .42, 6.2, ["#153748", "#0d2233", "#102c3d"], "#5099a9a0");
  const boxes = cargo.flatMap(({ x, y, z, level, flagged }) => {
    const progress = Math.max(0, Math.min(1, reveal * 1.65 - .09 * level - .035 * (x + 3)));
    const lift = (1 - progress) ** 3 * (1.25 + level * .18);
    const scan = Math.max(0, 1 - Math.abs(y + .4 - scanHeight) / .75);
    const top = flagged ? "#dae2a4" : scan > .48 ? "#85fff0" : "#5aa8b0";
    return block(x, y + lift, z, 1.40, .70, 1.40,
      flagged ? [top, "#788451", "#374943"] : [top, "#286173", "#163c52"],
      flagged ? "#efffd6ce" : "#9eece2ab");
  });
  function drawFaces(faces: Face[]) {
    const visible = faces.map(face => ({ ...face, xy: face.corners.map(project) }))
      .filter(({ xy: [a, b, c] }) => (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) > 0)
      .map(face => ({ ...face, depth: face.xy.reduce((sum, point) => sum + point[2], 0) / 4 }))
      .sort((a, b) => a.depth - b.depth);
    visible.forEach(face => polygon(face.xy, face.fill, face.edge));
  }
  drawFaces(floor);
  for (let i = -3; i <= 3; i++) {
    const trace: Point[] = [[i, .012, -3], [i, .012, 3]];
    polygon(trace.map(project), null, "#65d9df34", false);
  }
  drawFaces(boxes);

  const scanAlpha = Math.min(1, scanHeight * 2, (3.8 - scanHeight) * 1.8);
  ctx.globalAlpha = scanAlpha;
  const sweep: Point[] = [[-4.25,scanHeight,-3.35],[4.25,scanHeight,-3.35],
    [4.25,scanHeight,3.35],[-4.25,scanHeight,3.35]];
  polygon(sweep.map(project), "#68ffee14", "#80ffeac9");
  ctx.globalAlpha = 1;
  for (const [index, particle] of particles.entries()) {
    const [x,y] = project([particle.x, particle.y + .16 * Math.sin(time + index), particle.z]);
    ctx.fillStyle = index % 7 === 0 ? "#d6ffde9c" : "#7cf7e680";
    ctx.fillRect(x, y, index % 7 === 0 ? 2 : 1, index % 7 === 0 ? 2 : 1);
  }

  const [targetX, targetY] = project([.94, 2.52, 0]);
  const [lx, ly] = [targetX + scale * 1.04, targetY - scale * 1.14];
  ctx.beginPath();
  ctx.moveTo(targetX, targetY);
  ctx.lineTo(lx, ly);
  ctx.lineTo(lx + scale * .48, ly);
  ctx.strokeStyle = "#e8f8afc9";
  ctx.stroke();
  ctx.strokeRect(lx + scale * .48 - 2, ly - 2, 4, 4);
}

export function WarehouseHero({ reduced, onInvestigate }: { reduced: boolean; onInvestigate: () => void }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const pointer = useRef({ x: 0, y: 0 });
  const camera = useRef({ x: 0, y: 0 });
  const elapsed = useRef(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    const element = canvas.current;
    const ctx = element?.getContext("2d");
    if (!element || !ctx) return;
    let width = 0, height = 0, frame = 0, last = 0;
    let visible = false;
    const animate = !reduced && !paused;
    function draw() {
      if (!ctx || !width || !height) return;
      const t = reduced ? 1.75 : elapsed.current;
      const { x, y } = camera.current;
      paint(ctx, width, height, t, reduced ? 0 : x, reduced ? 0 : y, Math.min(1, .26 + t / 1.3));
    }
    function tick(now: number) {
      frame = 0;
      if (last) elapsed.current += Math.min((now - last) / 1000, .05);
      last = now;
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
    return () => {
      cancelAnimationFrame(frame);
      resizeObserver.disconnect();
      intersectionObserver.disconnect();
      document.removeEventListener("visibilitychange", update);
    };
  }, [paused, reduced]);

  return <section className="warehouse-hero" aria-labelledby="warehouse-heading"
    onPointerMove={event => {
      if (event.pointerType !== "mouse") return;
      const size = event.currentTarget.getBoundingClientRect();
      pointer.current = { x: 2 * (event.clientX - size.left) / size.width - 1,
        y: 2 * (event.clientY - size.top) / size.height - 1 };
    }}
    onPointerLeave={() => { pointer.current = { x: 0, y: 0 }; }}>
    <div className="warehouse-copy">
      <h2 id="warehouse-heading">See where stock is standing still.</h2>
      <p>Track inventory health, sales inactivity, and capital at risk across your stores.</p>
      <button className="warehouse-cta" type="button" onClick={onInvestigate}>Explore inventory risk <ArrowUpRight size={17} aria-hidden="true" /></button>
    </div>
    <div className="warehouse-scene">
      <canvas ref={canvas} aria-hidden="true" />
      {!reduced && <button className="warehouse-motion" type="button"
        aria-label={paused ? "Play warehouse animation" : "Pause warehouse animation"}
        onClick={() => setPaused(value => !value)}>
        {paused ? <Play size={16} aria-hidden="true" /> : <Pause size={16} aria-hidden="true" />}
      </button>}
    </div>
  </section>;
}
