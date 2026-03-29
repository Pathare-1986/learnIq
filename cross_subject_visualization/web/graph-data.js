// Load graph data from MongoDB via API
let graphData = {};

// Fetch data from backend API
async function loadGraphData() {
  try {
    console.log('[→] Loading graph data from MongoDB API...');
    const response = await fetch('http://localhost:5000/api/graph');
    const result = await response.json();
    
    if (result.success) {
      graphData = {
        topics: result.topics,
        edges: result.edges
      };
      console.log(`[✓] Loaded ${result.topicCount} topics and ${result.edgeCount} edges from MongoDB`);
      // Trigger graph render after data loads
      if (typeof initializeGraph === 'function') {
        initializeGraph();
      }
    } else {
      console.error('[✗] Failed to load graph data:', result.error);
      loadFallbackData();
    }
  } catch (error) {
    console.error('[✗] API error:', error);
    loadFallbackData();
  }
}

// Fallback hardcoded data in case API fails
function loadFallbackData() {
  console.log('[!] Using fallback hardcoded data');
  graphData = {
    topics: [
      { id: 1, code: "ALG-001", name: "Arithmetic Basics", subject: "Mathematics", level: 0 },
      { id: 2, code: "ALG-002", name: "Linear Equations", subject: "Mathematics", level: 1 },
      { id: 3, code: "ALG-003", name: "Quadratic Equations", subject: "Mathematics", level: 2 },
      { id: 4, code: "CAL-001", name: "Differential Calculus", subject: "Mathematics", level: 3 },
      { id: 5, code: "PHY-001", name: "Algebra in Kinematics", subject: "Physics", level: 2 },
      { id: 6, code: "PHY-002", name: "Projectile Motion", subject: "Physics", level: 3 },
      { id: 7, code: "PHY-003", name: "Force and Acceleration", subject: "Physics", level: 4 }
    ],
    edges: [
      { from: 1, to: 2 },
      { from: 2, to: 3 },
      { from: 3, to: 4 },
      { from: 2, to: 5 },
      { from: 5, to: 6 },
      { from: 4, to: 7 }
    ]
  };
  if (typeof initializeGraph === 'function') {
    initializeGraph();
  }
}

// Load on page load
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', loadGraphData);
} else {
  loadGraphData();
}
