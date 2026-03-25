import React, { useState, useEffect } from 'react';
import MapView from './MapView';
import ResultsPanel from './ResultsPanel';
import SimulationSidebar from './SimulationSidebar';
import { optimizeEvacuation } from './api';
import './App.css';

const App = () => {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [activeMode, setActiveMode] = useState('qaoa');
    const [error, setError] = useState(null);

    // Simulation Parameters
    const [params, setParams] = useState({
        p: 2,
        max_iter: 150,
        capacity_penalty: 10.0,
        assignment_penalty: 8.0,
    });

    const [simData, setSimData] = useState({
        storm_track: null,
        villages: null,
        shelters: null
    });

    const fetchData = async (currentParams = params, currentSim = simData) => {
        setLoading(true);
        setError(null);
        try {
            const requestBody = {
                ...currentParams,
                storm_track: currentSim.storm_track,
                villages: currentSim.villages,
                shelters: currentSim.shelters
            };
            const result = await optimizeEvacuation(requestBody);
            setData(result);
            // Initialize simulation state if first time
            if (!simData.storm_track) {
                setSimData({
                    storm_track: result.storm_track,
                    villages: result.villages,
                    shelters: result.shelters
                });
            }
        } catch (err) {
            setError("Failed to connect to Quantum Backend. Please ensure the server is running on port 8001.");
            console.error(err);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData();
    }, []);

    const onStormDrag = (idx, newPos) => {
        const newTrack = [...simData.storm_track];
        newTrack[idx] = { ...newTrack[idx], lat: newPos.lat, lon: newPos.lng };
        setSimData(prev => ({ ...prev, storm_track: newTrack }));
    };

    const onShelterDrag = (idx, newPos) => {
        const newShelters = [...simData.shelters];
        newShelters[idx] = { ...newShelters[idx], lat: newPos.lat, lon: newPos.lng };
        setSimData(prev => ({ ...prev, shelters: newShelters }));
    };

    const onPopulationChange = (idx, newPop) => {
        const newVillages = [...simData.villages];
        newVillages[idx] = { ...newVillages[idx], population: newPop };
        setSimData(prev => ({ ...prev, villages: newVillages }));
    };

    return (
        <div className="app-container" style={{ gridTemplateColumns: '300px 1fr 350px' }}>
            {loading && (
                <div className="loading-overlay">
                    <div style={{ textAlign: 'center' }}>
                        <div className="loader" style={{ margin: '0 auto 1rem' }}></div>
                        <p style={{ fontWeight: 600 }}>Optimizing with Quantum QAOA...</p>
                        <p style={{ fontSize: '0.75rem', color: '#64748b' }}>Depth p={params.p} | Iterations {params.max_iter}</p>
                    </div>
                </div>
            )}

            <SimulationSidebar 
                params={params} 
                setParams={setParams} 
                simData={simData}
                onPopulationChange={onPopulationChange}
                onRun={() => fetchData(params, simData)}
                loading={loading}
            />

            <div className="map-section">
                {error && (
                    <div style={{ 
                        position: 'absolute', top: 20, left: '50%', transform: 'translateX(-50%)', 
                        background: '#fee2e2', color: '#b91c1c', padding: '1rem', borderRadius: '8px', zIndex: 1001,
                        boxShadow: '0 4px 10px rgba(0,0,0,0.1)', border: '1px solid #ef4444'
                    }}>
                        {error}
                        <button onClick={() => fetchData()} style={{ marginLeft: '1rem' }}>Retry</button>
                    </div>
                )}
                <MapView 
                    data={data} 
                    simData={simData}
                    activeMode={activeMode} 
                    onStormDrag={onStormDrag}
                    onShelterDrag={onShelterDrag}
                />
            </div>

            <ResultsPanel 
                data={data} 
                activeMode={activeMode} 
                onToggleMode={setActiveMode} 
                onRefresh={() => fetchData(params, simData)}
                loading={loading}
            />
        </div>
    );
};

export default App;
