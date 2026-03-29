-- Sample topic data
INSERT INTO topics (topic_id, topic_code, topic_name, subject, difficulty_level) VALUES
(1, 'ALG-001', 'Arithmetic Basics', 'Mathematics', 1),
(2, 'ALG-002', 'Linear Equations', 'Mathematics', 2),
(3, 'ALG-003', 'Quadratic Equations', 'Mathematics', 3),
(4, 'CAL-001', 'Differential Calculus', 'Mathematics', 4),
(5, 'PHY-001', 'Algebra in Kinematics', 'Physics', 3),
(6, 'PHY-002', 'Projectile Motion', 'Physics', 4),
(7, 'PHY-003', 'Force and Acceleration', 'Physics', 5)
ON CONFLICT DO NOTHING;

INSERT INTO topic_prerequisites (topic_id, prerequisite_topic_id) VALUES
(2,1),
(3,2),
(4,3),
(5,2),
(6,5),
(7,4)
ON CONFLICT DO NOTHING;
