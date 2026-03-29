let selectedTopicId = null;

const SVG_NS = "http://www.w3.org/2000/svg";
const CANVAS_W = 1360;
const CANVAS_H = 980;
const NODE_W = 228;
const NODE_H = 94;
const LANE_X = {
  Mathematics: 110,
  Physics: 730
};
const LANE_W = {
  Mathematics: 560,
  Physics: 560
};

function isCrossEdge(edge) {
  const fromTopic = graphData.topics.find((t) => t.id === edge.from);
  const toTopic = graphData.topics.find((t) => t.id === edge.to);
  if (!fromTopic || !toTopic) return false;
  return fromTopic.subject !== toTopic.subject;
}

function getControls() {
  return {
    showMath: document.getElementById("showMath").checked,
    showPhysics: document.getElementById("showPhysics").checked,
    showIntra: document.getElementById("showIntra").checked,
    showCross: document.getElementById("showCross").checked,
    showCodes: document.getElementById("showCodes").checked,
    showNames: document.getElementById("showNames").checked,
    studentProgressView: document.getElementById("studentProgressView").checked
  };
}

function getVisibleTopics(ctrl) {
  let topics = graphData.topics;
  
  // If student progress view is enabled, show all topics in the student's journey
  // so stage progression remains visible (mastered, partial, failed, not-attempted).
  if (ctrl.studentProgressView) {
    const learning = getStudentLearningPath(101);
    if (learning) {
      // Include all categories to preserve full stage/level view.
      const studentTopicIds = new Set([
        ...learning.mastered,
        ...learning.partial,
        ...learning.failed,
        ...learning.notAttempted
      ]);
      topics = topics.filter(t => studentTopicIds.has(t.id));
    }
  }
  
  return topics.filter((topic) => {
    if (topic.subject === "Mathematics" && !ctrl.showMath) return false;
    if (topic.subject === "Physics" && !ctrl.showPhysics) return false;
    return true;
  });
}

function getVisibleEdges(ctrl, visibleTopics) {
  const ids = new Set(visibleTopics.map((t) => t.id));
  
  return graphData.edges.filter((edge) => {
    // Only show edges where BOTH endpoints are visible
    if (!ids.has(edge.from) || !ids.has(edge.to)) return false;
    
    const cross = isCrossEdge(edge);
    return (cross && ctrl.showCross) || (!cross && ctrl.showIntra);
  });
}

function getEdgeStatus(edge, ctrl) {
  // Always show relationship status based on student data
  const learning = getStudentLearningPath(101);
  if (!learning) return "normal";
  
  const fromMastered = learning.mastered.includes(edge.from);
  const toMastered = learning.mastered.includes(edge.to);
  const toFailed = learning.failed.includes(edge.to);
  const toPartial = learning.partial.includes(edge.to);
  
  // Path status indicators
  if (toFailed) return "failed";           // Destination failed
  if (fromMastered && toMastered) return "completed";  // Both mastered
  if (fromMastered && toPartial) return "inProgress";  // From mastered, to partial
  if (fromMastered && !toMastered) return "ready";     // From mastered, to not started
  if (!fromMastered && toMastered) return "indirect";  // Prerequisite not mastered but topic is
  
  return "normal";
}

function getTopicStatus(topicId, learning) {
  if (!learning) return "none";
  if (learning.mastered.includes(topicId)) return "mastered";
  if (learning.partial.includes(topicId)) return "partial";
  if (learning.failed.includes(topicId)) return "failed";
  if (learning.notAttempted.includes(topicId)) return "notAttempted";
  return "none";
}

function updateStudentStatusStrip(ctrl, topics) {
  const strip = document.getElementById("studentStatusStrip");
  if (!strip) return;

  if (!ctrl.studentProgressView) {
    strip.classList.add("hidden");
    return;
  }

  const learning = getStudentLearningPath(101);
  if (!learning) {
    strip.classList.add("hidden");
    return;
  }

  const visibleIds = new Set(topics.map((t) => t.id));
  const countInView = (ids) => ids.filter((id) => visibleIds.has(id)).length;

  document.getElementById("masteredCount").textContent = String(countInView(learning.mastered));
  document.getElementById("partialCount").textContent = String(countInView(learning.partial));
  document.getElementById("failedCount").textContent = String(countInView(learning.failed));
  document.getElementById("notAttemptedCount").textContent = String(countInView(learning.notAttempted));

  strip.classList.remove("hidden");
}

function updateSummary(topics, edges) {
  const crossCount = edges.filter((edge) => isCrossEdge(edge)).length;
  document.getElementById("visibleTopics").textContent = String(topics.length);
  document.getElementById("visibleLinks").textContent = String(edges.length);
  document.getElementById("crossLinks").textContent = String(crossCount);
}

function drawBackdrop(svg, levels) {
  const defs = document.createElementNS(SVG_NS, "defs");
  defs.innerHTML = `
    <linearGradient id="bgTone" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#fffef9"></stop>
      <stop offset="100%" stop-color="#eef2ff"></stop>
    </linearGradient>
    <marker id="arrow" markerWidth="11" markerHeight="11" refX="9" refY="3.5" orient="auto" markerUnits="strokeWidth">
      <path d="M0,0 L0,7 L10,3.5 z" fill="#334155"></path>
    </marker>
  `;
  svg.appendChild(defs);

  const bg = document.createElementNS(SVG_NS, "rect");
  bg.setAttribute("x", "0");
  bg.setAttribute("y", "0");
  bg.setAttribute("width", String(CANVAS_W));
  bg.setAttribute("height", String(CANVAS_H));
  bg.setAttribute("fill", "url(#bgTone)");
  svg.appendChild(bg);

  const mathLane = document.createElementNS(SVG_NS, "rect");
  mathLane.setAttribute("x", "50");
  mathLane.setAttribute("y", "82");
  mathLane.setAttribute("width", "560");
  mathLane.setAttribute("height", String(CANVAS_H - 150));
  mathLane.setAttribute("rx", "24");
  mathLane.setAttribute("fill", "#eaf3ff");
  mathLane.setAttribute("opacity", "0.8");
  svg.appendChild(mathLane);

  const phyLane = document.createElementNS(SVG_NS, "rect");
  phyLane.setAttribute("x", "690");
  phyLane.setAttribute("y", "82");
  phyLane.setAttribute("width", "620");
  phyLane.setAttribute("height", String(CANVAS_H - 150));
  phyLane.setAttribute("rx", "24");
  phyLane.setAttribute("fill", "#ffecec");
  phyLane.setAttribute("opacity", "0.8");
  svg.appendChild(phyLane);

  const mathLabel = document.createElementNS(SVG_NS, "text");
  mathLabel.setAttribute("x", "74");
  mathLabel.setAttribute("y", "116");
  mathLabel.setAttribute("class", "lane-label");
  mathLabel.textContent = "MATHEMATICS LANE";
  svg.appendChild(mathLabel);

  const phyLabel = document.createElementNS(SVG_NS, "text");
  phyLabel.setAttribute("x", "714");
  phyLabel.setAttribute("y", "116");
  phyLabel.setAttribute("class", "lane-label");
  phyLabel.textContent = "PHYSICS LANE";
  svg.appendChild(phyLabel);

  levels.forEach((level, index) => {
    const y = 210 + index * 156;
    const stripe = document.createElementNS(SVG_NS, "line");
    stripe.setAttribute("x1", "40");
    stripe.setAttribute("y1", String(y));
    stripe.setAttribute("x2", String(CANVAS_W - 40));
    stripe.setAttribute("y2", String(y));
    stripe.setAttribute("class", "level-guide");
    svg.appendChild(stripe);

    const label = document.createElementNS(SVG_NS, "text");
    label.setAttribute("x", "48");
    label.setAttribute("y", String(y - 10));
    label.setAttribute("class", "level-label");
    label.textContent = `Level ${level}`;
    svg.appendChild(label);
  });
}

function computeTopicLevels(topics, edges) {
  const topicIds = new Set(topics.map((t) => t.id));
  const inDegree = new Map();
  const outgoing = new Map();
  const levelMap = new Map();

  topics.forEach((t) => {
    inDegree.set(t.id, 0);
    outgoing.set(t.id, []);
  });

  edges.forEach((edge) => {
    if (!topicIds.has(edge.from) || !topicIds.has(edge.to)) return;
    outgoing.get(edge.from).push(edge.to);
    inDegree.set(edge.to, (inDegree.get(edge.to) || 0) + 1);
  });

  const queue = [];
  inDegree.forEach((deg, id) => {
    if (deg === 0) {
      queue.push(id);
      levelMap.set(id, 0);
    }
  });

  while (queue.length) {
    const node = queue.shift();
    const baseLevel = levelMap.get(node) || 0;
    const neighbors = outgoing.get(node) || [];

    neighbors.forEach((to) => {
      const nextLevel = baseLevel + 1;
      levelMap.set(to, Math.max(levelMap.get(to) || 0, nextLevel));
      inDegree.set(to, (inDegree.get(to) || 0) - 1);
      if (inDegree.get(to) === 0) queue.push(to);
    });
  }

  // Fallback for any disconnected/cyclic remainder.
  topics.forEach((t) => {
    if (!levelMap.has(t.id)) levelMap.set(t.id, Number.isFinite(t.level) ? t.level : 0);
  });

  return levelMap;
}

function computePositions(topics, edges) {
  const computedLevels = computeTopicLevels(topics, edges);
  const levels = [...new Set(topics.map((t) => computedLevels.get(t.id) || 0))].sort((a, b) => a - b);
  const positions = new Map();
  const grouped = new Map();

  topics.forEach((topic) => {
    const level = computedLevels.get(topic.id) || 0;
    const key = `${topic.subject}:${level}`;
    if (!grouped.has(key)) grouped.set(key, []);
    grouped.get(key).push(topic);
  });

  levels.forEach((level, index) => {
    ["Mathematics", "Physics"].forEach((subject) => {
      const key = `${subject}:${level}`;
      const list = grouped.get(key) || [];
      list.sort((a, b) => a.code.localeCompare(b.code));

      const laneWidth = LANE_W[subject] || 560;
      const maxPerRow = Math.max(1, Math.floor((laneWidth + 18) / (NODE_W + 18)));

      list.forEach((topic, stackIndex) => {
        const col = stackIndex % maxPerRow;
        const row = Math.floor(stackIndex / maxPerRow);
        positions.set(topic.id, {
          x: LANE_X[subject] + col * (NODE_W + 18),
          y: 150 + index * 156 + row * (NODE_H + 16)
        });
      });
    });
  });

  return { positions, levels };
}

function buildNeighborMaps(edges) {
  const incoming = new Map();
  const outgoing = new Map();
  edges.forEach((edge) => {
    if (!incoming.has(edge.to)) incoming.set(edge.to, new Set());
    if (!outgoing.has(edge.from)) outgoing.set(edge.from, new Set());
    incoming.get(edge.to).add(edge.from);
    outgoing.get(edge.from).add(edge.to);
  });
  return { incoming, outgoing };
}

function drawEdges(svg, edges, positions, ctrl) {
  edges.forEach((edge) => {
    const start = positions.get(edge.from);
    const end = positions.get(edge.to);
    if (!start || !end) return;

    const cross = isCrossEdge(edge);
    const status = getEdgeStatus(edge, ctrl);
    
    const path = document.createElementNS(SVG_NS, "path");
    const sx = start.x + NODE_W / 2;
    const sy = start.y + NODE_H;
    const ex = end.x + NODE_W / 2;
    const ey = end.y;
    const midY = sy + (ey - sy) * 0.55;
    const bend = cross ? (sx < ex ? 80 : -80) : 0;
    const d = `M ${sx} ${sy} C ${sx + bend} ${midY}, ${ex - bend} ${midY}, ${ex} ${ey}`;

    path.setAttribute("d", d);
    path.setAttribute("class", `edge ${cross ? "cross" : "intra"} edge-${status}`);

    if (selectedTopicId && edge.from !== selectedTopicId && edge.to !== selectedTopicId) {
      path.classList.add("edge-muted");
    }
    svg.appendChild(path);
  });
}

function drawNodes(svg, topics, positions, ctrl, incoming, outgoing) {
  const learning = ctrl.studentProgressView ? getStudentLearningPath(101) : null;

  topics.forEach((topic) => {
    const point = positions.get(topic.id);
    if (!point) return;

    const group = document.createElementNS(SVG_NS, "g");
    group.setAttribute("class", "node");
    if (selectedTopicId && selectedTopicId !== topic.id) group.classList.add("node-muted");
    if (selectedTopicId === topic.id) group.classList.add("node-active");

    const shadow = document.createElementNS(SVG_NS, "rect");
    shadow.setAttribute("x", String(point.x + 3));
    shadow.setAttribute("y", String(point.y + 4));
    shadow.setAttribute("width", String(NODE_W));
    shadow.setAttribute("height", String(NODE_H));
    shadow.setAttribute("rx", "16");
    shadow.setAttribute("fill", "rgba(15, 23, 42, 0.12)");
    group.appendChild(shadow);

    const card = document.createElementNS(SVG_NS, "rect");
    card.setAttribute("class", "node-card");
    card.setAttribute("x", String(point.x));
    card.setAttribute("y", String(point.y));
    card.setAttribute("width", String(NODE_W));
    card.setAttribute("height", String(NODE_H));
    card.setAttribute("rx", "16");
    let fill = topic.subject === "Mathematics" ? "#dbeafe" : "#fee2e2";
    let stroke = topic.subject === "Mathematics" ? "#1d4ed8" : "#dc2626";

    if (learning) {
      const status = getTopicStatus(topic.id, learning);
      if (status === "mastered") {
        fill = "#dcfce7";
        stroke = "#16a34a";
      } else if (status === "partial") {
        fill = "#fef3c7";
        stroke = "#d97706";
      } else if (status === "failed") {
        fill = "#fee2e2";
        stroke = "#dc2626";
      } else if (status === "notAttempted") {
        fill = "#e5e7eb";
        stroke = "#6b7280";
      }
    }

    card.setAttribute("fill", fill);
    card.setAttribute("stroke", stroke);
    card.setAttribute("stroke-width", "2");
    group.appendChild(card);

    const accent = document.createElementNS(SVG_NS, "rect");
    accent.setAttribute("x", String(point.x));
    accent.setAttribute("y", String(point.y));
    accent.setAttribute("width", "8");
    accent.setAttribute("height", String(NODE_H));
    accent.setAttribute("rx", "8");
    accent.setAttribute("fill", topic.subject === "Mathematics" ? "#2563eb" : "#ef4444");
    group.appendChild(accent);

    if (ctrl.showCodes) {
      const code = document.createElementNS(SVG_NS, "text");
      code.setAttribute("x", String(point.x + 24));
      code.setAttribute("y", String(point.y + 38));
      code.setAttribute("class", "topic-code");
      code.textContent = topic.code;
      group.appendChild(code);
    }

    if (ctrl.showNames) {
      const name = document.createElementNS(SVG_NS, "text");
      name.setAttribute("x", String(point.x + 24));
      name.setAttribute("y", String(point.y + 66));
      name.setAttribute("class", "topic-name");
      name.textContent = topic.name;
      group.appendChild(name);
    }

    group.addEventListener("click", () => {
      selectedTopicId = selectedTopicId === topic.id ? null : topic.id;
      updateSelectedTopic(topic, incoming, outgoing);
      renderGraph();
    });

    svg.appendChild(group);
  });
}

function renderGraph() {
  const svg = document.getElementById("graphCanvas");
  if (!svg) return;

  const ctrl = getControls();
  const topics = getVisibleTopics(ctrl);
  const edges = getVisibleEdges(ctrl, topics);
  updateSummary(topics, edges);
  updateStudentStatusStrip(ctrl, topics);

  const { positions, levels } = computePositions(topics, edges);
  const { incoming, outgoing } = buildNeighborMaps(edges);

  svg.innerHTML = "";
  svg.setAttribute("viewBox", `0 0 ${CANVAS_W} ${CANVAS_H}`);

  drawBackdrop(svg, levels);
  drawEdges(svg, edges, positions, ctrl);
  drawNodes(svg, topics, positions, ctrl, incoming, outgoing);
}

function updateSelectedTopic(topic, incoming, outgoing) {
  const target = document.getElementById("selectedTopic");
  if (!selectedTopicId || !topic) {
    target.textContent = "Click a node to inspect prerequisite and dependent relationships.";
    return;
  }

  const prereqIds = [...(incoming.get(topic.id) || [])];
  const dependentIds = [...(outgoing.get(topic.id) || [])];
  const topicById = new Map(graphData.topics.map((item) => [item.id, item]));
  const prereqCodes = prereqIds.map((id) => topicById.get(id)?.code).filter(Boolean);
  const dependentCodes = dependentIds.map((id) => topicById.get(id)?.code).filter(Boolean);

  target.textContent = `${topic.code} (${topic.subject}) | Prerequisites: ${prereqCodes.length ? prereqCodes.join(", ") : "None"} | Unlocks: ${dependentCodes.length ? dependentCodes.join(", ") : "None"}`;
}

function resetView() {
  document.getElementById("showMath").checked = true;
  document.getElementById("showPhysics").checked = true;
  document.getElementById("showIntra").checked = true;
  document.getElementById("showCross").checked = true;
  document.getElementById("showCodes").checked = true;
  document.getElementById("showNames").checked = true;
  document.getElementById("studentProgressView").checked = false;
  selectedTopicId = null;
  document.getElementById("selectedTopic").textContent = "Click a node to inspect prerequisite and dependent relationships.";
  renderGraph();
}

// Define initializeGraph so it can be called from graph-data.js
function initializeGraph() {
  console.log('[→] Initializing graph...');
  // Load student data then render
  initializeStudentData().then(() => {
    selectedTopicId = null;
    renderGraph();
    console.log('[✓] Graph initialized');
  });
}

document.addEventListener("DOMContentLoaded", () => {
  ["showMath", "showPhysics", "showIntra", "showCross", "showCodes", "showNames", "studentProgressView"].forEach((id) => {
    document.getElementById(id).addEventListener("change", () => {
      selectedTopicId = null;
      renderGraph();
    });
  });
  document.getElementById("resetView").addEventListener("click", resetView);
  
  // Initial render will be triggered by loadGraphData() in graph-data.js
});
