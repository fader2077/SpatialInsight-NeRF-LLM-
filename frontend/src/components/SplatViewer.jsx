import React, { useRef, useEffect, useState } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { OrbitControls, PerspectiveCamera } from '@react-three/drei'
import * as THREE from 'three'
import './SplatViewer.css'

// 3D Gaussian Splat 載入器 (簡化版本)
function SplatMesh({ url }) {
    const meshRef = useRef()
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        if (!url) return

        // TODO: 實作 .splat 或 .ply 檔案載入
        // 這裡使用簡化的點雲表示
        const geometry = new THREE.BufferGeometry()

        // 生成模擬點雲
        const vertices = []
        const colors = []

        for (let i = 0; i < 100000; i++) {
            vertices.push(
                (Math.random() - 0.5) * 10,
                (Math.random() - 0.5) * 10,
                (Math.random() - 0.5) * 10
            )

            colors.push(
                Math.random(),
                Math.random(),
                Math.random()
            )
        }

        geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3))
        geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3))

        if (meshRef.current) {
            meshRef.current.geometry = geometry
            setLoading(false)
        }

        return () => {
            geometry.dispose()
        }
    }, [url])

    if (!url || loading) {
        return (
            <mesh>
                <boxGeometry args={[1, 1, 1]} />
                <meshStandardMaterial color="#667eea" wireframe />
            </mesh>
        )
    }

    return (
        <points ref={meshRef}>
            <pointsMaterial
                size={0.02}
                vertexColors
                transparent
                opacity={0.8}
                sizeAttenuation
            />
        </points>
    )
}

// 查詢結果視覺化 (bounding box)
function QueryVisualization({ result }) {
    if (!result || !result.bounding_box) return null

    const { min, max, center } = result.bounding_box
    const size = [
        max[0] - min[0],
        max[1] - min[1],
        max[2] - min[2]
    ]

    return (
        <group position={center}>
            {/* Bounding Box */}
            <mesh>
                <boxGeometry args={size} />
                <meshBasicMaterial
                    color="#ff6b6b"
                    wireframe
                    transparent
                    opacity={0.6}
                />
            </mesh>

            {/* Center Marker */}
            <mesh>
                <sphereGeometry args={[0.1, 16, 16]} />
                <meshBasicMaterial color="#ff6b6b" />
            </mesh>
        </group>
    )
}

// 場景設定
function Scene({ sceneUrl, queryResult }) {
    return (
        <>
            {/* 照明 */}
            <ambientLight intensity={0.5} />
            <directionalLight position={[10, 10, 5]} intensity={1} />

            {/* 網格地板 */}
            <gridHelper args={[20, 20, '#333', '#1a1a1a']} />

            {/* 3D Splat */}
            {sceneUrl && <SplatMesh url={sceneUrl} />}

            {/* 查詢結果視覺化 */}
            {queryResult && <QueryVisualization result={queryResult} />}
        </>
    )
}

// 主元件
export default function SplatViewer({ sceneId, queryResult }) {
    const [sceneUrl, setSceneUrl] = useState(null)

    useEffect(() => {
        if (sceneId) {
            // 載入場景模型
            // TODO: 從後端 API 取得模型 URL
            setSceneUrl(`/api/models/${sceneId}/splat.ply`)
        }
    }, [sceneId])

    return (
        <div className="splat-viewer">
            <Canvas>
                <PerspectiveCamera makeDefault position={[5, 5, 5]} />
                <OrbitControls
                    enableDamping
                    dampingFactor={0.05}
                    minDistance={1}
                    maxDistance={50}
                />
                <Scene sceneUrl={sceneUrl} queryResult={queryResult} />
            </Canvas>

            {/* 載入狀態 */}
            {!sceneId && (
                <div className="viewer-placeholder">
                    <div className="placeholder-content">
                        <h3>No Scene Loaded</h3>
                        <p>Upload a video or select an existing scene to begin</p>
                    </div>
                </div>
            )}

            {/* 控制提示 */}
            <div className="viewer-controls">
                <span>🖱️ Left: Rotate</span>
                <span>🖱️ Right: Pan</span>
                <span>🖱️ Scroll: Zoom</span>
            </div>
        </div>
    )
}
