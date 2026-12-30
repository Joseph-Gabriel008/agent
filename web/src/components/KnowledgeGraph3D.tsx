import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import type { ConceptId, ConceptStatus, MasteryRow } from "../types";

const ORDER: ConceptId[] = ["variables", "conditions", "loops", "functions", "recursion"];

const LABELS: Record<ConceptId, { title: string; subtitle: string }> = {
  variables: { title: "Variables", subtitle: "Memory & Binding" },
  conditions: { title: "Conditions", subtitle: "Boolean Logic" },
  loops: { title: "Loops", subtitle: "Iteration & Bounds" },
  functions: { title: "Functions", subtitle: "Scope & Returns" },
  recursion: { title: "Recursion", subtitle: "Call Stack" },
};

const STATUS_META: Record<ConceptStatus, { color: number; hex: string; label: string }> = {
  mastered: { color: 0x10b981, hex: "#10B981", label: "Mastered" },
  learning: { color: 0xc9a24b, hex: "#C9A24B", label: "In Progress" },
  weak: { color: 0xf43f5e, hex: "#F43F5E", label: "Gap Identified" },
  locked: { color: 0x64748b, hex: "#64748B", label: "Upcoming" },
};

interface Props {
  mastery: MasteryRow[];
  activeConcept?: ConceptId;
  onSelectConcept?: (c: ConceptId) => void;
  height?: number;
}

export function KnowledgeGraph3D({
  mastery,
  activeConcept,
  onSelectConcept,
  height = 360,
}: Props) {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [hovered, setHovered] = useState<{
    id: ConceptId;
    status: ConceptStatus;
    score: string;
    x: number;
    y: number;
  } | null>(null);

  useEffect(() => {
    const el = mountRef.current;
    if (!el) return;

    const byId = new Map(mastery.map((m) => [m.concept_id, m]));
    const width = el.clientWidth || 800;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
    camera.position.set(0, 2.8, 12.2);

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(width, height);
    el.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.enablePan = false;
    controls.minDistance = 7;
    controls.maxDistance = 18;
    controls.maxPolarAngle = Math.PI * 0.62;
    controls.minPolarAngle = Math.PI * 0.18;

    // Academy warm studio lighting
    scene.add(new THREE.AmbientLight(0xdbeafe, 0.65));
    const keyLight = new THREE.DirectionalLight(0xfef3c7, 1.4);
    keyLight.position.set(6, 10, 8);
    scene.add(keyLight);
    const rimLight = new THREE.DirectionalLight(0x38bdf8, 0.7);
    rimLight.position.set(-8, -4, -6);
    scene.add(rimLight);

    // Subtle circular academy floor grid
    const gridHelper = new THREE.GridHelper(18, 18, 0x334155, 0x1e293b);
    gridHelper.position.y = -2.2;
    (gridHelper.material as THREE.Material).transparent = true;
    (gridHelper.material as THREE.Material).opacity = 0.35;
    scene.add(gridHelper);

    // Node positions in a sweeping ascending 3D arc
    const nodePositions = [
      new THREE.Vector3(-5.2, -0.5, 0.8),
      new THREE.Vector3(-2.6, 0.3, -0.9),
      new THREE.Vector3(0.0, 0.6, 0.6),
      new THREE.Vector3(2.6, 0.35, -0.7),
      new THREE.Vector3(5.2, 1.05, 0.4),
    ];

    const clickableMeshes: THREE.Mesh[] = [];
    const pulseMeshes: Array<{ ring: THREE.Mesh; phase: number; active: boolean }> = [];
    const disposables: Array<{ dispose: () => void }> = [];

    ORDER.forEach((cid, i) => {
      const row = byId.get(cid);
      const status: ConceptStatus = row?.status ?? "locked";
      const meta = STATUS_META[status];
      const pos = nodePositions[i];
      const isActive = cid === activeConcept;

      // Primary glowing sphere
      const sGeo = new THREE.SphereGeometry(isActive ? 0.72 : 0.58, 36, 36);
      const sMat = new THREE.MeshStandardMaterial({
        color: meta.color,
        emissive: meta.color,
        emissiveIntensity: isActive ? 0.55 : status === "weak" ? 0.38 : 0.2,
        roughness: 0.24,
        metalness: 0.38,
      });
      const sphere = new THREE.Mesh(sGeo, sMat);
      sphere.position.copy(pos);
      sphere.userData = {
        conceptId: cid,
        status,
        score: row?.best_score != null ? `${row.best_score} / 5` : "Not assessed",
      };
      scene.add(sphere);
      clickableMeshes.push(sphere);
      disposables.push(sGeo, sMat);

      // Brass halo ring
      const rGeo = new THREE.TorusGeometry(isActive ? 1.05 : 0.82, isActive ? 0.045 : 0.022, 12, 64);
      const rMat = new THREE.MeshBasicMaterial({
        color: isActive ? 0xe6c982 : meta.color,
        transparent: true,
        opacity: isActive ? 0.92 : 0.42,
      });
      const ring = new THREE.Mesh(rGeo, rMat);
      ring.position.copy(pos);
      ring.rotation.x = Math.PI * 0.42;
      scene.add(ring);
      pulseMeshes.push({ ring, phase: i * 1.1, active: isActive });
      disposables.push(rGeo, rMat);

      // Thin anchor pillar down to the grid
      const pGeo = new THREE.CylinderGeometry(0.012, 0.012, pos.y + 2.2, 8);
      const pMat = new THREE.MeshBasicMaterial({ color: 0x475569, transparent: true, opacity: 0.35 });
      const pillar = new THREE.Mesh(pGeo, pMat);
      pillar.position.set(pos.x, (pos.y - 2.2) / 2, pos.z);
      scene.add(pillar);
      disposables.push(pGeo, pMat);
    });

    // Curved prerequisite edges + flowing energy pulses
    const curves: THREE.QuadraticBezierCurve3[] = [];
    const pulses: Array<{ mesh: THREE.Mesh; curve: THREE.QuadraticBezierCurve3; offset: number }> = [];

    for (let i = 0; i < nodePositions.length - 1; i++) {
      const a = nodePositions[i];
      const b = nodePositions[i + 1];
      const mid = new THREE.Vector3((a.x + b.x) / 2, Math.max(a.y, b.y) + 0.65, (a.z + b.z) / 2);
      const curve = new THREE.QuadraticBezierCurve3(a, mid, b);
      curves.push(curve);

      const tubeGeo = new THREE.TubeGeometry(curve, 32, 0.032, 8, false);
      const tubeMat = new THREE.MeshBasicMaterial({ color: 0xc9a24b, transparent: true, opacity: 0.36 });
      const tube = new THREE.Mesh(tubeGeo, tubeMat);
      scene.add(tube);
      disposables.push(tubeGeo, tubeMat);

      const dotGeo = new THREE.SphereGeometry(0.09, 12, 12);
      const dotMat = new THREE.MeshBasicMaterial({ color: 0xfef3c7 });
      const dot = new THREE.Mesh(dotGeo, dotMat);
      scene.add(dot);
      pulses.push({ mesh: dot, curve, offset: i * 0.25 });
      disposables.push(dotGeo, dotMat);
    }

    // Floating background specks
    const spCount = 90;
    const spArr = new Float32Array(spCount * 3);
    for (let i = 0; i < spCount; i++) {
      spArr[i * 3] = (Math.random() - 0.5) * 18;
      spArr[i * 3 + 1] = Math.random() * 7 - 1.5;
      spArr[i * 3 + 2] = (Math.random() - 0.5) * 10;
    }
    const spGeo = new THREE.BufferGeometry();
    spGeo.setAttribute("position", new THREE.BufferAttribute(spArr, 3));
    const spMat = new THREE.PointsMaterial({ color: 0xc9a24b, size: 0.05, transparent: true, opacity: 0.38 });
    scene.add(new THREE.Points(spGeo, spMat));
    disposables.push(spGeo, spMat);

    // Raycasting for hover & click
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();

    const getHit = (e: MouseEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(clickableMeshes, false);
      return hits.length > 0 ? { hit: hits[0], rect } : null;
    };

    const onMove = (e: MouseEvent) => {
      const res = getHit(e);
      if (res) {
        renderer.domElement.style.cursor = "pointer";
        const d = res.hit.object.userData;
        setHovered({
          id: d.conceptId,
          status: d.status,
          score: d.score,
          x: e.clientX - res.rect.left,
          y: e.clientY - res.rect.top,
        });
      } else {
        renderer.domElement.style.cursor = "grab";
        setHovered(null);
      }
    };

    const onClick = (e: MouseEvent) => {
      const res = getHit(e);
      if (res && onSelectConcept) {
        onSelectConcept(res.hit.object.userData.conceptId);
      }
    };

    renderer.domElement.addEventListener("mousemove", onMove);
    renderer.domElement.addEventListener("click", onClick);

    const onResize = () => {
      if (!el) return;
      const w = el.clientWidth || 800;
      camera.aspect = w / height;
      camera.updateProjectionMatrix();
      renderer.setSize(w, height);
    };
    window.addEventListener("resize", onResize);

    let raf = 0;
    const clock = new THREE.Clock();
    const animate = () => {
      raf = requestAnimationFrame(animate);
      const t = clock.getElapsedTime();
      pulseMeshes.forEach(({ ring, phase, active }) => {
        ring.rotation.z = t * (active ? 0.8 : 0.25) + phase;
        const s = active ? 1 + Math.sin(t * 2.4 + phase) * 0.06 : 1;
        ring.scale.set(s, s, 1);
      });
      pulses.forEach(({ mesh, curve, offset }) => {
        const u = (t * 0.26 + offset) % 1;
        mesh.position.copy(curve.getPoint(u));
      });
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", onResize);
      renderer.domElement.removeEventListener("mousemove", onMove);
      renderer.domElement.removeEventListener("click", onClick);
      controls.dispose();
      disposables.forEach((d) => d.dispose());
      renderer.dispose();
      if (renderer.domElement.parentNode === el) el.removeChild(renderer.domElement);
    };
  }, [mastery, activeConcept, height, onSelectConcept]);

  return (
    <div className="academy-card relative overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-700/40 px-6 py-4">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#C9A24B]">
            Curriculum Constellation
          </p>
          <p className="mt-0.5 text-sm text-slate-300">
            Drag to orbit · Click any node to open its lecture and execution trace
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-4 text-xs text-slate-400">
          {Object.entries(STATUS_META).map(([k, v]) => (
            <span key={k} className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full" style={{ background: v.hex }} />
              {v.label}
            </span>
          ))}
        </div>
      </div>

      <div ref={mountRef} style={{ height }} className="relative w-full" />

      {/* Clean quick-select pill bar below canvas */}
      <div className="flex flex-wrap items-center justify-center gap-2 border-t border-slate-700/40 px-4 py-3">
        {ORDER.map((cid, idx) => {
          const row = mastery.find((m) => m.concept_id === cid);
          const status = row?.status ?? "locked";
          const meta = STATUS_META[status];
          const isActive = cid === activeConcept;
          return (
            <button
              key={cid}
              type="button"
              onClick={() => onSelectConcept?.(cid)}
              className={`flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs font-medium transition ${
                isActive
                  ? "border-[#C9A24B] bg-[#C9A24B]/15 text-[#FEF3C7]"
                  : "border-slate-700/60 bg-slate-900/60 text-slate-300 hover:border-[#C9A24B]/50 hover:text-white"
              }`}
            >
              <span className="h-2 w-2 rounded-full" style={{ background: meta.hex }} />
              <span>
                {idx + 1}. {LABELS[cid].title}
              </span>
              {row?.best_score != null && (
                <span className="text-[11px] text-slate-400">{row.best_score}/5</span>
              )}
            </button>
          );
        })}
      </div>

      {hovered && (
        <div
          className="pointer-events-none absolute z-20 rounded-xl border border-[#C9A24B]/40 bg-[#0B1120]/95 px-3.5 py-2.5 text-xs shadow-2xl"
          style={{
            left: Math.min(hovered.x + 14, 580),
            top: Math.max(hovered.y + 42, 68),
          }}
        >
          <p className="font-semibold text-white">{LABELS[hovered.id].title}</p>
          <p className="text-slate-400">{LABELS[hovered.id].subtitle}</p>
          <p className="mt-1 font-mono text-[11px]" style={{ color: STATUS_META[hovered.status].hex }}>
            {STATUS_META[hovered.status].label} · {hovered.score}
          </p>
        </div>
      )}
    </div>
  );
}
