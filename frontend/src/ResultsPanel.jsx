import React from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Info, CheckCircle2, AlertCircle } from 'lucide-react';

const ResultsPanel = ({ data, activeMode, onToggleMode, onRefresh, loading }) => {
    if (!data) return null;

    const { qaoa, baseline, hours_saved } = data;
    const activeData = activeMode === 'qaoa' ? qaoa : baseline;
    
    const chartData = qaoa.cost_history.map((cost, idx) => ({
        iteration: idx,
        cost: -cost // invert for better visualization of minimization
    }));

    return (
        <div className="results-panel">
            <div className="header">
                <h1>Amphan Quantum</h1>
                <p>Cyclone Evacuation Routing</p>
            </div>

            <button 
                className="btn-primary" 
                onClick={onRefresh}
                disabled={loading}
                style={{ marginBottom: '1.5rem' }}
            >
                {loading ? 'Solving...' : 'Recalculate Routes'}
            </button>

            <div className="card">
                <h3>Evacuation Summary</h3>
                <div className="metric-grid">
                    <div className="metric">
                        <span className="metric-value" style={{ color: activeMode === 'qaoa' ? '#22c55e' : '#64748b' }}>
                            {activeData.clearance_hours}h
                        </span>
                        <span className="metric-label">Clearance Time</span>
                    </div>
                    <div className="metric">
                        <span className="metric-value">
                            {hours_saved > 0 ? `+${hours_saved}` : hours_saved}h
                        </span>
                        <span className="metric-label">Efficiency Gain</span>
                    </div>
                </div>
            </div>

            <div className="card">
                <h3>Strategy Comparison</h3>
                <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem' }}>
                    <button 
                        className={`btn-primary ${activeMode === 'qaoa' ? '' : 'btn-outline'}`}
                        style={{ background: activeMode === 'qaoa' ? '#22c55e' : '#f1f5f9', color: activeMode === 'qaoa' ? 'white' : '#1e293b' }}
                        onClick={() => onToggleMode('qaoa')}
                    >
                        QAOA (Quantum)
                    </button>
                    <button 
                        className={`btn-primary ${activeMode === 'baseline' ? '' : 'btn-outline'}`}
                        style={{ background: activeMode === 'baseline' ? '#64748b' : '#f1f5f9', color: activeMode === 'baseline' ? 'white' : '#1e293b' }}
                        onClick={() => onToggleMode('baseline')}
                    >
                        Greedy (Classical)
                    </button>
                </div>
                <p style={{ fontSize: '0.75rem', color: '#64748b' }}>
                    {activeMode === 'qaoa' 
                        ? "Optimized using Quantum Approximate Optimization Algorithm (QAOA) to minimize total travel time and avoid flooded routes." 
                        : "Classical nearest-neighbor approach without system-wide optimization."}
                </p>
            </div>

            <div className="card">
                <h3>QAOA Convergence</h3>
                <div style={{ height: '150px', width: '100%' }}>
                    <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={chartData}>
                            <CartesianGrid strokeDasharray="3 3" vertical={false} />
                            <XAxis dataKey="iteration" hide />
                            <YAxis hide />
                            <Tooltip labelStyle={{ display: 'none' }} />
                            <Line type="monotone" dataKey="cost" stroke="#22c55e" strokeWidth={2} dot={false} />
                        </LineChart>
                    </ResponsiveContainer>
                </div>
                <p style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '0.5rem', textAlign: 'center' }}>
                    Optimization Cost over Iterations
                </p>
            </div>

            <div className="card">
                <h3>Details</h3>
                <div style={{ maxHeight: '200px', overflowY: 'auto', fontSize: '0.8125rem' }}>
                    {activeData.routes.map((route, idx) => (
                        <div key={idx} style={{ marginBottom: '0.5rem', paddingBottom: '0.5rem', borderBottom: '1px solid #f1f5f9' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 600 }}>
                                <span>{route.village_name}</span>
                                <span>&rarr; {route.shelter_name}</span>
                            </div>
                            <div style={{ display: 'flex', justifyContent: 'space-between', color: '#64748b' }}>
                                <span>Risk: {(route.flood_risk * 100).toFixed(0)}%</span>
                                <span>{route.travel_time_hr}h</span>
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
};

export default ResultsPanel;
