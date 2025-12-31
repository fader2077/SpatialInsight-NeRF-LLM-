import React, { useState, useEffect } from 'react'
import axios from 'axios'
import './QueryPanel.css'

export default function QueryPanel({ onSceneSelect, onQueryResult, selectedScene }) {
    const [activeTab, setActiveTab] = useState('upload') // upload, scenes, query, analyze
    const [scenes, setScenes] = useState([])
    const [tasks, setTasks] = useState({})
    const [loading, setLoading] = useState(false)

    // 查詢參數
    const [semanticQuery, setSemanticQuery] = useState('')
    const [analysisQuestion, setAnalysisQuestion] = useState('')
    const [analysisResult, setAnalysisResult] = useState(null)

    // 載入場景列表
    useEffect(() => {
        loadScenes()
    }, [])

    const loadScenes = async () => {
        try {
            const response = await axios.get('/api/scenes')
            setScenes(response.data.scenes)
        } catch (error) {
            console.error('Failed to load scenes:', error)
        }
    }

    // 上傳影片
    const handleVideoUpload = async (event) => {
        const file = event.target.files[0]
        if (!file) return

        const formData = new FormData()
        formData.append('file', file)

        setLoading(true)
        try {
            const response = await axios.post('/api/upload', formData, {
                params: { fps: 2.0, max_frames: 300 }
            })

            const taskId = response.data.task_id
            setTasks(prev => ({ ...prev, [taskId]: { status: 'pending' } }))

            // 開始輪詢任務狀態
            pollTaskStatus(taskId)

            alert(`Upload successful! Task ID: ${taskId}`)
        } catch (error) {
            console.error('Upload failed:', error)
            alert('Upload failed: ' + error.message)
        } finally {
            setLoading(false)
        }
    }

    // 輪詢任務狀態
    const pollTaskStatus = async (taskId) => {
        const interval = setInterval(async () => {
            try {
                const response = await axios.get(`/api/tasks/${taskId}`)
                const task = response.data

                setTasks(prev => ({ ...prev, [taskId]: task }))

                if (task.status === 'completed' || task.status === 'failed') {
                    clearInterval(interval)
                    loadScenes() // 重新載入場景列表
                }
            } catch (error) {
                console.error('Failed to poll task:', error)
                clearInterval(interval)
            }
        }, 3000) // 每 3 秒檢查一次
    }

    // 執行語意查詢
    const handleSemanticQuery = async () => {
        if (!selectedScene || !semanticQuery) return

        setLoading(true)
        try {
            const response = await axios.post('/api/query', {
                scene_id: selectedScene,
                text_prompt: semanticQuery,
                threshold: 0.5,
                render_topdown: true
            })

            onQueryResult(response.data)
            alert('Query successful!')
        } catch (error) {
            console.error('Query failed:', error)
            alert('Query failed: ' + error.message)
        } finally {
            setLoading(false)
        }
    }

    // 執行空間分析 (VLM)
    const handleSpatialAnalysis = async () => {
        if (!selectedScene || !analysisQuestion) return

        setLoading(true)
        setAnalysisResult(null)

        try {
            const response = await axios.post('/api/analyze', {
                scene_id: selectedScene,
                question: analysisQuestion,
                use_topdown: true
            })

            setAnalysisResult(response.data)
        } catch (error) {
            console.error('Analysis failed:', error)
            alert('Analysis failed: ' + error.message)
        } finally {
            setLoading(false)
        }
    }

    return (
        <div className="query-panel">
            {/* Tab Navigation */}
            <div className="tab-nav">
                <button
                    className={activeTab === 'upload' ? 'active' : ''}
                    onClick={() => setActiveTab('upload')}
                >
                    📤 Upload
                </button>
                <button
                    className={activeTab === 'scenes' ? 'active' : ''}
                    onClick={() => setActiveTab('scenes')}
                >
                    🗂️ Scenes
                </button>
                <button
                    className={activeTab === 'query' ? 'active' : ''}
                    onClick={() => setActiveTab('query')}
                    disabled={!selectedScene}
                >
                    🔍 Query
                </button>
                <button
                    className={activeTab === 'analyze' ? 'active' : ''}
                    onClick={() => setActiveTab('analyze')}
                    disabled={!selectedScene}
                >
                    🤖 Analyze
                </button>
            </div>

            {/* Tab Content */}
            <div className="tab-content">
                {/* Upload Tab */}
                {activeTab === 'upload' && (
                    <div className="tab-pane">
                        <h3>Upload Video</h3>
                        <p className="hint">Upload a phone video to create a 3D scene</p>

                        <div className="upload-area">
                            <input
                                type="file"
                                accept="video/*"
                                onChange={handleVideoUpload}
                                disabled={loading}
                                id="video-upload"
                            />
                            <label htmlFor="video-upload" className="upload-label">
                                {loading ? '⏳ Uploading...' : '📁 Choose Video File'}
                            </label>
                        </div>

                        {/* Tasks Status */}
                        {Object.keys(tasks).length > 0 && (
                            <div className="tasks-list">
                                <h4>Processing Tasks</h4>
                                {Object.entries(tasks).map(([taskId, task]) => (
                                    <div key={taskId} className="task-item">
                                        <div className="task-header">
                                            <span className={`task-status ${task.status}`}>
                                                {task.status}
                                            </span>
                                            <span className="task-progress">{task.progress}%</span>
                                        </div>
                                        <div className="task-message">{task.message}</div>
                                        {task.progress > 0 && (
                                            <div className="progress-bar">
                                                <div
                                                    className="progress-fill"
                                                    style={{ width: `${task.progress}%` }}
                                                />
                                            </div>
                                        )}
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                )}

                {/* Scenes Tab */}
                {activeTab === 'scenes' && (
                    <div className="tab-pane">
                        <h3>Available Scenes</h3>
                        <p className="hint">Select a scene to load in the viewer</p>

                        <div className="scenes-list">
                            {scenes.length === 0 ? (
                                <div className="empty-state">
                                    <p>No scenes available</p>
                                    <p className="small">Upload a video to create a scene</p>
                                </div>
                            ) : (
                                scenes.map(scene => (
                                    <div
                                        key={scene.scene_id}
                                        className={`scene-item ${selectedScene === scene.scene_id ? 'selected' : ''}`}
                                        onClick={() => onSceneSelect(scene.scene_id)}
                                    >
                                        <div className="scene-name">{scene.scene_id}</div>
                                        <div className="scene-info">
                                            {scene.model_trained ? '✓ Model Trained' : '⏳ Training Required'}
                                        </div>
                                    </div>
                                ))
                            )}
                        </div>
                    </div>
                )}

                {/* Query Tab */}
                {activeTab === 'query' && (
                    <div className="tab-pane">
                        <h3>Semantic 3D Query</h3>
                        <p className="hint">Search for objects in the 3D scene</p>

                        <div className="input-group">
                            <label>Text Query</label>
                            <input
                                type="text"
                                value={semanticQuery}
                                onChange={(e) => setSemanticQuery(e.target.value)}
                                placeholder="e.g., chair, table, window"
                                disabled={loading}
                            />
                        </div>

                        <button
                            className="btn-primary"
                            onClick={handleSemanticQuery}
                            disabled={loading || !semanticQuery}
                        >
                            {loading ? '⏳ Querying...' : '🔍 Search'}
                        </button>

                        <div className="examples">
                            <p className="small">Examples:</p>
                            <div className="example-chips">
                                <span onClick={() => setSemanticQuery('chair')}>chair</span>
                                <span onClick={() => setSemanticQuery('table')}>table</span>
                                <span onClick={() => setSemanticQuery('window')}>window</span>
                                <span onClick={() => setSemanticQuery('door')}>door</span>
                            </div>
                        </div>
                    </div>
                )}

                {/* Analyze Tab */}
                {activeTab === 'analyze' && (
                    <div className="tab-pane">
                        <h3>Spatial Analysis (VLM)</h3>
                        <p className="hint">Ask questions about the space using local AI</p>

                        <div className="input-group">
                            <label>Question</label>
                            <textarea
                                value={analysisQuestion}
                                onChange={(e) => setAnalysisQuestion(e.target.value)}
                                placeholder="e.g., Where is the best place to put a 2x1 meter desk?"
                                rows={4}
                                disabled={loading}
                            />
                        </div>

                        <button
                            className="btn-primary"
                            onClick={handleSpatialAnalysis}
                            disabled={loading || !analysisQuestion}
                        >
                            {loading ? '🤖 Analyzing...' : '🤖 Analyze with AI'}
                        </button>

                        {/* Analysis Result */}
                        {analysisResult && (
                            <div className="analysis-result">
                                <h4>Analysis Result</h4>
                                <div className="result-answer">
                                    {analysisResult.answer}
                                </div>

                                {analysisResult.coordinates && (
                                    <div className="result-coords">
                                        <strong>Coordinates:</strong>
                                        <pre>{JSON.stringify(analysisResult.coordinates, null, 2)}</pre>
                                    </div>
                                )}

                                {analysisResult.reasoning && (
                                    <div className="result-reasoning">
                                        <strong>Reasoning:</strong>
                                        <p>{analysisResult.reasoning}</p>
                                    </div>
                                )}

                                {analysisResult.visualization_url && (
                                    <div className="result-vis">
                                        <img src={analysisResult.visualization_url} alt="Visualization" />
                                    </div>
                                )}
                            </div>
                        )}

                        <div className="examples">
                            <p className="small">Example Questions:</p>
                            <div className="example-list">
                                <p onClick={() => setAnalysisQuestion('Where should I place a new sofa?')}>
                                    • Where should I place a new sofa?
                                </p>
                                <p onClick={() => setAnalysisQuestion('Which area has the most natural light?')}>
                                    • Which area has the most natural light?
                                </p>
                                <p onClick={() => setAnalysisQuestion('Where is the best spot for a desk?')}>
                                    • Where is the best spot for a desk?
                                </p>
                            </div>
                        </div>
                    </div>
                )}
            </div>
        </div>
    )
}
