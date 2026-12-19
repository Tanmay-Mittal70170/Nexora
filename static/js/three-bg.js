// ══════════════════════════════════════════════════════════
//  Three.js 3D Animated Background — Nexora Labs
// ══════════════════════════════════════════════════════════

(function () {
  const canvas = document.getElementById('bg-canvas');
  if (!canvas || typeof THREE === 'undefined') return;

  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.1, 1000);
  camera.position.z = 30;

  // Wireframe Icosahedron (Acid Sky Cyan)
  const geo1 = new THREE.IcosahedronGeometry(10, 1);
  const mat1 = new THREE.MeshBasicMaterial({ color: 0x06b6d4, wireframe: true, transparent: true, opacity: 0.1 });
  const mesh1 = new THREE.Mesh(geo1, mat1);
  scene.add(mesh1);

  // Wireframe TorusKnot (Bio Lime)
  const geo2 = new THREE.TorusKnotGeometry(5, 1.4, 64, 8);
  const mat2 = new THREE.MeshBasicMaterial({ color: 0xa3e635, wireframe: true, transparent: true, opacity: 0.08 });
  const mesh2 = new THREE.Mesh(geo2, mat2);
  mesh2.position.set(-16, -4, -12);
  scene.add(mesh2);

  // Octahedron (Ice Cyan Accent)
  const geo3 = new THREE.OctahedronGeometry(4, 0);
  const mat3 = new THREE.MeshBasicMaterial({ color: 0x67e8f9, wireframe: true, transparent: true, opacity: 0.1 });
  const mesh3 = new THREE.Mesh(geo3, mat3);
  mesh3.position.set(17, 7, -14);
  scene.add(mesh3);

  // 3D Starfield Particles
  const particleCount = 350;
  const positions = new Float32Array(particleCount * 3);
  for (let i = 0; i < particleCount * 3; i++) {
    positions[i] = (Math.random() - 0.5) * 110;
  }
  const pGeo = new THREE.BufferGeometry();
  pGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  const pMat = new THREE.PointsMaterial({ color: 0x67e8f9, size: 0.16, transparent: true, opacity: 0.55 });
  const points = new THREE.Points(pGeo, pMat);
  scene.add(points);

  // Subtle Cyber Grid Floor
  const gridHelper = new THREE.GridHelper(90, 24, 0x06b6d4, 0xa3e635);
  gridHelper.position.y = -20;
  gridHelper.material.transparent = true;
  gridHelper.material.opacity = 0.05;
  scene.add(gridHelper);

  let mouseX = 0, mouseY = 0;
  document.addEventListener('mousemove', (e) => {
    mouseX = (e.clientX / window.innerWidth - 0.5) * 2;
    mouseY = (e.clientY / window.innerHeight - 0.5) * 2;
  });

  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  let frame = 0;
  function animate() {
    requestAnimationFrame(animate);
    frame += 0.005;

    mesh1.rotation.x = frame * 0.3;
    mesh1.rotation.y = frame * 0.5;
    mesh2.rotation.x = -frame * 0.35;
    mesh2.rotation.y = frame * 0.45;
    mesh3.rotation.x = frame * 0.5;
    mesh3.rotation.z = frame * 0.3;
    points.rotation.y = frame * 0.08;

    camera.position.x += (mouseX * 3 - camera.position.x) * 0.03;
    camera.position.y += (-mouseY * 3 - camera.position.y) * 0.03;
    camera.lookAt(scene.position);

    renderer.render(scene, camera);
  }
  animate();

  // Floating DOM Particles
  const pContainer = document.getElementById('particles');
  if (pContainer) {
    for (let i = 0; i < 45; i++) {
      const p = document.createElement('div');
      p.className = 'particle';
      p.style.cssText = `
        left: ${Math.random() * 100}%;
        width: ${Math.random() * 3 + 1}px;
        height: ${Math.random() * 3 + 1}px;
        animation-duration: ${Math.random() * 10 + 8}s;
        animation-delay: ${Math.random() * 10}s;
        background: ${Math.random() > 0.5 ? '#06b6d4' : '#a3e635'};
      `;
      pContainer.appendChild(p);
    }
  }
})();
