import React from 'react';
import { Settings, Wind, Users, ShieldAlert, Cpu } from 'lucide-react';

const SimulationSidebar = ({ 
    params, 
    setParams, 
    simData,
    onPopulationChange,
    onRun, 
    loading 
}) => {
    const handleChange = (e) => {
        const { name, value } = e.target;
        setParams(prev => ({
            ...prev,
            [name]: name === 'p' || name === 'max_iter' ? parseInt(value) : parseFloat(value)
        }));
    };

    return (
        <div className="results-panel" style={{ borderLeft: 'none', borderRight: '1px solid var(--border)' }}>
            <div className="header">
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <Settings size={20} color="var(--primary)" />
                    <h1>Simulation</h1>
                </div>
                <p>Adjust parameters & environment</p>
            </div>

            <div className="card">
                <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <Cpu size={16} /> Optimization (QAOA)
                </h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                    <div>
                        <label className="metric-label">QAOA Depth (p): {params.p}</label>
                        <input 
                            type="range" min="1" max="5" step="1"
                            name="p" value={params.p} onChange={handleChange}
                            style={{ width: '100%' }}
                        />
                    </div>
                    <div>
                        <label className="metric-label">Max Iterations: {params.max_iter}</label>
                        <input 
                            type="range" min="50" max="300" step="10"
                            name="max_iter" value={params.max_iter} onChange={handleChange}
                            style={{ width: '100%' }}
                        />
                    </div>
                </div>
            </div>

            <div className="card">
                <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <ShieldAlert size={16} /> Constraint Hardening
                </h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                    <div>
                        <label className="metric-label">Capacity Penalty: {params.capacity_penalty}</label>
                        <input 
                            type="range" min="1" max="50" step="1"
                            name="capacity_penalty" value={params.capacity_penalty} onChange={handleChange}
                            style={{ width: '100%' }}
                        />
                    </div>
                    <div>
                        <label className="metric-label">Assignment Penalty: {params.assignment_penalty}</label>
                        <input 
                            type="range" min="1" max="20" step="1"
                            name="assignment_penalty" value={params.assignment_penalty} onChange={handleChange}
                            style={{ width: '100%' }}
                        />
                    </div>
                </div>
            </div>

            <div className="card">
                <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <Users size={16} /> Demographic Impact
                </h3>
                <div style={{ maxHeight: '150px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                    {simData.villages?.map((v, idx) => (
                        <div key={v.id}>
                            <label className="metric-label">{v.name}: {v.population}</label>
                            <input 
                                type="range" min="500" max="10000" step="100"
                                value={v.population} 
                                onChange={(e) => onPopulationChange(idx, parseInt(e.target.value))}
                                style={{ width: '100%' }}
                            />
                        </div>
                    ))}
                </div>
            </div>

            <div className="card">
                <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <Wind size={16} /> Storm Simulation
                </h3>
                <p style={{ fontSize: '0.75rem', color: 'var(--secondary)' }}>
                    Drag the storm track or shelters on the map to re-route.
                </p>
            </div>

            <button 
                className="btn-primary" 
                onClick={onRun}
                disabled={loading}
                style={{ marginTop: 'auto' }}
            >
                {loading ? 'Solving...' : 'Update Simulation'}
            </button>
        </div>
    );
};

export default SimulationSidebar;
