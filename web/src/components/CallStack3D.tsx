import { useEffect, useRef } from "react";
import * as THREE from "three";

/**
 * Interactive 3D Call-Stack Tower that visualizes active stack frames pushing
 * and popping during Python execution tracing (zero code execution).
 */
export function CallStack3D({ stack }: { stack: string[] }) {
  const ref = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    const width = el.clientWidth || 280;
    const height = 220;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 100);
    camera.position.set(4.5, 3.2, 5.8);
    camera.lookAt(0, 0.9, 0);

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(width, height);
    el.appendChild(renderer.domElement);

    scene.add(new THREE.AmbientLight(0xe2e8f0, 0.7));
    const dir = new THREE.DirectionalLight(0xfef3c7, 1.3);
    dir.position.set(5, 8, 5);
    scene.add(dir);

    const baseGeo = new THREE.BoxGeometry(3.2, 0.12, 2.2);
    const baseMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.7 });
    const base = new THREE.Mesh(baseGeo, baseMat);
    base.position.y = -0.15;
    scene.add(base);

    const disposables: Array<{ dispose: () => void }> = [baseGeo, baseMat];
    const blocks: THREE.Mesh[] = [];

    stack.forEach((frame, idx) => {
      const isTop = idx === stack.length - 1;
      const geo = new THREE.BoxGeometry(2.7, 0.56, 1.7);
      const mat = new THREE.MeshStandardMaterial({
        color: isTop ? 0xc9a24b : 0x334155,
        emissive: isTop ? 0xc9a24b : 0x0f172a,
        emissiveIntensity: isTop ? 0.35 : 0.1,
        roughness: 0.3,
        metalness: 0.35,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.y = 0.25 + idx * 0.72;
      scene.add(mesh);
      blocks.push(mesh);
      disposables.push(geo, mat);

      // Subtle wireframe edge
      const eGeo = new THREE.EdgesGeometry(geo);
      const eMat = new THREE.LineBasicMaterial({ color: isTop ? 0xfef3c7 : 0x64748b, transparent: true, opacity: 0.6 });
      const edges = new THREE.LineSegments(eGeo, eMat);
      mesh.add(edges);
      disposables.push(eGeo, eMat);

      void frame;
    });

    let raf = 0;
    const clock = new THREE.Clock();
    const animate = () => {
      raf = requestAnimationFrame(animate);
      const t = clock.getElapsedTime();
      scene.rotation.y = Math.sin(t * 0.35) * 0.22;
      blocks.forEach((b, i) => {
        if (i === blocks.length - 1) {
          b.position.y = 0.25 + i * 0.72 + Math.sin(t * 2.5) * 0.04;
        }
      });
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(raf);
      disposables.forEach((d) => d.dispose());
      renderer.dispose();
      if (renderer.domElement.parentNode === el) el.removeChild(renderer.domElement);
    };
  }, [stack]);

  return (
    <div className="overflow-hidden rounded-xl border border-slate-700/50 bg-[#0B1120]/80">
      <div className="flex items-center justify-between border-b border-slate-800 px-3 py-2 text-[11px] uppercase tracking-[0.16em] text-[#C9A24B]">
        <span>3D Call Stack</span>
        <span className="font-mono text-slate-400">{stack.length} frame(s)</span>
      </div>
      <div ref={ref} className="w-full" />
      <div className="flex flex-col-reverse gap-1 border-t border-slate-800 p-2.5">
        {stack.map((f, i) => (
          <div
            key={`${f}-${i}`}
            className={`rounded-md px-2.5 py-1 font-mono text-xs ${
              i === stack.length - 1
                ? "bg-[#C9A24B]/20 text-[#FEF3C7] ring-1 ring-[#C9A24B]/40"
                : "bg-slate-900/70 text-slate-400"
            }`}
          >
            {f}
          </div>
        ))}
      </div>
    </div>
  );
}
