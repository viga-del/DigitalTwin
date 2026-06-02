/**
 * 3D Transformer model using React Three Fiber.
 * Color-codes components (core, windings, bushings) based on health status.
 */
import { useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Text } from '@react-three/drei';

const COLOR_MAP = { GREEN: '#00e676', YELLOW: '#ffea00', RED: '#ff1744' };

function TransformerBody({ color }) {
  const meshRef = useRef();
  useFrame((_, delta) => {
    if (meshRef.current) meshRef.current.rotation.y += delta * 0.2;
  });

  const c = COLOR_MAP[color] || COLOR_MAP.GREEN;

  return (
    <group ref={meshRef}>
      {/* Main tank */}
      <mesh position={[0, 0, 0]}>
        <boxGeometry args={[2, 3, 1.5]} />
        <meshStandardMaterial color="#1a2a4a" metalness={0.8} roughness={0.3} />
      </mesh>
      {/* Magnetic core */}
      <mesh position={[0, 0, 0]}>
        <boxGeometry args={[0.4, 2.5, 0.4]} />
        <meshStandardMaterial color={c} emissive={c} emissiveIntensity={0.4} />
      </mesh>
      {/* Primary winding */}
      <mesh position={[-0.5, 0, 0]}>
        <cylinderGeometry args={[0.35, 0.35, 2, 16]} />
        <meshStandardMaterial color={c} emissive={c} emissiveIntensity={0.3} wireframe />
      </mesh>
      {/* Secondary winding */}
      <mesh position={[0.5, 0, 0]}>
        <cylinderGeometry args={[0.35, 0.35, 2, 16]} />
        <meshStandardMaterial color={c} emissive={c} emissiveIntensity={0.3} wireframe />
      </mesh>
      {/* Bushings top */}
      {[-0.6, 0, 0.6].map((x, i) => (
        <mesh key={i} position={[x, 1.8, 0]}>
          <cylinderGeometry args={[0.08, 0.12, 0.6, 8]} />
          <meshStandardMaterial color={c} emissive={c} emissiveIntensity={0.5} />
        </mesh>
      ))}
      {/* Radiators */}
      {[-1.2, 1.2].map((x, i) => (
        <mesh key={i} position={[x, 0, 0]}>
          <boxGeometry args={[0.15, 2.5, 1.2]} />
          <meshStandardMaterial color="#2a3a5a" metalness={0.6} />
        </mesh>
      ))}
    </group>
  );
}

export default function Transformer3D({ colorCode = 'GREEN', transformerId = 'TR-01' }) {
  return (
    <div style={{ width: '100%', height: 320, borderRadius: 12, overflow: 'hidden',
                  background: 'linear-gradient(135deg, #0d1b2a, #1a2a4a)' }}>
      <Canvas camera={{ position: [4, 3, 5], fov: 45 }}>
        <ambientLight intensity={0.4} />
        <pointLight position={[5, 5, 5]} intensity={1.2} />
        <pointLight position={[-5, -5, -5]} intensity={0.4} color="#4488ff" />
        <TransformerBody color={colorCode} />
        <Text position={[0, -2.2, 0]} fontSize={0.3} color="#88aaff">
          {transformerId}
        </Text>
        <OrbitControls enableZoom={true} autoRotate={false} />
      </Canvas>
    </div>
  );
}
