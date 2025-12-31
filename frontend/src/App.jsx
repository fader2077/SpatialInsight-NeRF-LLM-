import React, { useState } from 'react'
import SplatViewer from './components/SplatViewer'
import QueryPanel from './components/QueryPanel'
import './App.css'

function App() {
    const [selectedScene, setSelectedScene] = useState(null)
    const [queryResult, setQueryResult] = useState(null)

    return (
        <div className="app">
            {/* Header */}
            <header className="header">
                <div className="header-content">
                    <h1>🎯 SpatialInsight</h1>
                    <p>Open Source Spatial Reasoning with 3DGS + Local VLM</p>
                </div>
                <div className="header-status">
                    <span className="status-badge">✓ Zero API Cost</span>
                    <span className="status-badge">✓ Local VLM</span>
                </div>
            </header>

            {/* Main Content */}
            <div className="main-content">
                {/* Left Panel: 3D Viewer */}
                <div className="viewer-container">
                    <SplatViewer
                        sceneId={selectedScene}
                        queryResult={queryResult}
                    />
                </div>

                {/* Right Panel: Query Interface */}
                <div className="control-panel">
                    <QueryPanel
                        onSceneSelect={setSelectedScene}
                        onQueryResult={setQueryResult}
                        selectedScene={selectedScene}
                    />
                </div>
            </div>
        </div>
    )
}

export default App
