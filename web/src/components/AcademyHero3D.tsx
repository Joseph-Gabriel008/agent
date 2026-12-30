import { useEffect, useRef } from "react";
import * as THREE from "three";

/**
 * Subtle prestigious Academy 3D backdrop:
 * floating brass wireframed geometry + soft dust particles with gentle mouse parallax.
 */
export function AcademyHero3D({ className = "" }: { className?: string }) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const scene = new THREE.Scene();
    const width = el.clientWidth || 800;
    const height = el.clientHeight || 500;
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
    camera.position.set(0, 0, 12);

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(width, height);
    el.appendChild(renderer.domElement);

    const group = new THREE.Group();
    scene.add(group);

    // Outer brass geodesic shell
    const outerGeo = new THREE.IcosahedronGeometry(3.8, 1);
    const outerMat = new THREE.MeshBasicMaterial({
      color: 0xc9a24b,
      wireframe: true,
      transparent: true,
      opacity: 0.16,
    });
    const outerMesh = new THREE.Mesh(outerGeo, outerMat);
    outerMesh.position.set(3.4, 0.2, -1);
    group.add(outerMesh);

    // Inner glowing octahedron core
    const innerGeo = new THREE.OctahedronGeometry(1.7, 0);
    const innerMat = new THREE.MeshBasicMaterial({
      color: 0xe6c982,
      wireframe: true,
      transparent: true,
      opacity: 0.28,
    });
    const innerMesh = new THREE.Mesh(innerGeo, innerMat);
    innerMesh.position.copy(outerMesh.position);
    group.add(innerMesh);

    // Subtle orbit rings
    const ringGeo = new THREE.TorusGeometry(4.9, 0.018, 8, 96);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0xc9a24b,
      transparent: true,
      opacity: 0.22,
    });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    ring.position.copy(outerMesh.position);
    ring.rotation.x = Math.PI * 0.36;
    ring.rotation.y = Math.PI * 0.15;
    group.add(ring);

    // Ambient golden dust field
    const count = 180;
    const positions = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 26;
      positions[i * 3 + 1] = (Math.random() - 0.5) * 14;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 10 - 2;
    }
    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    const pMat = new THREE.PointsMaterial({
      color: 0xe6c982,
      size: 0.06,
      transparent: true,
      opacity: 0.45,
    });
    const stars = new THREE.Points(pGeo, pMat);
    scene.add(stars);

    let mouseX = 0;
    let mouseY = 0;
    const onMove = (e: MouseEvent) => {
      mouseX = (e.clientX / window.innerWidth - 0.5) * 0.8;
      mouseY = (e.clientY / window.innerHeight - 0.5) * 0.5;
    };
    window.addEventListener("mousemove", onMove);

    const onResize = () => {
      if (!el) return;
      const w = el.clientWidth || 800;
      const h = el.clientHeight || 500;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener("resize", onResize);

    let raf = 0;
    const clock = new THREE.Clock();
    const animate = () => {
      raf = requestAnimationFrame(animate);
      const t = clock.getElapsedTime();
      outerMesh.rotation.y = t * 0.11;
      outerMesh.rotation.x = t * 0.06;
      innerMesh.rotation.y = -t * 0.22;
      innerMesh.rotation.z = t * 0.12;
      ring.rotation.z = t * 0.05;
      stars.rotation.y = t * 0.015;
      group.position.x += (mouseX * 0.7 - group.position.x) * 0.04;
      group.position.y += (-mouseY * 0.5 - group.position.y) * 0.04;
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("resize", onResize);
      outerGeo.dispose();
      outerMat.dispose();
      innerGeo.dispose();
      innerMat.dispose();
      ringGeo.dispose();
      ringMat.dispose();
      pGeo.dispose();
      pMat.dispose();
      renderer.dispose();
      if (renderer.domElement.parentNode === el) {
        el.removeChild(renderer.domElement);
      }
    };
  }, []);

  return <div ref={containerRef} className={`pointer-events-none ${className}`} />;
}
