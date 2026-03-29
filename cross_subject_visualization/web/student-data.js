// Student Data - Loaded from MongoDB via API
let studentData = {};
let cachedLearningPath = {};

// Load student learning path from MongoDB API
async function loadStudentLearningPath(studentId) {
  try {
    if (cachedLearningPath[studentId]) {
      return cachedLearningPath[studentId];
    }
    
    const response = await fetch(`http://localhost:5000/api/student/${studentId}/learning-path`);
    const result = await response.json();
    
    if (result.success) {
      const learning = {
        studentId: result.student_id,
        mastered: result.mastered || [],
        partial: result.partial || [],
        failed: result.failed || [],
        notAttempted: result.not_attempted || [],
        allAttempted: [...(result.mastered || []), ...(result.partial || []), ...(result.failed || [])]
      };
      cachedLearningPath[studentId] = learning;
      return learning;
    } else {
      console.error('Failed to load learning path:', result.error);
      return getStudentLearningPathFallback(studentId);
    }
  } catch (error) {
    console.error('API error loading learning path:', error);
    return getStudentLearningPathFallback(studentId);
  }
}

// Fallback hardcoded data
function getStudentLearningPathFallback(studentId) {
  const fallbackData = {
    101: {
      student_id: 101,
      name: "Student 101",
      mastery: {
        1: { score: 92.5, status: "mastered" },
        2: { score: 65.0, status: "partial" },
        3: { score: 80.0, status: "mastered" },
        5: { score: 75.5, status: "mastered" }
      },
      failures: [6],
      not_attempted: [4, 7]
    }
  };
  
  const student = fallbackData[studentId];
  if (!student) return null;
  
  return {
    studentId: student.student_id,
    mastered: Object.keys(student.mastery)
      .filter(id => student.mastery[id].status === "mastered")
      .map(Number),
    partial: Object.keys(student.mastery)
      .filter(id => student.mastery[id].status === "partial")
      .map(Number),
    failed: student.failures,
    notAttempted: student.not_attempted,
    allAttempted: Object.keys(student.mastery).map(Number)
  };
}

// Helper function to get student learning path (synchronous wrapper)
function getStudentLearningPath(studentId) {
  // If cached, return immediately
  if (cachedLearningPath[studentId]) {
    return cachedLearningPath[studentId];
  }
  
  // Otherwise return fallback
  return getStudentLearningPathFallback(studentId);
}

// Preload student data on startup
async function initializeStudentData() {
  console.log('[→] Loading student data from MongoDB...');
  await loadStudentLearningPath(101);
  console.log('[✓] Student data loaded');
}

// Get student topics for a specific subject
function getStudentTopicsInSubject(studentId, subject) {
  const learning = getStudentLearningPath(studentId);
  if (!learning) return [];
  
  // All topics the student has worked on or needs to work on
  const relevantTopicIds = new Set([
    ...learning.mastered,
    ...learning.partial,
    ...learning.failed,
    ...learning.notAttempted
  ]);
  
  // Filter to only topics in the specified subject
  return graphData.topics.filter(topic => 
    relevantTopicIds.has(topic.id) && topic.subject === subject
  );
}
